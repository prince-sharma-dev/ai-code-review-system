"""Automated unit tests for the AI-Based Code Review System."""

from __future__ import annotations

import unittest

from src.code_reviewer import (
    AuthService,
    ReviewHistoryStore,
    Severity,
    ValidationError,
    analyze_code,
    enrich_with_ai_guidance,
    validate_submission,
)


class TestCodeReviewer(unittest.TestCase):
    def test_auth_register_login_and_reject_bad_password(self) -> None:
        auth = AuthService()
        auth.register("prince", "StrongPass#2026")
        token = auth.login("prince", "StrongPass#2026")
        self.assertEqual(auth.verify_token(token), "prince")
        with self.assertRaises(PermissionError):
            auth.login("prince", "WrongPassword")

    def test_validation_rejects_empty_and_unsupported_language(self) -> None:
        with self.assertRaises(ValidationError):
            validate_submission("   ", "python")
        with self.assertRaises(ValidationError):
            validate_submission("puts 'hi'", "ruby")

    def test_python_ast_detects_security_and_quality_issues(self) -> None:
        sample = (
            "import os\n"
            "def risky(items=[]):\n"
            "    try:\n"
            "        return eval(items[0])\n"
            "    except:\n"
            "        return None\n"
        )
        code, lang = validate_submission(sample, "python")
        report = enrich_with_ai_guidance(
            code, analyze_code(code, lang), use_external_llm=False
        )
        rule_ids = {issue.rule_id for issue in report.issues}
        self.assertIn("PY-UNUSED-IMPORT", rule_ids)
        self.assertIn("PY-MUTABLE-DEFAULT", rule_ids)
        self.assertIn("PY-SEC-EVAL", rule_ids)
        self.assertIn("PY-BARE-EXCEPT", rule_ids)
        self.assertIn("PY-MISSING-DOCSTRING", rule_ids)
        self.assertLess(report.quality_score, 70)
        self.assertTrue(report.ai_recommendations)

    def test_python_syntax_error_is_critical(self) -> None:
        report = analyze_code("def broken(:\n    pass", "python")
        self.assertEqual(len(report.issues), 1)
        self.assertEqual(report.issues[0].severity, Severity.CRITICAL)
        self.assertEqual(report.issues[0].rule_id, "PY-SYNTAX-ERROR")

    def test_clean_python_scores_high_and_persists_history(self) -> None:
        clean_code = (
            'def add_numbers(a: int, b: int) -> int:\n'
            '    """Return the sum of two integers."""\n'
            '    return a + b\n'
        )
        code, lang = validate_submission(clean_code, "python")
        report = enrich_with_ai_guidance(
            code, analyze_code(code, lang), use_external_llm=False
        )
        self.assertEqual(report.quality_score, 100)
        self.assertEqual(report.grade, "A+")

        store = ReviewHistoryStore(":memory:")
        row_id = store.save_report("prince", report)
        self.assertGreater(row_id, 0)
        history = store.list_history("prince")
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["quality_score"], 100)
        store.close()


if __name__ == "__main__":
    unittest.main()
