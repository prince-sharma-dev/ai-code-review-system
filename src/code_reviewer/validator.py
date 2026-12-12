"""Input validation for submitted code and target language."""

from __future__ import annotations

SUPPORTED_LANGUAGES: frozenset[str] = frozenset({"python", "java", "c"})
MAX_CODE_CHARS = 50_000


class ValidationError(ValueError):
    """Raised when a code submission fails validation checks."""


def validate_submission(code: str, language: str) -> tuple[str, str]:
    """Validate and normalize a code review submission.

    Returns normalized (code, language) or raises ValidationError.
    """
    if not isinstance(language, str) or not language.strip():
        raise ValidationError("Programming language is required.")

    normalized_lang = language.strip().lower()
    if normalized_lang not in SUPPORTED_LANGUAGES:
        allowed = ", ".join(sorted(SUPPORTED_LANGUAGES))
        raise ValidationError(
            f"Unsupported language '{language}'. Supported languages: {allowed}."
        )

    if not isinstance(code, str) or not code.strip():
        raise ValidationError("Submitted code cannot be empty.")

    if len(code) > MAX_CODE_CHARS:
        raise ValidationError(
            f"Submitted code exceeds maximum allowed length of {MAX_CODE_CHARS} characters."
        )

    return code.replace("\r\n", "\n"), normalized_lang
