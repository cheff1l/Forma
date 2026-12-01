"""Unit and Integration Tests for Design Patterns (Laboratory Work 12).

Tests:
- Strategy Pattern (Scoring & Validation)
- Observer Pattern (Event Dispatching & Subscriptions)
- Factory Method Pattern (Question Object Creation)
"""
import pytest
from datetime import datetime, timezone
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from patterns.scoring_strategy import (
    SingleChoiceScoringStrategy,
    MultipleChoiceScoringStrategy,
    MatchingScoringStrategy,
    QuizEvaluationContext,
    EvaluationResult,
    ScoringStrategy,
)
from patterns.observer import (
    TestEventPublisher,
    AuditLogObserver,
    UserStatisticsObserver,
    NotificationObserver,
    TestCompletedEvent,
)
from patterns.question_factory import (
    QuestionFactory,
    SingleChoiceQuestion,
    MultipleChoiceQuestion,
    MatchingQuestion,
    SingleChoiceQuestionCreator,
    MultipleChoiceQuestionCreator,
    MatchingQuestionCreator,
)


# ==============================================================================
# 1. STRATEGY PATTERN TESTS
# ==============================================================================

def test_1_strategy_single_choice_correct_and_incorrect():
    strategy = SingleChoiceScoringStrategy()
    question = {
        "options": [
            {"text": "Київ", "is_correct": True},
            {"text": "Львів", "is_correct": False},
            {"text": "Одеса", "is_correct": False},
            {"text": "Харків", "is_correct": False},
        ]
    }
    # Correct answer (index 0)
    res_correct = strategy.evaluate(0, question)
    assert res_correct.is_correct is True
    assert res_correct.earned_score == 1.0

    # Wrong answer (index 1)
    res_wrong = strategy.evaluate(1, question)
    assert res_wrong.is_correct is False
    assert res_wrong.earned_score == 0.0


def test_2_strategy_single_choice_invalid_payload():
    strategy = SingleChoiceScoringStrategy()
    question = {"options": [{"text": "A", "is_correct": True}, {"text": "B", "is_correct": False}]}

    assert strategy.validate(-1, question) is False
    assert strategy.validate(5, question) is False
    assert strategy.validate("0", question) is False
    assert strategy.validate(None, question) is False

    res_invalid = strategy.evaluate(99, question)
    assert res_invalid.is_correct is False
    assert res_invalid.earned_score == 0.0


def test_3_strategy_multiple_choice_all_or_nothing():
    strategy = MultipleChoiceScoringStrategy(allow_partial_credit=False)
    question = {
        "options": [
            {"text": "Python", "is_correct": True},
            {"text": "Java", "is_correct": True},
            {"text": "HTML", "is_correct": False},
            {"text": "CSS", "is_correct": False},
        ]
    }
    # Exactly both correct
    res_full = strategy.evaluate([0, 1], question)
    assert res_full.is_correct is True
    assert res_full.earned_score == 1.0

    # Only one correct chosen
    res_partial = strategy.evaluate([0], question)
    assert res_partial.is_correct is False
    assert res_partial.earned_score == 0.0

    # Correct + Incorrect chosen
    res_mixed = strategy.evaluate([0, 1, 2], question)
    assert res_mixed.is_correct is False
    assert res_mixed.earned_score == 0.0


def test_4_strategy_multiple_choice_partial_credit():
    strategy = MultipleChoiceScoringStrategy(allow_partial_credit=True)
    question = {
        "options": [
            {"text": "A", "is_correct": True},
            {"text": "B", "is_correct": True},
            {"text": "C", "is_correct": False},
            {"text": "D", "is_correct": False},
        ]
    }
    # Full correct
    res_full = strategy.evaluate([0, 1], question)
    assert res_full.earned_score == 1.0
    assert res_full.is_correct is True

    # 1 out of 2 correct chosen without penalties
    res_half = strategy.evaluate([0], question)
    assert res_half.earned_score == 0.5
    assert res_half.is_correct is False

    # 1 correct + 1 wrong (penalty cancels correct choice)
    res_penalized = strategy.evaluate([0, 2], question)
    assert res_penalized.earned_score == 0.0


