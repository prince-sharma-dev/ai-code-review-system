"""SQLite persistence layer for code review submissions and history."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .models import ReviewReport


class ReviewHistoryStore:
    """Stores and retrieves code review reports in SQLite."""

    def __init__(self, db_path: str | Path = "reviews.db") -> None:
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS review_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                language TEXT NOT NULL,
                quality_score INTEGER NOT NULL,
                grade TEXT NOT NULL,
                issue_count INTEGER NOT NULL,
                report_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def save_report(self, username: str, report: ReviewReport) -> int:
        """Persist a review report and return its generated row ID."""
        payload = json.dumps(report.to_dict())
        cursor = self._conn.execute(
            """
            INSERT INTO review_history (
                username, language, quality_score, grade, issue_count, report_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                username,
                report.language,
                report.quality_score,
                report.grade,
                len(report.issues),
                payload,
                report.created_at,
            ),
        )
        self._conn.commit()
        assert cursor.lastrowid is not None
        return int(cursor.lastrowid)

    def list_history(self, username: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        """Return recent review summaries ordered newest-first."""
        if username:
            rows = self._conn.execute(
                """
                SELECT id, username, language, quality_score, grade, issue_count, report_json, created_at
                FROM review_history
                WHERE username = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (username, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT id, username, language, quality_score, grade, issue_count, report_json, created_at
                FROM review_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["report"] = json.loads(item.pop("report_json"))
            results.append(item)
        return results

    def close(self) -> None:
        """Close the database connection."""
        self._conn.close()
