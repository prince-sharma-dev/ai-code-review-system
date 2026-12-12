"""CLI runner for reviewing local source files."""

from __future__ import annotations

import argparse
from pathlib import Path

from .ai_advisor import enrich_with_ai_guidance
from .analyzer import analyze_code
from .validator import validate_submission

EXTENSION_LANGUAGE_MAP = {
    ".py": "python",
    ".java": "java",
    ".c": "c",
}


def review_file(file_path: Path, language: str | None = None) -> int:
    """Analyze a single source file and print a structured review report."""
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return 1

    detected_lang = language or EXTENSION_LANGUAGE_MAP.get(file_path.suffix.lower())
    if not detected_lang:
        print(f"Error: Cannot infer language for '{file_path.suffix}'. Pass --lang.")
        return 1

    raw_code = file_path.read_text(encoding="utf-8")
    code, clean_lang = validate_submission(raw_code, detected_lang)
    report = enrich_with_ai_guidance(code, analyze_code(code, clean_lang))

    print("=" * 64)
    print(f"AI-BASED CODE REVIEW :: {file_path.name} ({report.language.upper()})")
    print(f"Score: {report.quality_score}/100  |  Grade: {report.grade}  |  Issues: {len(report.issues)}")
    print("=" * 64)
    for issue in report.issues:
        print(f"[{issue.severity.value}] Line {issue.line} ({issue.rule_id}): {issue.message}")
        print(f"   Why: {issue.explanation}")
        print(f"   Fix: {issue.recommendation}")
    print("\nRecommendations:")
    for rec in report.ai_recommendations:
        print(f" - {rec}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AI-assisted static code review.")
    parser.add_argument("file", type=Path, help="Path to source file (.py, .java, .c)")
    parser.add_argument("--lang", choices=["python", "java", "c"], help="Override language")
    args = parser.parse_args()
    raise SystemExit(review_file(args.file, args.lang))


if __name__ == "__main__":
    main()