def test_5_strategy_matching_pairs():
    strategy = MatchingScoringStrategy()
    question = {
        "options": [{"text": "P1"}, {"text": "P2"}, {"text": "P3"}, {"text": "P4"}],
        "match_correct": [2, 0, 3, 1],
    }
    # Exact permutation match
    res_correct = strategy.evaluate([2, 0, 3, 1], question)
    assert res_correct.is_correct is True
    assert res_correct.earned_score == 1.0

    # Wrong permutation
    res_wrong = strategy.evaluate([0, 1, 2, 3], question)
    assert res_wrong.is_correct is False
    assert res_wrong.earned_score == 0.0


def test_6_strategy_context_attempt_evaluation():
    context = QuizEvaluationContext()
    questions = [
        {"type": "single", "options": [{"text": "A", "is_correct": True}, {"text": "B", "is_correct": False}]},
        {"type": "multiple", "options": [{"text": "A", "is_correct": True}, {"text": "B", "is_correct": True}]},
        {"type": "matching", "options": [{"text": "1"}, {"text": "2"}], "match_correct": [1, 0]},
    ]
    answers = {
        "0": 0,       # Correct single (1.0)
        "1": [0, 1],  # Correct multiple (1.0)
        "2": [0, 1],  # Wrong matching ([1, 0] was expected) (0.0)
    }

    eval_result = context.evaluate_attempt(questions, answers)
    assert eval_result["total_score"] == 2.0
    assert eval_result["max_possible"] == 3.0
    assert eval_result["percentage"] == 66.7
    assert eval_result["all_passed"] is False


def test_7_strategy_open_closed_custom_extension():
    """Verify OCP: adding a new True/False strategy without modifying context."""
    class BooleanTrueFalseStrategy(ScoringStrategy):
        def validate(self, answer, question):
            return isinstance(answer, bool)

        def evaluate(self, answer, question):
            expected = question.get("expected_boolean", True)
            is_ok = (answer == expected)
            return EvaluationResult(
                earned_score=1.0 if is_ok else 0.0,
                max_score=1.0,
                is_correct=is_ok,
                feedback="Вірно" if is_ok else "Невірно",
                details={"answer": answer, "expected": expected},
            )

    context = QuizEvaluationContext()
    context.register_strategy("true_false", BooleanTrueFalseStrategy())

    tf_question = {"type": "true_false", "expected_boolean": True}
    res = context.evaluate_question(tf_question, True)
    assert res.is_correct is True
    assert res.earned_score == 1.0


# ==============================================================================
# 2. OBSERVER PATTERN TESTS
# ==============================================================================

def test_8_observer_subscription_and_dispatch():
    publisher = TestEventPublisher()
    audit_obs = AuditLogObserver()
    stats_obs = UserStatisticsObserver()
    notify_obs = NotificationObserver()

    publisher.subscribe(audit_obs)
    publisher.subscribe(stats_obs)
    publisher.subscribe(notify_obs)

    assert publisher.observer_count == 3

    event = TestCompletedEvent(
        attempt_id=101,
        user_id=42,
        username="semkovych",
        test_id=5,
        test_title="Тестування ПЗ",
        earned_score=9.0,
        total_questions=10,
        percentage=90.0,
    )

    publisher.notify(event)

    # Check AuditLogObserver received event
    assert len(audit_obs.logs) == 1
    assert audit_obs.logs[0]["attempt_id"] == 101
    assert audit_obs.logs[0]["score"] == 9.0

    # Check UserStatisticsObserver received event
    user_stats = stats_obs.get_user_stats(42)
    assert user_stats["attempts"] == 1
    assert user_stats["avg_percentage"] == 90.0

    # Check NotificationObserver received event
    assert len(notify_obs.notifications) == 1
    assert "semkovych" in notify_obs.notifications[0]["message"]


