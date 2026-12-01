"""Live PostgreSQL API smoke test. All quiz writes are rolled back."""
import importlib
import base64
import os
import secrets
from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from backend.test_pdf_material import pdf_bytes


def database_password():
    if os.getenv("QUIZ_DB_PASSWORD"):
        return os.environ["QUIZ_DB_PASSWORD"]
    env_file = Path(__file__).with_name(".env")
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("QUIZ_DB_PASSWORD="):
                return line.split("=", 1)[1].strip()
    return ""


@pytest.mark.skipif(not database_password(), reason="Set QUIZ_DB_PASSWORD for PostgreSQL tests")
def test_quiz_api_with_existing_account_sessions(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "accounts.sqlite3"))
    monkeypatch.setenv("DEMO_MODE", "1")
    account_app = importlib.import_module("backend.app")
    quiz_api = importlib.import_module("backend.quiz_api")
    monkeypatch.setattr(quiz_api, "generate_questions", lambda material, count, level, **kwargs: [
        {"text": f"Запитання {index + 1}?", "options": ["Так", "Ні", "Можливо", "Невідомо"], "correct": 0}
        for index in range(count)
    ])
    monkeypatch.setattr(quiz_api, "generate_special_questions", lambda material, count, level, kind, **kwargs: [
        ({"type": "multiple", "text": f"Кілька виборів {index}?", "options": ["А", "Б", "В", "Г"], "correct": [0, 2]}
         if kind == "multiple" else
         {"type": "matching", "text": f"Зіставлення {index}?", "options": ["А", "Б", "В", "Г"],
          "targets": ["1", "2", "3", "4"], "correct": [2, 0, 3, 1]})
        for index in range(count)
    ])

    settings = {
        "host": os.getenv("QUIZ_DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("QUIZ_DB_PORT", "5432")),
        "dbname": os.getenv("QUIZ_DB_NAME", "quiz_lab5"),
        "user": os.getenv("QUIZ_DB_USER", "postgres"),
        "password": database_password(),
        "row_factory": quiz_api.dict_row,
    }
    connection = quiz_api.psycopg.connect(**settings)

    @contextmanager
    def test_database():
        yield connection

    monkeypatch.setattr(quiz_api, "quiz_db", test_database)

    def login_client():
        email = f"api-{secrets.token_hex(6)}@example.test"
        with account_app.db() as sqlite:
            user_id = sqlite.execute(
                "INSERT INTO users(email,username,password_hash,active,created_at) VALUES(?,?,?,1,?)",
                (email, email.split("@")[0], account_app.hash_password("StrongPass1!"), account_app.now()),
            ).lastrowid
            sid, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
            sqlite.execute(
                "INSERT INTO sessions(token_hash,user_id,csrf,expires_at) VALUES(?,?,?,?)",
                (account_app.digest(sid), user_id, csrf, account_app.now() + 3600),
            )
        client = TestClient(account_app.app)
        client.cookies.set("sid", sid)
        return client, {"X-CSRF-Token": csrf}

    try:
        first, headers_first = login_client()
        second, headers_second = login_client()
        assert first.get("/api/overview").status_code == 200
        assert second.get("/api/overview").status_code == 200
        first_user = first.get("/api/overview").json()["user"]
        second_user = second.get("/api/overview").json()["user"]
        pdf_payload = {"data": base64.b64encode(pdf_bytes()).decode()}
        assert first.post("/api/material/pdf", json=pdf_payload).status_code == 403
        imported = first.post("/api/material/pdf", json=pdf_payload, headers=headers_first)
        assert imported.status_code == 200, imported.text
        assert "Python supports data analysis" in imported.json()["material"]
        payload = {
            "title": "Тест API",
            "subject": "Інформатика",
            "material": "Первинний ключ ідентифікує рядок таблиці. Зовнішній ключ з'єднує таблиці між собою.",
            "difficulty": "Адаптивна",
            "questionCount": 3,
        }
        before = len(first.get("/api/tests").json())
        preview = first.post("/api/tests/preview", json=payload, headers=headers_first)
        assert preview.status_code == 200, preview.text
        assert len(preview.json()["questions"]) == 3
        assert len(first.get("/api/tests").json()) == before
        reviewed = preview.json()["questions"]
        reviewed[0]["text"] = "Відредаговане запитання?"
        reviewed[0]["options"][0] = "Так, перевірено"
        payload["questions"] = reviewed
        assert first.post("/api/tests", json=payload).status_code == 403
        created = first.post("/api/tests", json=payload, headers=headers_first)
        assert created.status_code == 201, created.text
        test = created.json()
        assert test["ownerId"] == first_user["id"]
        assert len(test["questions"]) == 3
        assert test["questions"][0]["text"] == "Відредаговане запитання?"
        assert "correct" not in test["questions"][0]
        assert second.post(
            "/api/attempts",
            json={"testId": test["id"], "answers": {"0": 0, "1": 0, "2": 0}},
            headers=headers_second,
        ).status_code == 403
        assert first.post(
            "/api/attempts",
            json={"testId": test["id"], "answers": {"0": 99}},
            headers=headers_first,
        ).status_code == 400
        result = first.post(
            "/api/attempts",
            json={"testId": test["id"], "answers": {"0": 0, "1": 0, "2": 0}},
            headers=headers_first,
        )
        assert result.status_code == 201, result.text
        assert result.json()["score"] == 100
        assert len(first.get("/api/overview").json()["attempts"][0]["review"]) == 3

        mixed_payload = {
            **{key: value for key, value in payload.items() if key != "questions"},
            "title": "Комбінований тест",
            "questionType": "mixed",
            "questions": [
                {"type": "single", "text": "Один вибір?", "options": ["Так", "Ні", "Може", "Не знаю"], "correct": 0},
                {"type": "multiple", "text": "Кілька виборів?", "options": ["А", "Б", "В", "Г"], "correct": [0, 2]},
                {"type": "matching", "text": "Зіставте пари", "options": ["А", "Б", "В", "Г"],
                 "targets": ["1", "2", "3", "4"], "correct": [2, 0, 3, 1]},
            ],
        }
        mixed_preview = first.post("/api/tests/preview", json={key: value for key, value in mixed_payload.items()
                                                                if key != "questions"}, headers=headers_first)
        assert mixed_preview.status_code == 200, mixed_preview.text
        assert [q["type"] for q in mixed_preview.json()["questions"]] == ["single", "multiple", "matching"]
        mixed = first.post("/api/tests", json=mixed_payload, headers=headers_first)
        assert mixed.status_code == 201, mixed.text
        assert [q["type"] for q in mixed.json()["questions"]] == ["single", "multiple", "matching"]
        mixed_id = mixed.json()["id"]
        mixed_result = first.post("/api/attempts", json={
            "testId": mixed_id, "answers": {"0": 0, "1": [0, 2], "2": [2, 0, 3, 1]},
        }, headers=headers_first)
        assert mixed_result.status_code == 201, mixed_result.text
        assert mixed_result.json()["score"] == 100
        assert mixed_result.json()["review"][1]["correct"] == [0, 2]
        assert mixed_result.json()["review"][2]["selected"] == [2, 0, 3, 1]
        wrong_result = first.post("/api/attempts", json={
            "testId": mixed_id, "answers": {"0": 0, "1": [0, 1], "2": [2, 0, 3, 1]},
        }, headers=headers_first)
        assert wrong_result.status_code == 201, wrong_result.text
        assert wrong_result.json()["score"] == 67

        request = first.post(
            "/api/friend-requests",
            json={"username": second_user["username"]},
            headers=headers_first,
        )
        assert request.status_code == 201, request.text
        assert second.patch(
            f"/api/friend-requests/{request.json()['id']}",
            json={"action": "accept"},
            headers=headers_second,
        ).status_code == 200
        assert second.get("/api/friends").json()["friends"][0]["id"] == first_user["id"]
        assert test["id"] in {item["id"] for item in second.get("/api/tests").json()}
        assert second.get(f"/api/friends/{first_user['id']}/profile").status_code == 200
        del_friend = second.delete(f"/api/friends/{first_user['id']}", headers=headers_second)
        assert del_friend.status_code == 200, del_friend.text
        assert len(second.get("/api/friends", headers=headers_second).json()["friends"]) == 0

        edited = first.patch(
            f"/api/tests/{test['id']}",
            json={"title": "Нова версія", "subject": "Інформатика", "description": "Оновлено"},
            headers=headers_first,
        )
        assert edited.status_code == 200, edited.text
        assert edited.json()["id"] != test["id"]
        assert test["id"] in {item["testId"] for item in first.get("/api/overview").json()["attempts"]}
        assert first.delete(f"/api/tests/{edited.json()['id']}", headers=headers_first).status_code == 200
    finally:
        connection.rollback()
        connection.close()
