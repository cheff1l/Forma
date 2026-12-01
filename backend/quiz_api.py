"""PostgreSQL REST API for quizzes. Account sessions remain in app.py/SQLite."""
import base64
import binascii
import hmac
import io
import json
import os
import re
from contextlib import contextmanager
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from pypdf import PdfReader
from pypdf.errors import PdfReadError

if __package__:
    from .llm_questions import generate_questions, generate_special_questions, generation_ready, question_warnings
else:
    from llm_questions import generate_questions, generate_special_questions, generation_ready, question_warnings


LEVELS = {"Легкий": "easy", "Середній": "medium", "Складний": "hard"}
LABELS = {value: key for key, value in LEVELS.items()}
ACCENTS = ("lavender", "blue", "peach", "mint")
QUESTION_TYPES = ("single", "multiple", "matching")
TEST_FORMATS = (*QUESTION_TYPES, "mixed")


class QuestionDraft(BaseModel):
    type: str = "single"
    text: str = Field(min_length=1, max_length=1000)
    options: list[str] = Field(min_length=4, max_length=4)
    targets: list[str] | None = None
    correct: int | list[int]


class NewTest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    subject: str = Field(default="Навчання", max_length=100)
    material: str = Field(min_length=40, max_length=100000)
    difficulty: str = Field(default="Адаптивна")
    questionType: str = "single"
    questionCount: int = Field(default=5, ge=2, le=20)
    questions: list[QuestionDraft] | None = None


class PdfMaterial(BaseModel):
    data: str


class EditTest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    subject: str = Field(default="Навчання", max_length=100)
    description: str = Field(default="", max_length=500)
    questions: list[QuestionDraft] | None = None


class AttemptInput(BaseModel):
    testId: str
    answers: dict[str, int | list[int]]


class FavoriteInput(BaseModel):
    testId: str


class FriendRequestInput(BaseModel):
    username: str = Field(min_length=1, max_length=50)


class FriendResponseInput(BaseModel):
    action: str


@contextmanager
def quiz_db():
    settings = {
        "host": os.getenv("QUIZ_DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("QUIZ_DB_PORT", "5432")),
        "dbname": os.getenv("QUIZ_DB_NAME", "quiz_lab5"),
        "user": os.getenv("QUIZ_DB_USER", "postgres"),
        "connect_timeout": 3,
        "row_factory": dict_row,
    }
    if os.getenv("QUIZ_DB_PASSWORD"):
        settings["password"] = os.environ["QUIZ_DB_PASSWORD"]
    try:
        with psycopg.connect(**settings) as connection:
            yield connection
    except psycopg.OperationalError as exc:
        raise HTTPException(503, "База тестів недоступна. Перевірте PostgreSQL і налаштування QUIZ_DB_*.") from exc


def number(raw):
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise HTTPException(400, "Некоректний ідентифікатор.") from None
    if value < 1:
        raise HTTPException(400, "Некоректний ідентифікатор.")
    return value


def iso(value):
    return value.isoformat() if value else None


def display_user(row, current_id=None):
    name = row.get("display_name") or row["username"]
    return {
        "id": str(row["id"]),
        "name": name,
        "username": row["username"],
        "initials": name[:2].upper(),
        "tone": ACCENTS[row["id"] % len(ACCENTS)],
    }


def ensure_quiz_user(conn, account):
    email = account["email"].lower()
    name = (account["display_name"] or "").strip()[:100] if "display_name" in account.keys() else ""
    row = conn.execute("SELECT id, username, display_name FROM users WHERE email=%s", (email,)).fetchone()
    if row:
        if name and row["display_name"] != name:
            conn.execute("UPDATE users SET display_name=%s WHERE id=%s", (name, row["id"]))
            row["display_name"] = name
        return row
    # First visit can trigger overview and friends requests at once. Serialize
    # creation for this email, then check again after the other transaction commits.
    conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (email,))
    row = conn.execute("SELECT id, username, display_name FROM users WHERE email=%s", (email,)).fetchone()
    if row:
        if name and row["display_name"] != name:
            conn.execute("UPDATE users SET display_name=%s WHERE id=%s", (name, row["id"]))
            row["display_name"] = name
        return row
    preferred = account["username"] if "username" in account.keys() else None
    base = re.sub(r"[^a-z0-9_.-]", "", (preferred or email.split("@", 1)[0]).lower())[:35] or "user"
    name = base
    suffix = 0
    while conn.execute("SELECT 1 FROM users WHERE username=%s", (name,)).fetchone():
        suffix += 1
        name = f"{base[:34]}-{suffix}"
    # The credential is owned exclusively by the existing account service.
    return conn.execute(
        "INSERT INTO users(username,email,password_hash,display_name) VALUES(%s,%s,%s,%s) "
        "RETURNING id,username,display_name",
        (name, email, "!external-account-service", name or None),
    ).fetchone()


