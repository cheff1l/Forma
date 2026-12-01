"""Observer Pattern implementation for test lifecycle events.

Laboratory Work 12: Architecture refactoring & design patterns.
Decouples post-completion side-effects (audit logging, user statistics, notifications)
from test attempt submission.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class TestCompletedEvent:
    __test__ = False
    attempt_id: int
    user_id: int
    username: str
    test_id: int
    test_title: str
    earned_score: float
    total_questions: int
    percentage: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class TestObserver(ABC):
    """Abstract Observer interface listening to test lifecycle changes."""
    __test__ = False

    @abstractmethod
    def on_test_completed(self, event: TestCompletedEvent) -> None:
        """Handle test completed event."""
        pass


class AuditLogObserver(TestObserver):
    """Observer responsible for persistent audit logging of test completions."""

    def __init__(self):
        self.logs: List[Dict[str, Any]] = []

    def on_test_completed(self, event: TestCompletedEvent) -> None:
        entry = {
            "type": "AUDIT_TEST_COMPLETED",
            "attempt_id": event.attempt_id,
            "user_id": event.user_id,
            "username": event.username,
            "test_id": event.test_id,
            "score": event.earned_score,
            "total": event.total_questions,
            "percentage": event.percentage,
            "timestamp": event.timestamp.isoformat(),
        }
        self.logs.append(entry)


class UserStatisticsObserver(TestObserver):
    """Observer tracking aggregate student performance metrics in real time."""

    def __init__(self):
        # Maps user_id -> stats dictionary
        self.stats_by_user: Dict[int, Dict[str, Any]] = {}

    def on_test_completed(self, event: TestCompletedEvent) -> None:
        stats = self.stats_by_user.setdefault(
            event.user_id,
            {"attempts": 0, "total_score": 0.0, "total_possible": 0, "avg_percentage": 0.0},
        )
        stats["attempts"] += 1
        stats["total_score"] += event.earned_score
        stats["total_possible"] += event.total_questions
        stats["avg_percentage"] = round((stats["total_score"] / stats["total_possible"]) * 100, 1)

    def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        return self.stats_by_user.get(user_id, {"attempts": 0, "avg_percentage": 0.0})


class NotificationObserver(TestObserver):
    """Observer dispatching notifications to friends or test instructors."""

    def __init__(self):
        self.notifications: List[Dict[str, Any]] = []

    def on_test_completed(self, event: TestCompletedEvent) -> None:
        notification = {
            "recipient": "author",
            "message": f"Користувач {event.username} щойно завершив тест '{event.test_title}' з результатом {event.percentage}%.",
            "test_id": event.test_id,
            "user_id": event.user_id,
            "created_at": event.timestamp.isoformat(),
        }
        self.notifications.append(notification)


class TestEventPublisher:
    """Subject / Publisher in Observer Pattern managing subscriber list and dispatching events."""
    __test__ = False

    def __init__(self):
        self._observers: List[TestObserver] = []

    def subscribe(self, observer: TestObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: TestObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: TestCompletedEvent) -> None:
        for observer in self._observers:
            observer.on_test_completed(event)

    @property
    def observer_count(self) -> int:
        return len(self._observers)
