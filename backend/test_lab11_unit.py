import pytest
import re

# 1. Валідація електронної пошти
def is_valid_email(email: str) -> bool:
    if not isinstance(email, str):
        raise TypeError("Email має бути рядком")
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return bool(re.match(pattern, email.strip()))

# 2. Валідація імені користувача (username)
def is_valid_username(username: str) -> bool:
    if not isinstance(username, str):
        raise TypeError("Username має бути рядком")
    u = username.strip()
    return 3 <= len(u) <= 30 and bool(re.match(r"^[a-zA-Z0-9_.-]+$", u))

# 3. Валідація назви тесту
def validate_test_title(title: str) -> bool:
    if not isinstance(title, str):
        raise TypeError("Назва тесту має бути рядком")
    t = title.strip()
    return 1 <= len(t) <= 120

# 4. Валідація довжини навчального матеріалу
def validate_material_length(text: str, min_chars: int = 40) -> bool:
    if not isinstance(text, str):
        raise TypeError("Матеріал має бути рядком")
    return len(text.strip()) >= min_chars

# 5. Розрахунок оцінки у відсотках (0 - 100)
def calculate_score(correct_count: int, total_count: int) -> int:
    if not isinstance(correct_count, int) or not isinstance(total_count, int):
        raise TypeError("Кількість відповідей має бути цілим числом")
    if total_count <= 0:
        raise ValueError("Загальна кількість питань має бути більшою за 0")
    if correct_count < 0 or correct_count > total_count:
        raise ValueError("Кількість правильних відповідей не може бути від'ємною або перевищувати загальну")
    return round((correct_count / total_count) * 100)

# 6. Розрахунок розподілу питань у комбінованому режимі (10% matching, 30% multiple, 60% single)
def calculate_mixed_distribution(count: int) -> dict[str, int]:
    if count < 3:
        raise ValueError("Комбінований режим вимагає щонайменше 3 питання")
    matching = max(1, round(count * 0.10))
    multiple = max(1, round(count * 0.30))
    if matching + multiple >= count:
        matching = 1
        multiple = 1
    single = count - matching - multiple
    return {"single": single, "multiple": multiple, "matching": matching}

# 7. Валідація варіантів для питання з одним вибором
def validate_single_choice(options: list[str], correct: int) -> bool:
    if not isinstance(options, list) or len(options) != 4:
        return False
    if any(not isinstance(o, str) or not o.strip() for o in options):
        return False
    # Перевірка унікальності варіантів
    if len(set(o.strip().lower() for o in options)) != 4:
        return False
    return isinstance(correct, int) and 0 <= correct < 4

# 8. Валідація питання з кількома виборами
def validate_multiple_choice(options: list[str], correct: list[int]) -> bool:
    if not isinstance(options, list) or len(options) != 4:
        return False
    if not isinstance(correct, list) or len(correct) < 2 or len(correct) > 3:
        return False
    if any(not isinstance(idx, int) or idx < 0 or idx >= 4 for idx in correct):
        return False
    return len(set(correct)) == len(correct)

# 9. Валідація питання на зіставлення пар
def validate_matching_pairs(terms: list[str], descriptions: list[str], correct: list[int]) -> bool:
    if len(terms) != 4 or len(descriptions) != 4 or len(correct) != 4:
        return False
    if len(set(terms)) != 4 or len(set(descriptions)) != 4:
        return False
    return set(correct) == {0, 1, 2, 3}

# 10. Маскування пошти для приватності
def mask_email(email: str) -> str:
    if "@" not in email:
        return email
    user, domain = email.split("@", 1)
    if len(user) <= 2:
        masked = user[0] + "*"
    else:
        masked = user[0] + "*" * (len(user) - 2) + user[-1]
    return f"{masked}@{domain}"


# ================= UNIT ТЕСТИ (PYTEST) =================

def test_1_valid_email():
    assert is_valid_email("student@knu.ua") is True
    assert is_valid_email("test.user+1@gmail.com") is True
    assert is_valid_email("invalid-email") is False
    assert is_valid_email("@domain.com") is False

def test_2_username_rules():
    assert is_valid_username("maria_k") is True
    assert is_valid_username("denys.s") is True
    assert is_valid_username("ab") is False  # занадто короткий
    assert is_valid_username("user with spaces") is False

def test_3_test_title_validation():
    assert validate_test_title("Основи реляційних БД") is True
    assert validate_test_title("") is False
    assert validate_test_title("   ") is False
    with pytest.raises(TypeError):
        validate_test_title(None)

def test_4_material_length():
    short_text = "Короткий текст лекції."
    long_text = "Філософія вивчає найбільш загальні закони розвитку природи, суспільства та людського мислення."
    assert validate_material_length(short_text) is False
    assert validate_material_length(long_text) is True

def test_5_calculate_score():
    assert calculate_score(10, 10) == 100
    assert calculate_score(7, 10) == 70
    assert calculate_score(0, 5) == 0
    with pytest.raises(ValueError):
        calculate_score(11, 10)
    with pytest.raises(ValueError):
        calculate_score(5, 0)

def test_6_mixed_distribution_ratios():
    # Для 10 питань: 1 matching (10%), 3 multiple (30%), 6 single (60%)
    dist10 = calculate_mixed_distribution(10)
    assert dist10 == {"single": 6, "multiple": 3, "matching": 1}
    assert sum(dist10.values()) == 10

    # Для 20 питань: 2 matching (10%), 6 multiple (30%), 12 single (60%)
    dist20 = calculate_mixed_distribution(20)
    assert dist20 == {"single": 12, "multiple": 6, "matching": 2}
    assert sum(dist20.values()) == 20

    # Для мінімальних 3 питань
    dist3 = calculate_mixed_distribution(3)
    assert dist3 == {"single": 1, "multiple": 1, "matching": 1}

def test_7_single_choice_validation():
    options = ["Аристотель", "Платон", "Сократ", "Декарт"]
    assert validate_single_choice(options, 0) is True
    assert validate_single_choice(options, 4) is False  # невірний індекс
    assert validate_single_choice(["А", "Б", "В"], 0) is False  # менше 4 варіантів
    assert validate_single_choice(["А", "А", "Б", "В"], 0) is False  # дублікати

def test_8_multiple_choice_validation():
    options = ["Python", "FastAPI", "React", "Linux"]
    assert validate_multiple_choice(options, [0, 1]) is True
    assert validate_multiple_choice(options, [0, 1, 2]) is True
    assert validate_multiple_choice(options, [0]) is False  # менше 2 варіантів
    assert validate_multiple_choice(options, [0, 1, 2, 3]) is False  # всі 4 варіанти не дозволені

def test_9_matching_pairs_validation():
    terms = ["HTML", "CSS", "SQL", "Python"]
    descs = ["Розмітка", "Стилі", "Бази даних", "Мова бекенду"]
    assert validate_matching_pairs(terms, descs, [0, 1, 2, 3]) is True
    assert validate_matching_pairs(terms, descs, [0, 0, 1, 2]) is False  # повтор індексу

def test_10_mask_email():
    assert mask_email("denys@gmail.com") == "d***s@gmail.com"
    assert mask_email("ya@knu.ua") == "y*@knu.ua"
    assert mask_email("plain-text") == "plain-text"
