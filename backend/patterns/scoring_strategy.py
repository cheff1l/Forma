"""Strategy Pattern implementation for quiz question evaluation and scoring.

Laboratory Work 12: Architecture refactoring & design patterns.
Decouples scoring algorithms and answer validation from the monolithic API router.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union


@dataclass
class EvaluationResult:
    earned_score: float
    max_score: float
    is_correct: bool
    feedback: str
    details: Dict[str, Any]


class ScoringStrategy(ABC):
    """Abstract Strategy interface for validating and scoring user answers."""

    @abstractmethod
    def validate(self, answer: Any, question: Dict[str, Any]) -> bool:
        """Validate if the provided answer conforms to question constraints."""
        pass

    @abstractmethod
    def evaluate(self, answer: Any, question: Dict[str, Any]) -> EvaluationResult:
        """Evaluate the answer and return detailed scoring result."""
        pass


class SingleChoiceScoringStrategy(ScoringStrategy):
    """Strategy for single choice questions (radio button semantics)."""

    def validate(self, answer: Any, question: Dict[str, Any]) -> bool:
        options = question.get("options", [])
        return isinstance(answer, int) and 0 <= answer < len(options)

    def evaluate(self, answer: Any, question: Dict[str, Any]) -> EvaluationResult:
        if not self.validate(answer, question):
            return EvaluationResult(
                earned_score=0.0,
                max_score=1.0,
                is_correct=False,
                feedback="Некоректний формат відповіді для одиночного вибору.",
                details={"error": "invalid_answer_format"},
            )

        options = question.get("options", [])
        chosen_option = options[answer]
        is_correct = bool(chosen_option.get("is_correct", False))

        return EvaluationResult(
            earned_score=1.0 if is_correct else 0.0,
            max_score=1.0,
            is_correct=is_correct,
            feedback="Правильно" if is_correct else "Неправильно",
            details={"selected_index": answer, "is_correct": is_correct},
        )


class MultipleChoiceScoringStrategy(ScoringStrategy):
    """Strategy for multiple choice questions with optional partial credit."""

    def __init__(self, allow_partial_credit: bool = False):
        self.allow_partial_credit = allow_partial_credit

    def validate(self, answer: Any, question: Dict[str, Any]) -> bool:
        options = question.get("options", [])
        if not isinstance(answer, list) or not answer:
            return False
        if len(answer) > len(options):
            return False
        if len(set(answer)) != len(answer):
            return False
        return all(isinstance(i, int) and 0 <= i < len(options) for i in answer)

    def evaluate(self, answer: Any, question: Dict[str, Any]) -> EvaluationResult:
        if not self.validate(answer, question):
            return EvaluationResult(
                earned_score=0.0,
                max_score=1.0,
                is_correct=False,
                feedback="Некоректний вибір для множинного питання.",
                details={"error": "invalid_multiple_format"},
            )

        options = question.get("options", [])
        expected_indices = {i for i, opt in enumerate(options) if opt.get("is_correct")}
        selected_indices = set(answer)

        if not expected_indices:
            return EvaluationResult(
                earned_score=0.0,
                max_score=1.0,
                is_correct=False,
                feedback="Питання не містить позначених правильних відповідей.",
                details={"error": "no_correct_options_defined"},
            )

        correctly_chosen = selected_indices.intersection(expected_indices)
        incorrectly_chosen = selected_indices.difference(expected_indices)

        if not self.allow_partial_credit:
            is_full_correct = (selected_indices == expected_indices)
            return EvaluationResult(
                earned_score=1.0 if is_full_correct else 0.0,
                max_score=1.0,
                is_correct=is_full_correct,
                feedback="Всі правильні відповіді обрано" if is_full_correct else "Неповна або неправильна відповідь",
                details={
                    "expected": sorted(list(expected_indices)),
                    "selected": sorted(list(selected_indices)),
                    "is_full_match": is_full_correct,
                },
            )

        # Partial credit calculation: correct selections minus penalties for wrong selections
        score_per_correct = 1.0 / len(expected_indices)
        earned = max(0.0, len(correctly_chosen) * score_per_correct - len(incorrectly_chosen) * score_per_correct)
        earned = round(min(1.0, earned), 2)
        is_correct = (earned == 1.0)

        return EvaluationResult(
            earned_score=earned,
            max_score=1.0,
            is_correct=is_correct,
            feedback=f"Частковий бал: {earned}/1.0" if 0 < earned < 1 else ("Правильно" if is_correct else "Неправильно"),
            details={
                "correct_hits": len(correctly_chosen),
                "false_alarms": len(incorrectly_chosen),
                "total_expected": len(expected_indices),
            },
        )


class MatchingScoringStrategy(ScoringStrategy):
    """Strategy for matching pairs questions (permutation/pairing matching)."""

    def validate(self, answer: Any, question: Dict[str, Any]) -> bool:
        options = question.get("options", [])
        if not isinstance(answer, list):
            return False
        return sorted(answer) == list(range(len(options)))

    def evaluate(self, answer: Any, question: Dict[str, Any]) -> EvaluationResult:
        if not self.validate(answer, question):
            return EvaluationResult(
                earned_score=0.0,
                max_score=1.0,
                is_correct=False,
                feedback="Некоректне співставлення пар.",
                details={"error": "invalid_matching_structure"},
            )

        expected = question.get("match_correct", [])
        if not expected or len(expected) != len(answer):
            return EvaluationResult(
                earned_score=0.0,
                max_score=1.0,
                is_correct=False,
                feedback="Еталонні пари не визначені в завданні.",
                details={"error": "missing_expected_matches"},
            )

        correct_pairs = sum(1 for user_val, exp_val in zip(answer, expected) if user_val == exp_val)
        is_full_correct = (correct_pairs == len(expected))
        fraction = round(correct_pairs / len(expected), 2)

        return EvaluationResult(
            earned_score=1.0 if is_full_correct else 0.0,
            max_score=1.0,
            is_correct=is_full_correct,
            feedback="Всі пари співставлено вірно" if is_full_correct else f"Збіглося {correct_pairs} з {len(expected)} пар",
            details={"correct_pairs": correct_pairs, "total_pairs": len(expected), "fraction": fraction},
        )


class QuizEvaluationContext:
    """Context in Strategy pattern: selects and delegates scoring to the appropriate strategy."""

    def __init__(self, strategies: Optional[Dict[str, ScoringStrategy]] = None):
        self._strategies: Dict[str, ScoringStrategy] = strategies or {
            "single": SingleChoiceScoringStrategy(),
            "multiple": MultipleChoiceScoringStrategy(allow_partial_credit=False),
            "matching": MatchingScoringStrategy(),
        }

    def register_strategy(self, question_type: str, strategy: ScoringStrategy) -> None:
        """Register or override a strategy for a question type (Open-Closed Principle)."""
        self._strategies[question_type] = strategy

    def get_strategy(self, question_type: str) -> ScoringStrategy:
        strategy = self._strategies.get(question_type)
        if not strategy:
            raise ValueError(f"Не підтримуваний тип питання: '{question_type}'")
        return strategy

    def evaluate_question(self, question: Dict[str, Any], answer: Any) -> EvaluationResult:
        q_type = question.get("type", question.get("question_type", "single"))
        strategy = self.get_strategy(q_type)
        return strategy.evaluate(answer, question)

    def evaluate_attempt(self, questions: List[Dict[str, Any]], answers: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate a full attempt across all questions using strategy delegation."""
        total_score = 0.0
        max_possible = float(len(questions))
        results = []

        for index, question in enumerate(questions):
            ans = answers.get(str(index))
            res = self.evaluate_question(question, ans)
            total_score += res.earned_score
            results.append(res)

        percentage = round((total_score / max_possible * 100), 1) if max_possible > 0 else 0.0
        return {
            "total_score": round(total_score, 2),
            "max_possible": max_possible,
            "percentage": percentage,
            "question_results": results,
            "all_passed": (total_score == max_possible),
        }