def test_9_observer_user_statistics_cumulative_updates():
    publisher = TestEventPublisher()
    stats_obs = UserStatisticsObserver()
    publisher.subscribe(stats_obs)

    # Event 1: 5/10 (50%)
    publisher.notify(TestCompletedEvent(1, 10, "denys", 1, "T1", 5.0, 10, 50.0))
    # Event 2: 10/10 (100%)
    publisher.notify(TestCompletedEvent(2, 10, "denys", 2, "T2", 10.0, 10, 100.0))

    stats = stats_obs.get_user_stats(10)
    assert stats["attempts"] == 2
    assert stats["total_score"] == 15.0
    assert stats["total_possible"] == 20
    assert stats["avg_percentage"] == 75.0


def test_10_observer_unsubscription():
    publisher = TestEventPublisher()
    audit_obs = AuditLogObserver()
    publisher.subscribe(audit_obs)
    assert publisher.observer_count == 1

    publisher.unsubscribe(audit_obs)
    assert publisher.observer_count == 0

    publisher.notify(TestCompletedEvent(1, 1, "test", 1, "T", 1.0, 1, 100.0))
    assert len(audit_obs.logs) == 0


# ==============================================================================
# 3. FACTORY METHOD PATTERN TESTS
# ==============================================================================

def test_11_factory_method_single_choice_creation():
    question = QuestionFactory.create(
        q_type="single",
        text="Яка столиця України?",
        data={"options": ["Київ", "Львів", "Харків", "Дніпро"], "correct": 0},
    )
    assert isinstance(question, SingleChoiceQuestion)
    assert question.question_type == "single"

    d = question.to_dict()
    assert d["type"] == "single"
    assert d["correct"] == 0
    assert d["options"][0]["is_correct"] is True
    assert d["options"][1]["is_correct"] is False


def test_12_factory_method_multiple_choice_creation():
    question = QuestionFactory.create(
        q_type="multiple",
        text="Оберіть реляційні СУБД:",
        data={"options": ["PostgreSQL", "MySQL", "MongoDB", "Redis"], "correct": [0, 1]},
    )
    assert isinstance(question, MultipleChoiceQuestion)
    assert question.question_type == "multiple"

    d = question.to_dict()
    assert d["correct"] == [0, 1]
    assert d["options"][0]["is_correct"] is True
    assert d["options"][1]["is_correct"] is True
    assert d["options"][2]["is_correct"] is False


def test_13_factory_method_matching_pairs_creation():
    question = QuestionFactory.create(
        q_type="matching",
        text="З'єднайте патерни з категоріями:",
        data={
            "options": ["Strategy", "Factory Method", "Observer", "Adapter"],
            "targets": ["Поведінковий", "Породжувальний", "Поведінковий", "Структурний"],
            "match_correct": [0, 1, 2, 3],
        },
    )
    assert isinstance(question, MatchingQuestion)
    assert question.question_type == "matching"

    d = question.to_dict()
    assert len(d["targets"]) == 4
    assert d["match_correct"] == [0, 1, 2, 3]


def test_14_factory_method_validation_errors():
    with pytest.raises(ValueError, match="виходить за межі"):
        QuestionFactory.create("single", "Text", {"options": ["A", "B"], "correct": 5})

    with pytest.raises(ValueError, match="хоча б одну"):
        QuestionFactory.create("multiple", "Text", {"options": ["A", "B"], "correct": []})

    with pytest.raises(ValueError, match="співпадати"):
        QuestionFactory.create("matching", "Text", {"options": ["A"], "targets": ["1", "2"], "match_correct": [0]})

    with pytest.raises(ValueError, match="Невідомий тип"):
        QuestionFactory.create("unknown_type", "Text", {})
