"""Core domain models for the AI-Based Code Review System."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Severity(str, Enum):
    """Severity classification for detected code issues."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


SEVERITY_PENALTIES: dict[Severity, int] = {
    Severity.CRITICAL: 30,
    Severity.HIGH: 15,
    Severity.MEDIUM: 8,
    Severity.LOW: 3,
    Severity.INFO: 0,
}


@dataclass(slots=True)
class ReviewIssue:
    """Single static-analysis or review finding."""

    rule_id: str
    severity: Severity
    line: int
    message: str
    explanation: str
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize finding to a JSON-friendly dictionary."""
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass(slots=True)
class ReviewReport:
    """Complete review result returned to the user and stored in history."""

    language: str
    quality_score: int
    grade: str
    summary: str
    issues: list[ReviewIssue] = field(default_factory=list)
    ai_recommendations: list[str] = field(default_factory=list)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict[str, Any]:
        """Serialize complete report to JSON-compatible structure."""
        return {
            "language": self.language,
            "quality_score": self.quality_score,
            "grade": self.grade,
            "summary": self.summary,
            "issue_count": len(self.issues),
            "issues": [issue.to_dict() for issue in self.issues],
            "ai_recommendations": list(self.ai_recommendations),
            "created_at": self.created_at,
        }