def connected(conn, user_id, other_id):
    if user_id == other_id:
        return True
    return bool(conn.execute(
        "SELECT 1 FROM friendships WHERE user_id_1=%s AND user_id_2=%s",
        (min(user_id, other_id), max(user_id, other_id)),
    ).fetchone())


def available_test(conn, user_id, test_id):
    row = conn.execute(
        "SELECT t.*, COALESCE(u.display_name,u.username) AS owner_name FROM tests t "
        "JOIN users u ON u.id=t.owner_id "
        "LEFT JOIN archived_tests ar ON ar.test_id=t.id "
        "WHERE t.id=%s AND ar.test_id IS NULL",
        (test_id,),
    ).fetchone()
    if not row:
        raise HTTPException(404, "Тест не знайдено.")
    if not connected(conn, user_id, row["owner_id"]):
        raise HTTPException(403, "Тест доступний лише власнику та його друзям.")
    return row


def questions_for(conn, test_id):
    questions = conn.execute(
        "SELECT id,question_text,question_type,match_targets,match_correct "
        "FROM questions WHERE test_id=%s ORDER BY position",
        (test_id,),
    ).fetchall()
    result = []
    for q in questions:
        options = conn.execute(
            "SELECT id,option_text,is_correct FROM answer_options "
            "WHERE question_id=%s ORDER BY position",
            (q["id"],),
        ).fetchall()
        result.append({"id": q["id"], "text": q["question_text"], "type": q["question_type"],
                       "targets": q["match_targets"], "match_correct": q["match_correct"], "options": options})
    return result


def serialize_test(conn, row, user_id, with_questions=True):
    favorite = bool(conn.execute(
        "SELECT 1 FROM favorites WHERE user_id=%s AND test_id=%s",
        (user_id, row["id"]),
    ).fetchone())
    questions = questions_for(conn, row["id"]) if with_questions else []
    count = len(questions) if with_questions else conn.execute(
        "SELECT count(*) AS n FROM questions WHERE test_id=%s", (row["id"],)
    ).fetchone()["n"]
    return {
        "id": str(row["id"]),
        "title": row["title"],
        "subject": row["subject"],
        "description": row["description"] or row["source_material"][:105],
        "difficulty": LABELS[row["difficulty"]],
        "questionType": row["question_type"],
        "questionCount": count,
        "duration": max(5, count * 2),
        "ownerId": str(row["owner_id"]),
        "ownerName": "Ви" if row["owner_id"] == user_id else row["owner_name"],
        "createdAt": iso(row["created_at"]),
        "accent": ACCENTS[row["id"] % len(ACCENTS)],
        "favorite": favorite,
        "questions": [
            {"type": q["type"], "text": q["text"],
             "options": [o["option_text"] for o in q["options"]],
             **({"targets": q["targets"]} if q["type"] == "matching" else {})}
            for q in questions
        ],
    }


def tests_for(conn, user_id):
    rows = conn.execute(
        "SELECT t.*,COALESCE(u.display_name,u.username) AS owner_name FROM tests t "
        "JOIN users u ON u.id=t.owner_id "
        "LEFT JOIN archived_tests ar ON ar.test_id=t.id "
        "WHERE ar.test_id IS NULL AND (t.owner_id=%s OR EXISTS "
        "(SELECT 1 FROM friendships f WHERE "
        "(f.user_id_1=%s AND f.user_id_2=t.owner_id) OR "
        "(f.user_id_2=%s AND f.user_id_1=t.owner_id))) "
        "ORDER BY t.created_at DESC,t.id DESC",
        (user_id, user_id, user_id),
    ).fetchall()
    return [serialize_test(conn, row, user_id) for row in rows]


