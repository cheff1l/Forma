"""Factory Method Pattern implementation for quiz question generation.

Laboratory Work 12: Architecture refactoring & design patterns.
Encapsulates instantiation and validation of specialized question types.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class Question(ABC):
    """Abstract Product representing a quiz question."""

    def __init__(self, text: str, options: List[str]):
        self.text = text
        self.options = options

    @property
    @abstractmethod
    def question_type(self) -> str:
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        pass


class SingleChoiceQuestion(Question):
    """Concrete Product: Single Choice Question."""

    def __init__(self, text: str, options: List[str], correct_index: int):
        super().__init__(text, options)
        if not (0 <= correct_index < len(options)):
            raise ValueError(f"Індекс правильної відповіді {correct_index} виходить за межі options")
        self.correct_index = correct_index

    @property
    def question_type(self) -> str:
        return "single"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.question_type,
            "text": self.text,
            "options": [{"text": opt, "is_correct": (i == self.correct_index)} for i, opt in enumerate(self.options)],
            "correct": self.correct_index,
        }


class MultipleChoiceQuestion(Question):
    """Concrete Product: Multiple Choice Question."""

    def __init__(self, text: str, options: List[str], correct_indices: List[int]):
        super().__init__(text, options)
        if not correct_indices:
            raise ValueError("Множинне питання повинно мати хоча б одну правильну відповідь")
        for idx in correct_indices:
            if not (0 <= idx < len(options)):
                raise ValueError(f"Індекс {idx} виходить за межі options")
        self.correct_indices = sorted(list(set(correct_indices)))

    @property
    def question_type(self) -> str:
        return "multiple"

    def to_dict(self) -> Dict[str, Any]:
        correct_set = set(self.correct_indices)
        return {
            "type": self.question_type,
            "text": self.text,
            "options": [{"text": opt, "is_correct": (i in correct_set)} for i, opt in enumerate(self.options)],
            "correct": self.correct_indices,
        }


class MatchingQuestion(Question):
    """Concrete Product: Matching Pairs Question."""

    def __init__(self, text: str, premises: List[str], targets: List[str], correct_map: List[int]):
        super().__init__(text, premises)
        if len(premises) != len(targets) or len(premises) != len(correct_map):
            raise ValueError("Кількість передумов, цілей та ключів співставлення має співпадати")
        self.targets = targets
        self.correct_map = correct_map

    @property
    def question_type(self) -> str:
        return "matching"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.question_type,
            "text": self.text,
            "options": [{"text": p, "is_correct": False} for p in self.options],
            "targets": self.targets,
            "match_correct": self.correct_map,
        }


class QuestionCreator(ABC):
    """Abstract Creator class declaring the factory method."""

    @abstractmethod
    def create_question(self, text: str, data: Dict[str, Any]) -> Question:
        """Factory method to be overridden by subclasses."""
        pass

    def build_and_serialize(self, text: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """An operation relying on the factory method product."""
        question = self.create_question(text, data)
        return question.to_dict()


class SingleChoiceQuestionCreator(QuestionCreator):
    def create_question(self, text: str, data: Dict[str, Any]) -> Question:
        options = data.get("options", [])
        correct = data.get("correct", 0)
        return SingleChoiceQuestion(text=text, options=options, correct_index=correct)


class MultipleChoiceQuestionCreator(QuestionCreator):
    def create_question(self, text: str, data: Dict[str, Any]) -> Question:
        options = data.get("options", [])
        correct = data.get("correct", [])
        if isinstance(correct, int):
            correct = [correct]
        return MultipleChoiceQuestion(text=text, options=options, correct_indices=correct)


class MatchingQuestionCreator(QuestionCreator):
    def create_question(self, text: str, data: Dict[str, Any]) -> Question:
        premises = data.get("options", [])
        targets = data.get("targets", [])
        correct = data.get("match_correct", list(range(len(premises))))
        return MatchingQuestion(text=text, premises=premises, targets=targets, correct_map=correct)


class QuestionFactory:
    """Convenience Registry/Dispatcher selecting the appropriate QuestionCreator."""

    _creators: Dict[str, QuestionCreator] = {
        "single": SingleChoiceQuestionCreator(),
        "multiple": MultipleChoiceQuestionCreator(),
        "matching": MatchingQuestionCreator(),
    }

    @classmethod
    def register_creator(cls, q_type: str, creator: QuestionCreator) -> None:
        cls._creators[q_type] = creator

    @classmethod
    def create(cls, q_type: str, text: str, data: Dict[str, Any]) -> Question:
        creator = cls._creators.get(q_type)
        if not creator:
            raise ValueError(f"Невідомий тип питання для створення: '{q_type}'")
        return creator.create_question(text, data)
