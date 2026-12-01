import json

import httpx
import pytest
from fastapi import HTTPException

from backend import llm_questions


def test_llm_generation_validates_structured_response(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-5-mini")
    captured = {}
    original_client = httpx.Client

    def respond(request):
        captured["payload"] = json.loads(request.content)
        assert request.headers["authorization"] == "Bearer test-key"
        body = {"questions": [
            {"text": f"Запитання {index}?", "options": ["А", "Б", "В", "Г"], "correct": index}
            for index in range(3)
        ]}
        return httpx.Response(200, json={"status": "completed", "output": [
            {"type": "message", "content": [{"type": "output_text", "text": json.dumps(body)}]}
        ]})

    transport = httpx.MockTransport(respond)
    monkeypatch.setattr(llm_questions.httpx, "Client", lambda **kwargs: original_client(transport=transport, **kwargs))
    result = llm_questions.generate_questions("Навчальний матеріал" * 5, 3, "Складний")
    assert len(result) == 3
    assert all(q["options"][q["correct"]] == ["А", "Б", "В"][i] for i, q in enumerate(result))
    assert captured["payload"]["text"]["format"]["type"] == "json_schema"
    assert "Складний" in captured["payload"]["input"][1]["content"]


def test_llm_missing_key_reports_configuration(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(HTTPException) as exc:
        llm_questions.generate_questions("Матеріал" * 10, 3, "Легкий")
    assert exc.value.status_code == 503


@pytest.mark.parametrize("code,expected", [
    ("insufficient_quota", "квоти"),
    ("credit_balance_exhausted", "кредити"),
    ("project_spend_limit_exceeded", "ліміту витрат"),
    ("rate_limit_exceeded", "частоту запитів"),
])
def test_llm_429_explains_actual_cause(monkeypatch, code, expected):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    original_client = httpx.Client
    transport = httpx.MockTransport(lambda request: httpx.Response(429, json={"error": {"code": code}}))
    monkeypatch.setattr(llm_questions.httpx, "Client", lambda **kwargs: original_client(transport=transport, **kwargs))
    with pytest.raises(HTTPException) as exc:
        llm_questions.generate_questions("Матеріал" * 10, 3, "Легкий")
    assert exc.value.status_code == 503
    assert expected in exc.value.detail


def test_local_ollama_generation_never_uses_openai_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen3:4b")
    original_client = httpx.Client

    def respond(request):
        assert str(request.url) == "http://127.0.0.1:11434/api/chat"
        assert "authorization" not in request.headers
        payload = json.loads(request.content)
        assert payload["format"] == llm_questions.QUESTION_SCHEMA
        assert payload["model"] == "qwen3:4b"
        questions = {"questions": [
            {"text": f"Питання {index}?", "options": ["А", "Б", "В", "Г"], "correct": index}
            for index in range(3)
        ]}
        return httpx.Response(200, json={"done": True, "message": {"content": json.dumps(questions)}})

    transport = httpx.MockTransport(respond)
    monkeypatch.setattr(llm_questions.httpx, "Client", lambda **kwargs: original_client(transport=transport, **kwargs))
    result = llm_questions.generate_questions("Матеріал" * 10, 3, "Легкий")
    assert len(result) == 3
    assert all(q["options"][q["correct"]] == ["А", "Б", "В"][i] for i, q in enumerate(result))


def test_pasted_python_material_rejects_other_valid_answers():
    material = llm_questions.clean_source(
        "**Python** використовують для веб-розробки і аналізу даних (NumPy, PyTorch). "
        "Завантажити інтерпретатор можна на [Python.org](https://www.python.org/) "
        "або через [Microsoft Store](https://apps.microsoft.com/). "
        "[[1](https://example.com), [2](https://example.org)]"
    )
    assert "https://" not in material
    assert "Microsoft Store" in material
    for wrong in ("PyTorch", "Microsoft Store"):
        with pytest.raises(HTTPException, match="неоднозначний"):
            llm_questions.validate_questions([{
                "text": "Що правильне за текстом?",
                "options": ["NumPy", wrong, "Java", "C++"],
                "correct": 0,
            }], 1, material)


def test_ollama_retries_ambiguous_generation(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    original_client = httpx.Client
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        options = (["Python.org", "Microsoft Store", "Невідоме джерело", "Інший сайт"]
                   if len(requests) == 1 else
                   ["Python.org", "Сайт Java", "Сайт C++", "Сайт Ruby"])
        return httpx.Response(200, json={"done": True, "message": {"content": json.dumps({
            "questions": [{"text": "Де можна завантажити інтерпретатор?", "options": options, "correct": 0}]
        })}})

    monkeypatch.setattr(llm_questions.httpx, "Client", lambda **kwargs: original_client(
        transport=httpx.MockTransport(respond), **kwargs))
    result = llm_questions.generate_questions(
        "Інтерпретатор Python можна завантажити на Python.org або через Microsoft Store.", 1, "Легкий")
    assert len(requests) == 2
    assert "Microsoft Store" not in result[0]["options"]


def test_ollama_preview_keeps_editable_ambiguous_draft(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    original_client = httpx.Client
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json={"done": True, "message": {"content": json.dumps({
            "questions": [{"text": "Де можна завантажити Python?",
                           "options": ["Python.org", "Microsoft Store", "Сайт Java", "Сайт Ruby"],
                           "correct": 0}]
        })}})

    monkeypatch.setattr(llm_questions.httpx, "Client", lambda **kwargs: original_client(
        transport=httpx.MockTransport(respond), **kwargs))
    material = "Python можна завантажити на Python.org або через Microsoft Store."
    result = llm_questions.generate_questions(material, 1, "Легкий", review=True)
    assert len(requests) == 1
    assert llm_questions.question_warnings(result, material)[0]


def test_review_flags_ambiguous_generated_question():
    material = "Інтерпретатор Python можна завантажити на Python.org або через Microsoft Store."
    question = llm_questions.validate_questions([{
        "text": "Де можна завантажити інтерпретатор?",
        "options": ["Python.org", "Microsoft Store", "Сайт Java", "Сайт C++"],
        "correct": 0,
    }], 1)
    assert llm_questions.question_warnings(question, material)[0]


def test_special_questions_preserve_correct_answers_when_shuffled(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    original_client = httpx.Client
    responses = [
        {"questions": [{"text": "Оберіть два терміни", "options": ["А", "Б", "В", "Г"], "correct": [1, 3]}]},
        {"questions": [{"text": "Пари", "pairs": [
            {"left": "А", "right": "1"}, {"left": "Б", "right": "2"},
            {"left": "В", "right": "3"}, {"left": "Г", "right": "4"},
        ]}]},
    ]

    def respond(request):
        return httpx.Response(200, json={"message": {"content": json.dumps(responses.pop(0))}})

    monkeypatch.setattr(llm_questions.httpx, "Client", lambda **kwargs: original_client(
        transport=httpx.MockTransport(respond), **kwargs))
    multiple = llm_questions.generate_special_questions("Матеріал" * 10, 1, "Легкий", "multiple")[0]
    assert {multiple["options"][index] for index in multiple["correct"]} == {"Б", "Г"}
    matching = llm_questions.generate_special_questions("Матеріал" * 10, 1, "Легкий", "matching")[0]
    assert {(left, matching["targets"][matching["correct"][index]])
            for index, left in enumerate(matching["options"])} == {("А", "1"), ("Б", "2"), ("В", "3"), ("Г", "4")}


def test_validate_questions_allows_more_than_five_in_review():
    questions = [
        {
            "text": f"Запитання {i}?",
            "options": [
                "об'єктно-орієнтована парадигма",
                "об'єктно-орієнтована методологія",
                "інший варіант відповіді",
                "четвертий варіант"
            ],
            "correct": 0
        }
        for i in range(8)
    ]
    # In review mode (source=""), overlapping distractors are accepted as editable drafts
    result = llm_questions.validate_questions(questions, 8, source="")
    assert len(result) == 8


def test_validate_questions_slices_excess_generated():
    questions = [
        {"text": f"Запитання {i}?", "options": ["А", "Б", "В", "Г"], "correct": 0}
        for i in range(10)
    ]
    result = llm_questions.validate_questions(questions, 8, source="")
    assert len(result) == 8