def attempts_for(conn, user_id):
    rows = conn.execute(
        "SELECT attempt_id,test_id,completed_at,total_questions,correct_answers,"
        "score_percent FROM v_attempt_results WHERE user_id=%s "
        "AND completed_at IS NOT NULL ORDER BY completed_at DESC,attempt_id DESC",
        (user_id,),
    ).fetchall()
    return [serialize_attempt(conn, row) for row in rows]


def serialize_attempt(conn, row):
    test = conn.execute(
        "SELECT title,subject FROM tests WHERE id=%s", (row["test_id"],)
    ).fetchone()
    review = []
    for q in questions_for(conn, row["test_id"]):
        options = q["options"]
        correct_indices = [index for index, option in enumerate(options) if option["is_correct"]]
        if q["type"] == "single":
            answer = conn.execute(
                "SELECT option_id FROM attempt_answers WHERE attempt_id=%s AND question_id=%s",
                (row["attempt_id"], q["id"]),
            ).fetchone()
            selected = next((i for i, option in enumerate(options) if answer and option["id"] == answer["option_id"]), None)
            correct = correct_indices[0] if correct_indices else None
        else:
            response = conn.execute(
                "SELECT response FROM question_responses WHERE attempt_id=%s AND question_id=%s",
                (row["attempt_id"], q["id"]),
            ).fetchone()
            selected = response["response"] if response else None
            correct = q["match_correct"] if q["type"] == "matching" else correct_indices
        review.append({"type": q["type"], "text": q["text"],
                       "options": [option["option_text"] for option in options],
                       "selected": selected, "correct": correct,
                       **({"targets": q["targets"]} if q["type"] == "matching" else {})})
    return {
        "id": str(row["attempt_id"]),
        "testId": str(row["test_id"]),
        "score": round(float(row["score_percent"])),
        "correct": row["correct_answers"],
        "total": row["total_questions"],
        "completedAt": iso(row["completed_at"]),
        "testTitle": test["title"] if test else "Видалений тест",
        "subject": test["subject"] if test else "Тест",
        "accent": ACCENTS[row["test_id"] % len(ACCENTS)],
        "review": review,
    }


def average(attempts):
    return round(sum(a["score"] for a in attempts) / len(attempts)) if attempts else 0


def clean_draft_questions(drafts, count):
    if len(drafts) != count:
        raise HTTPException(400, "Кількість перевірених питань не відповідає налаштуванню тесту.")
    questions = []
    for draft in drafts:
        kind = draft.type
        text = draft.text.strip()
        options = [option.strip() for option in draft.options]
        if (kind not in QUESTION_TYPES or not text or any(not option or len(option) > 500 for option in options) or
                len({option.casefold() for option in options}) != 4):
            raise HTTPException(400, "У кожному питанні потрібні чотири різні непорожні варіанти.")
        correct = draft.correct
        if kind == "single":
            if type(correct) is not int or correct not in range(4):
                raise HTTPException(400, "Для питання з одним вибором позначте одну правильну відповідь.")
        elif kind == "multiple":
            if (not isinstance(correct, list) or len(set(correct)) not in (2, 3) or
                    len(correct) != len(set(correct)) or any(type(i) is not int or i not in range(4) for i in correct)):
                raise HTTPException(400, "Для питання з кількома виборами позначте 2 або 3 правильні відповіді.")
        else:
            targets = [value.strip() for value in (draft.targets or [])]
            if (len(targets) != 4 or any(not value or len(value) > 500 for value in targets) or
                    len({value.casefold() for value in targets}) != 4 or
                    not isinstance(correct, list) or sorted(correct) != list(range(4))):
                raise HTTPException(400, "Для зіставлення потрібні 4 різні пари без повторів.")
        questions.append({"type": kind, "text": text, "options": options, "correct": correct,
                          **({"targets": targets} if kind == "matching" else {})})
    if len({q["text"].casefold() for q in questions}) != count:
        raise HTTPException(400, "Питання в тесті не повинні повторюватися.")
    return questions


