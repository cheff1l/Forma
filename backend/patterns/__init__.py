"""Design Patterns Package for Laboratory Work 12.
Includes:
- Strategy Pattern (Scoring & Evaluation)
- Observer Pattern (Test Event Notifications & Logging)
- Factory Method Pattern (Question Instantiation)
"""
from .scoring_strategy import (
    ScoringStrategy,
    SingleChoiceScoringStrategy,
    MultipleChoiceScoringStrategy,
    MatchingScoringStrategy,
    QuizEvaluationContext,
    EvaluationResult,
)
from .observer import (
    TestObserver,
    AuditLogObserver,
    UserStatisticsObserver,
    NotificationObserver,
    TestEventPublisher,
    TestCompletedEvent,
)
from .question_factory import (
    Question,
    SingleChoiceQuestion,
    MultipleChoiceQuestion,
    MatchingQuestion,
    QuestionCreator,
    SingleChoiceQuestionCreator,
    MultipleChoiceQuestionCreator,
    MatchingQuestionCreator,
    QuestionFactory,
)

__all__ = [
    "ScoringStrategy",
    "SingleChoiceScoringStrategy",
    "MultipleChoiceScoringStrategy",
    "MatchingScoringStrategy",
    "QuizEvaluationContext",
    "EvaluationResult",
    "TestObserver",
    "AuditLogObserver",
    "UserStatisticsObserver",
    "NotificationObserver",
    "TestEventPublisher",
    "TestCompletedEvent",
    "Question",
    "SingleChoiceQuestion",
    "MultipleChoiceQuestion",
    "MatchingQuestion",
    "QuestionCreator",
    "SingleChoiceQuestionCreator",
    "MultipleChoiceQuestionCreator",
    "MatchingQuestionCreator",
    "QuestionFactory",
]
