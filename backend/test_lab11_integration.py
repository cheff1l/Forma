import sqlite3
import pytest

# Репозиторій для роботи з тестами та базою даних (Repository Pattern)
class QuizRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.conn = connection
        self.create_schema()

    def create_schema(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                question_type TEXT NOT NULL,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_id INTEGER NOT NULL,
                position INTEGER NOT NULL,
                question_text TEXT NOT NULL,
                FOREIGN KEY(test_id) REFERENCES tests(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS test_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                FOREIGN KEY(test_id) REFERENCES tests(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS friendships (
                user_1 INTEGER NOT NULL,
                user_2 INTEGER NOT NULL,
                PRIMARY KEY(user_1, user_2)
            );
        """)
        self.conn.commit()

    def add_user(self, username: str, email: str) -> int:
        cur = self.conn.execute("INSERT INTO users(username, email) VALUES(?, ?)", (username, email))
        self.conn.commit()
        return cur.lastrowid

    def create_test(self, owner_id: int, title: str, question_type: str, questions: list[str]) -> int:
        cur = self.conn.execute(
            "INSERT INTO tests(owner_id, title, question_type) VALUES(?, ?, ?)",
            (owner_id, title, question_type)
        )
        test_id = cur.lastrowid
        for pos, q_text in enumerate(questions, 1):
            self.conn.execute(
                "INSERT INTO questions(test_id, position, question_text) VALUES(?, ?, ?)",
                (test_id, pos, q_text)
            )
        self.conn.commit()
        return test_id

    def get_test_with_questions(self, test_id: int):
        test_row = self.conn.execute("SELECT * FROM tests WHERE id=?", (test_id,)).fetchone()
        if not test_row:
            return None
        questions = self.conn.execute(
            "SELECT id, position, question_text FROM questions WHERE test_id=? ORDER BY position",
            (test_id,)
        ).fetchall()
        return {"test": test_row, "questions": questions}

    def save_attempt(self, test_id: int, user_id: int, score: int) -> int:
        cur = self.conn.execute(
            "INSERT INTO test_attempts(test_id, user_id, score) VALUES(?, ?, ?)",
            (test_id, user_id, score)
        )
        self.conn.commit()
        return cur.lastrowid

    def add_friendship(self, u1: int, u2: int):
        low, high = min(u1, u2), max(u1, u2)
        self.conn.execute("INSERT OR IGNORE INTO friendships(user_1, user_2) VALUES(?, ?)", (low, high))
        self.conn.commit()

    def delete_friendship(self, u1: int, u2: int):
        low, high = min(u1, u2), max(u1, u2)
        self.conn.execute("DELETE FROM friendships WHERE user_1=? AND user_2=?", (low, high))
        self.conn.commit()

    def are_friends(self, u1: int, u2: int) -> bool:
        low, high = min(u1, u2), max(u1, u2)
        row = self.conn.execute("SELECT 1 FROM friendships WHERE user_1=? AND user_2=?", (low, high)).fetchone()
        return bool(row)


# ================= ІНТЕГРАЦІЙНІ ТЕСТИ (PYTEST) =================

@pytest.fixture
def repo():
    # Тестова БД в оперативній пам'яті для ізоляції тестів
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    repository = QuizRepository(conn)
    yield repository
    conn.close()

def test_integration_user_and_test_creation(repo):
    """IT-001: Перевірка створення користувача та тесту з прив'язкою до БД."""
    user_id = repo.add_user("denys_s", "denys@knu.ua")
    assert user_id > 0

    questions = ["Що таке FastAPI?", "Як працює Dependency Injection?"]
    test_id = repo.create_test(user_id, "Python Web Development", "single", questions)
    assert test_id > 0

    data = repo.get_test_with_questions(test_id)
    assert data is not None
    assert data["test"][2] == "Python Web Development"
    assert len(data["questions"]) == 2
    assert data["questions"][0][2] == "Що таке FastAPI?"

def test_integration_attempt_scoring_persistence(repo):
    """IT-002: Перевірка збереження спроби проходження тесту в БД."""
    user_id = repo.add_user("student_1", "student@knu.ua")
    test_id = repo.create_test(user_id, "Бази даних", "single", ["Питання 1"])

    attempt_id = repo.save_attempt(test_id, user_id, 85)
    assert attempt_id > 0

    # Перевірка отримання з БД
    row = repo.conn.execute("SELECT score FROM test_attempts WHERE id=?", (attempt_id,)).fetchone()
    assert row[0] == 85

def test_integration_friendship_management(repo):
    """IT-003: Перевірка життєвого циклу дружби (додавання та видалення зв'язку)."""
    u1 = repo.add_user("user_a", "a@knu.ua")
    u2 = repo.add_user("user_b", "b@knu.ua")

    assert repo.are_friends(u1, u2) is False

    # Додавання в друзі
    repo.add_friendship(u1, u2)
    assert repo.are_friends(u1, u2) is True
    assert repo.are_friends(u2, u1) is True  # Двосторонній зв'язок

    # Видалення з друзів
    repo.delete_friendship(u1, u2)
    assert repo.are_friends(u1, u2) is False
    assert repo.are_friends(u2, u1) is False