def extract_pdf_material(encoded: str) -> dict:
    # 8 MiB file cap; input size is checked before base64 decoding.
    if len(encoded) > 11_200_000:
        raise HTTPException(413, "PDF завеликий. Максимальний розмір — 8 МБ.")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(400, "Не вдалося прочитати PDF-файл.") from exc
    if len(raw) > 8 * 1024 * 1024:
        raise HTTPException(413, "PDF завеликий. Максимальний розмір — 8 МБ.")
    if not raw.startswith(b"%PDF-"):
        raise HTTPException(400, "Оберіть PDF-файл.")
    try:
        reader = PdfReader(io.BytesIO(raw), strict=False)
        if reader.is_encrypted:
            raise HTTPException(422, "PDF захищений паролем. Зніміть захист і спробуйте ще раз.")
        if len(reader.pages) > 120:
            raise HTTPException(413, "У PDF понад 120 сторінок. Оберіть коротший документ.")
        chunks, length = [], 0
        for page in reader.pages:
            remaining = 100_001 - length
            if remaining <= 0:
                break
            chunk = (page.extract_text() or "").strip()
            if chunk:
                chunks.append(chunk[:remaining])
                length += min(len(chunk), remaining)
        text = "\n\n".join(chunks).strip()
    except HTTPException:
        raise
    except (PdfReadError, OSError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(422, "Не вдалося витягнути текст із PDF. Перевірте файл.") from exc
    if len(text) < 40:
        raise HTTPException(422, "У PDF не знайдено достатньо тексту. Для сканованого документа спочатку потрібне розпізнавання тексту (OCR).")
    return {"material": text[:100_000], "pages": len(reader.pages), "truncated": len(text) > 100_000}


def generate_for_format(material, count, level, question_type, review=False):
    if question_type == "single":
        return [{"type": "single", **q} for q in generate_questions(material, count, level, review=review)]
    if question_type in ("multiple", "matching"):
        res = generate_special_questions(material, count, level, question_type, review=review)
        if len(res) < count:
            try:
                single_needed = count - len(res)
                extras = [{"type": "single", **q} for q in generate_questions(material, single_needed, level, review=review)]
                res.extend(extras)
            except Exception:
                pass
        return res[:count]
    # 10% matching, 30% multiple choice, remainder single choice
    matching_count = max(1, round(count * 0.10)) if count >= 3 else 0
    multiple_count = max(1, round(count * 0.30)) if count >= 3 else 0
    if count >= 3 and (matching_count + multiple_count >= count):
        matching_count = 1
        multiple_count = 1
    single_count = count - matching_count - multiple_count

    counts = {
        "single": single_count,
        "multiple": multiple_count,
        "matching": matching_count,
    }
    generated = {}
    for kind in ("single", "multiple", "matching"):
        amount = counts.get(kind, 0)
        if amount > 0:
            try:
                res = generate_for_format(material, amount, level, kind, review=review)
                generated[kind] = list(res)
            except Exception:
                generated[kind] = []
    result = []
    while len(result) < count:
        added = False
        for kind in QUESTION_TYPES:
            if generated.get(kind):
                result.append(generated[kind].pop(0))
                added = True
                if len(result) >= count:
                    break
        if not added:
            try:
                single_needed = count - len(result)
                extras = [{"type": "single", **q} for q in generate_questions(material, single_needed, level, review=review)]
                result.extend(extras)
            except Exception:
                break
            break
    return result[:count]


def insert_questions(conn, test_id, questions):
    for pos, question in enumerate(questions, 1):
        kind = question.get("type", "single")
        q = conn.execute(
            "INSERT INTO questions(test_id,position,question_text,question_type,match_targets,match_correct) "
            "VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",
            (test_id, pos, question["text"], kind,
             json.dumps(question["targets"], ensure_ascii=False) if kind == "matching" else None,
             json.dumps(question["correct"]) if kind == "matching" else None),
        ).fetchone()
        for option_pos, option in enumerate(question["options"], 1):
            conn.execute(
                "INSERT INTO answer_options(question_id,position,option_text,is_correct) VALUES(%s,%s,%s,%s)",
                (q["id"], option_pos, option,
                 option_pos - 1 == question["correct"] if kind == "single" else
                 option_pos - 1 in question["correct"] if kind == "multiple" else False),
            )


def create_router(auth, session, account_db=None):
    router = APIRouter(prefix="/api", tags=["Тести"])

    def current(req: Request):
        user = auth(session(req))
        if not user:
            raise HTTPException(401, "Потрібен вхід.")
        if req.method not in ("GET", "HEAD"):
            s = session(req)
            if not hmac.compare_digest(req.headers.get("X-CSRF-Token", ""), s["csrf"]):
                raise HTTPException(403, "Невірний CSRF токен.")
        return user

    @router.get("/overview")
    def overview(user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            tests = tests_for(conn, me["id"])
            attempts = attempts_for(conn, me["id"])
            friends_count = conn.execute(
                "SELECT count(*) AS n FROM friendships WHERE user_id_1=%s OR user_id_2=%s",
                (me["id"], me["id"]),
            ).fetchone()["n"]
            return {
                "user": display_user(me),
                "generationReady": generation_ready(),
                "generationProvider": os.getenv("LLM_PROVIDER", "openai").lower(),
                "average": average(attempts),
                "attempts": attempts,
                "ownCount": sum(t["ownerId"] == str(me["id"]) for t in tests),
                "favoritesCount": sum(t["favorite"] for t in tests),
                "friendsCount": friends_count,
                "tests": tests,
            }

    @router.get("/tests")
    def list_tests(user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            return tests_for(conn, me["id"])

    @router.post("/material/pdf")
    def import_pdf(payload: PdfMaterial, user=Depends(current)):
        return extract_pdf_material(payload.data)

    @router.post("/tests/preview")
    def preview_test(payload: NewTest, user=Depends(current)):
        material = payload.material.strip()
        if (len(material) < 40 or payload.difficulty not in (*LEVELS, "Адаптивна") or
                payload.questionType not in TEST_FORMATS or
                (payload.questionType == "mixed" and payload.questionCount < 3)):
            raise HTTPException(400, "Перевірте матеріал, складність і формат тесту.")
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            attempts = attempts_for(conn, me["id"]) if payload.difficulty == "Адаптивна" else []
            level = (LEVELS[payload.difficulty] if payload.difficulty != "Адаптивна" else
                     "hard" if average(attempts) >= 80 else
                     "medium" if average(attempts) >= 60 else "easy")
            questions = generate_for_format(material, payload.questionCount, LABELS[level], payload.questionType, review=True)
            return {"questions": questions, "warnings": question_warnings(questions, material),
                    "difficulty": LABELS[level]}

    @router.post("/tests", status_code=status.HTTP_201_CREATED)
    def create_test(payload: NewTest, user=Depends(current)):
        title, material = payload.title.strip(), payload.material.strip()
        if not title or len(material) < 40:
            raise HTTPException(400, "Укажіть назву й щонайменше 40 символів матеріалу.")
        if (payload.difficulty not in (*LEVELS, "Адаптивна") or payload.questionType not in TEST_FORMATS or
                (payload.questionType == "mixed" and payload.questionCount < 3)):
            raise HTTPException(400, "Невідома складність або формат тесту.")
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            attempts = attempts_for(conn, me["id"]) if payload.difficulty == "Адаптивна" else []
            level = (LEVELS[payload.difficulty] if payload.difficulty != "Адаптивна" else
                     "hard" if average(attempts) >= 80 else
                     "medium" if average(attempts) >= 60 else "easy")
            generated = (clean_draft_questions(payload.questions, payload.questionCount)
                         if payload.questions is not None else
                         generate_for_format(material, payload.questionCount, LABELS[level], payload.questionType, review=True))
            if not generated:
                raise HTTPException(400, "Не вдалося створити запитання для цього тесту.")
            row = conn.execute(
                "INSERT INTO tests(owner_id,title,source_material,difficulty,subject,question_type) "
                "VALUES(%s,%s,%s,%s,%s,%s) RETURNING *",
                (me["id"], title, material, level, payload.subject.strip() or "Навчання", payload.questionType),
            ).fetchone()
            insert_questions(conn, row["id"], generated)
            row["owner_name"] = me.get("display_name") or me["username"]
            return serialize_test(conn, row, me["id"])

    @router.get("/tests/{test_id}/edit")
    def get_test_for_edit(test_id: str, user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            row = available_test(conn, me["id"], number(test_id))
            if row["owner_id"] != me["id"]:
                raise HTTPException(403, "Можна редагувати лише власні тести.")
            raw_questions = questions_for(conn, row["id"])
            questions = []
            for q in raw_questions:
                kind = q["type"]
                options = [o["option_text"] for o in q["options"]]
                if kind == "single":
                    correct = next((i for i, o in enumerate(q["options"]) if o["is_correct"]), 0)
                elif kind == "multiple":
                    correct = [i for i, o in enumerate(q["options"]) if o["is_correct"]]
                else:
                    correct = q["match_correct"] if isinstance(q["match_correct"], list) else json.loads(q["match_correct"] or "[]")
                targets = q["targets"] if isinstance(q["targets"], list) else json.loads(q["targets"] or "[]")
                questions.append({
                    "type": kind,
                    "text": q["text"],
                    "options": options,
                    "correct": correct,
                    "targets": targets,
                })
            return {
                "id": str(row["id"]),
                "title": row["title"],
                "subject": row["subject"],
                "description": row["description"] or "",
                "questions": questions,
            }

    @router.patch("/tests/{test_id}")
    def edit_test(test_id: str, payload: EditTest, user=Depends(current)):
        title = payload.title.strip()
        if not title:
            raise HTTPException(400, "Укажіть назву тесту.")
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            row = available_test(conn, me["id"], number(test_id))
            if row["owner_id"] != me["id"]:
                raise HTTPException(403, "Можна редагувати лише власні тести.")
            attempted = conn.execute(
                "SELECT 1 FROM test_attempts WHERE test_id=%s LIMIT 1", (row["id"],)
            ).fetchone()

            updated_questions = None
            if payload.questions is not None and len(payload.questions) > 0:
                updated_questions = clean_draft_questions(payload.questions, len(payload.questions))

            if attempted:
                # Clone questions and archive old version for immutable history
                new = conn.execute(
                    "INSERT INTO tests(owner_id,title,source_material,difficulty,subject,description,question_type) "
                    "VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                    (me["id"], title, row["source_material"], row["difficulty"], payload.subject.strip() or "Навчання",
                     payload.description.strip() or row["description"], row["question_type"]),
                ).fetchone()
                if updated_questions is not None:
                    insert_questions(conn, new["id"], updated_questions)
                else:
                    for question_position, q in enumerate(questions_for(conn, row["id"]), 1):
                        new_q = conn.execute(
                            "INSERT INTO questions(test_id,position,question_text,question_type,match_targets,match_correct) "
                            "VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",
                            (new["id"], question_position, q["text"], q["type"],
                             json.dumps(q["targets"], ensure_ascii=False) if q["type"] == "matching" else None,
                             json.dumps(q["match_correct"]) if q["type"] == "matching" else None),
                        ).fetchone()
                        for position, option in enumerate(q["options"], 1):
                            conn.execute(
                                "INSERT INTO answer_options(question_id,position,option_text,is_correct) "
                                "VALUES(%s,%s,%s,%s)",
                                (new_q["id"], position, option["option_text"], option["is_correct"]),
                            )
                conn.execute("INSERT INTO archived_tests(test_id) VALUES(%s)", (row["id"],))
                row = new
            else:
                row = conn.execute(
                    "UPDATE tests SET title=%s,subject=%s,description=%s WHERE id=%s RETURNING *",
                    (title, payload.subject.strip() or "Навчання", payload.description.strip(), row["id"]),
                ).fetchone()
                if updated_questions is not None:
                    conn.execute("DELETE FROM questions WHERE test_id=%s", (row["id"],))
                    insert_questions(conn, row["id"], updated_questions)

            row["owner_name"] = me.get("display_name") or me["username"]
            return serialize_test(conn, row, me["id"])

    @router.delete("/tests/{test_id}")
    def delete_test(test_id: str, user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            row = available_test(conn, me["id"], number(test_id))
            if row["owner_id"] != me["id"]:
                raise HTTPException(403, "Можна видаляти лише власні тести.")
            if conn.execute("SELECT 1 FROM test_attempts WHERE test_id=%s LIMIT 1", (row["id"],)).fetchone():
                conn.execute("INSERT INTO archived_tests(test_id) VALUES(%s)", (row["id"],))
            else:
                conn.execute("DELETE FROM tests WHERE id=%s", (row["id"],))
            return {"success": True}

    @router.post("/favorites")
    def toggle_favorite(payload: FavoriteInput, user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            test = available_test(conn, me["id"], number(payload.testId))
            existing = conn.execute(
                "SELECT 1 FROM favorites WHERE user_id=%s AND test_id=%s",
                (me["id"], test["id"]),
            ).fetchone()
            if existing:
                conn.execute("DELETE FROM favorites WHERE user_id=%s AND test_id=%s", (me["id"], test["id"]))
            else:
                conn.execute("INSERT INTO favorites(user_id,test_id) VALUES(%s,%s)", (me["id"], test["id"]))
            return {"favorite": not bool(existing)}

    @router.post("/attempts", status_code=status.HTTP_201_CREATED)
    def complete_attempt(payload: AttemptInput, user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            test = available_test(conn, me["id"], number(payload.testId))
            questions = questions_for(conn, test["id"])
            if not questions or len(payload.answers) != len(questions):
                raise HTTPException(400, "Потрібно відповісти на всі питання.")
            normalized = []
            for index, question in enumerate(questions):
                value = payload.answers.get(str(index))
                kind = question["type"]
                if kind == "single":
                    valid = type(value) is int and 0 <= value < len(question["options"])
                elif kind == "multiple":
                    valid = (isinstance(value, list) and 1 <= len(value) <= len(question["options"]) and
                             len(set(value)) == len(value) and
                             all(type(i) is int and 0 <= i < len(question["options"]) for i in value))
                else:
                    valid = isinstance(value, list) and sorted(value) == list(range(len(question["options"])))
                if not valid:
                    raise HTTPException(400, f"Некоректна відповідь на питання {index + 1}.")
                normalized.append(value)
            attempt = conn.execute(
                "INSERT INTO test_attempts(user_id,test_id) VALUES(%s,%s) RETURNING id",
                (me["id"], test["id"]),
            ).fetchone()
            correct_answers = 0
            for question, selected in zip(questions, normalized):
                kind = question["type"]
                if kind == "single":
                    option = question["options"][selected]
                    correct_answers += int(option["is_correct"])
                    conn.execute(
                        "INSERT INTO attempt_answers(attempt_id,question_id,option_id) VALUES(%s,%s,%s)",
                        (attempt["id"], question["id"], option["id"]),
                    )
                else:
                    expected = (question["match_correct"] if kind == "matching" else
                                [i for i, option in enumerate(question["options"]) if option["is_correct"]])
                    correct_answers += int(selected == expected if kind == "matching" else set(selected) == set(expected))
                    conn.execute(
                        "INSERT INTO question_responses(attempt_id,question_id,response) VALUES(%s,%s,%s)",
                        (attempt["id"], question["id"], json.dumps(selected)),
                    )
            conn.execute("INSERT INTO attempt_scores(attempt_id,correct_answers) VALUES(%s,%s)",
                         (attempt["id"], correct_answers))
            conn.execute(
                "UPDATE test_attempts SET completed_at=CURRENT_TIMESTAMP WHERE id=%s",
                (attempt["id"],),
            )
            row = conn.execute(
                "SELECT attempt_id,test_id,completed_at,total_questions,correct_answers,"
                "score_percent FROM v_attempt_results WHERE attempt_id=%s",
                (attempt["id"],),
            ).fetchone()
            return serialize_attempt(conn, row)

    @router.get("/friends")
    def list_friends(user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            friends = conn.execute(
                "SELECT u.id,u.username,u.display_name FROM users u JOIN friendships f ON "
                "(f.user_id_1=%s AND f.user_id_2=u.id) OR "
                "(f.user_id_2=%s AND f.user_id_1=u.id) ORDER BY u.username",
                (me["id"], me["id"]),
            ).fetchall()
            requests = conn.execute(
                "SELECT r.id,r.sender_id,r.receiver_id,u.id AS person_id,u.username,u.display_name "
                "FROM friend_requests r JOIN users u ON "
                "u.id=CASE WHEN r.sender_id=%s THEN r.receiver_id ELSE r.sender_id END "
                "WHERE (r.sender_id=%s OR r.receiver_id=%s) AND r.status='pending' "
                "ORDER BY r.created_at DESC",
                (me["id"], me["id"], me["id"]),
            ).fetchall()
            return {
                "friends": [display_user(row) for row in friends],
                "requests": [
                    {**display_user({"id": r["person_id"], "username": r["username"], "display_name": r["display_name"]}),
                     "id": str(r["id"]),
                     "direction": "incoming" if r["receiver_id"] == me["id"] else "outgoing"}
                    for r in requests
                ],
            }

    @router.get("/friends/{friend_id}/profile")
    def friend_profile(friend_id: str, user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            uid = number(friend_id)
            if uid == me["id"] or not connected(conn, me["id"], uid):
                raise HTTPException(403, "Профіль доступний лише підтвердженим друзям.")
            friend = conn.execute("SELECT id,username,display_name FROM users WHERE id=%s", (uid,)).fetchone()
            if not friend:
                raise HTTPException(404, "Друга не знайдено.")
            tests = [t for t in tests_for(conn, me["id"]) if t["ownerId"] == str(uid)]
            attempts = attempts_for(conn, uid)
            for attempt in attempts:
                name = conn.execute("SELECT title FROM tests WHERE id=%s", (int(attempt["testId"]),)).fetchone()
                attempt["testTitle"] = name["title"] if name else "Видалений тест"
                attempt.pop("review", None)  # Do not expose a friend's selected answers.
            return {
                "friend": display_user(friend),
                "tests": tests,
                "attempts": attempts,
                "average": average(attempts),
                "best": max((a["score"] for a in attempts), default=0),
            }

    @router.delete("/friends/{friend_id}")
    def remove_friend(friend_id: str, user=Depends(current)):
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            uid = number(friend_id)
            conn.execute(
                "DELETE FROM friendships WHERE (user_id_1=%s AND user_id_2=%s) OR (user_id_1=%s AND user_id_2=%s)",
                (min(me["id"], uid), max(me["id"], uid), uid, me["id"]),
            )
            conn.execute(
                "DELETE FROM friend_requests WHERE (sender_id=%s AND receiver_id=%s) OR (sender_id=%s AND receiver_id=%s)",
                (me["id"], uid, uid, me["id"]),
            )
            return {"success": True}

    @router.post("/friend-requests", status_code=status.HTTP_201_CREATED)
    def send_request(payload: FriendRequestInput, user=Depends(current)):
        username = payload.username.strip().lstrip("@")
        if not username:
            raise HTTPException(400, "Укажіть ім’я користувача.")
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            if account_db:
                with account_db() as account_conn:
                    account = account_conn.execute(
                        "SELECT email,username,display_name FROM users "
                        "WHERE lower(username)=lower(?) AND active=1 AND blocked=0",
                        (username,),
                    ).fetchone()
                other = ensure_quiz_user(conn, account) if account else None
            else:
                other = conn.execute(
                    "SELECT id,username,display_name FROM users WHERE username=%s", (username,)
                ).fetchone()
            if not other:
                raise HTTPException(404, "Користувача не знайдено.")
            if other["id"] == me["id"] or connected(conn, me["id"], other["id"]):
                raise HTTPException(409, "Цей користувач уже є у друзях.")
            try:
                row = conn.execute(
                    "INSERT INTO friend_requests(sender_id,receiver_id) VALUES(%s,%s) RETURNING id",
                    (me["id"], other["id"]),
                ).fetchone()
            except psycopg.errors.UniqueViolation as exc:
                raise HTTPException(409, "Запит між цими користувачами вже надіслано.") from exc
            return {**display_user(other), "id": str(row["id"]), "direction": "outgoing"}

    @router.patch("/friend-requests/{request_id}")
    def respond_request(request_id: str, payload: FriendResponseInput, user=Depends(current)):
        if payload.action not in ("accept", "reject"):
            raise HTTPException(400, "Невідома дія.")
        with quiz_db() as conn:
            me = ensure_quiz_user(conn, user)
            row = conn.execute(
                "SELECT * FROM friend_requests WHERE id=%s AND receiver_id=%s AND status='pending' FOR UPDATE",
                (number(request_id), me["id"]),
            ).fetchone()
            if not row:
                raise HTTPException(404, "Запит не знайдено.")
            conn.execute(
                "UPDATE friend_requests SET status=%s,responded_at=CURRENT_TIMESTAMP WHERE id=%s",
                ("accepted" if payload.action == "accept" else "rejected", row["id"]),
            )
            if payload.action == "accept":
                conn.execute(
                    "INSERT INTO friendships(user_id_1,user_id_2) VALUES(%s,%s) ON CONFLICT DO NOTHING",
                    (min(me["id"], row["sender_id"]), max(me["id"], row["sender_id"])),
                )
            return {"success": True}

    return router
