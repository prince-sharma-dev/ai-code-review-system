"""AI-assisted explanation and remediation generator with offline fallback."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .models import ReviewReport, Severity


def _offline_recommendations(report: ReviewReport) -> list[str]:
    if not report.issues:
        return [
            "No static defects detected. Consider adding edge-case unit tests and type annotations to preserve maintainability.",
        ]

    recs: list[str] = []
    high_or_crit = [
        i for i in report.issues if i.severity in {Severity.CRITICAL, Severity.HIGH}
    ]
    if high_or_crit:
        recs.append(
            f"Prioritize {len(high_or_crit)} critical/high-severity finding(s) first (starting at line {high_or_crit[0].line}: {high_or_crit[0].rule_id})."
        )

    seen_rules: set[str] = set()
    for issue in report.issues:
        if issue.rule_id in seen_rules:
            continue
        seen_rules.add(issue.rule_id)
        recs.append(f"[{issue.severity.value}] Line {issue.line}: {issue.recommendation}")
    return recs[:5]


def _call_openai_chat(code: str, report: ReviewReport, api_key: str) -> list[str] | None:
    model = os.environ.get("CODE_REVIEW_LLM_MODEL", "gpt-4o-mini")
    issue_lines = "\n".join(
        f"- Line {i.line} [{i.severity.value}] {i.rule_id}: {i.message}"
        for i in report.issues[:8]
    )
    prompt = (
        f"Language: {report.language}\n"
        f"Static score: {report.quality_score}/100 ({report.grade})\n"
        f"Detected issues:\n{issue_lines or 'None'}\n\n"
        "Give 3 concise, actionable code improvement bullet points based only on these issues and snippet:\n"
        f"```{report.language}\n{code[:2500]}\n```"
    )
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a concise senior code reviewer."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["choices"][0]["message"]["content"]
        lines = [line.lstrip("-*• ").strip() for line in text.splitlines() if line.strip()]
        return lines[:5] if lines else None
    except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError):
        return None


def enrich_with_ai_guidance(
    code: str,
    report: ReviewReport,
    use_external_llm: bool = True,
) -> ReviewReport:
    """Attach AI-assisted recommendations (uses OPENAI_API_KEY if set, else offline rules)."""
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    recommendations: list[str] | None = None
    if use_external_llm and api_key:
        recommendations = _call_openai_chat(code, report, api_key)

    report.ai_recommendations = recommendations or _offline_recommendations(report)
    return report
