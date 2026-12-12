# AI-Based Code Review System

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Static Analysis](https://img.shields.io/badge/AST-Static%20Analysis-38BDF8?style=for-the-badge)
![LLM Assisted](https://img.shields.io/badge/GenAI-LLM%20Recommendations-A855F7?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-Review%20History-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

A web-based and CLI **AI-Assisted Code Review Platform** designed to help developers and students detect potential code defects, security risks, and style issues while generating actionable remediation guidance and a deterministic quality score.

---

## Core Workflow

```mermaid
flowchart LR
    A[User Auth & Session] --> B[Code & Language Submission]
    B --> C[Input Validation]
    C --> D[AST & Heuristic Static Analysis]
    D --> E[AI-Assisted Explanations]
    E --> F[Severity + Quality Score + SQLite History]
```

1. **User Authentication:** Salted PBKDF2-HMAC-SHA256 credential hashing and session tokens.
2. **Code & Language Submission:** Supports `python`, `java`, and `c` snippets via Web UI, REST API, or CLI.
3. **Input Validation:** Verifies supported language, non-empty payload, and bounded code size.
4. **Static Analysis:** Inspects Python AST (syntax errors, `eval`/`exec`, bare `except`, mutable defaults, deep nesting, function length, missing docstrings) plus Java/C safety heuristics.
5. **AI-Assisted Explanations:** Pluggable LLM adapter (`OPENAI_API_KEY` optional) with deterministic rule-based explanations when running offline.
6. **Structured Outputs & History:** Issue severity (`CRITICAL` / `HIGH` / `MEDIUM` / `LOW`), `0–100` quality score + letter grade, and persistent SQLite review history.

---

## Project Structure

```text
ai-code-review-system/
├── src/code_reviewer/
│   ├── __init__.py
│   ├── models.py        # Typed review issues, severity levels, and report dataclasses
│   ├── auth.py          # PBKDF2 password hashing and token sessions
│   ├── validator.py     # Submission validation and sanitization
│   ├── analyzer.py      # Python AST + Java/C static analyzer and quality scorer
│   ├── ai_advisor.py    # LLM remediation adapter + offline structured fallback
│   ├── storage.py       # SQLite review history repository
│   ├── server.py        # Zero-dependency Web UI + JSON API server
│   └── cli.py           # Terminal review runner
├── docs/
│   ├── SRS.md
│   ├── ARCHITECTURE_UML_DFD.md
│   └── TEST_SCENARIOS.md
└── tests/
    └── test_code_reviewer.py
```

---

## Quickstart

### Run Automated Tests
```bash
py -m unittest discover -s tests -v
```

### Run CLI Code Review
```bash
py -m src.code_reviewer.cli path/to/sample.py
```

### Launch Web Dashboard (`http://127.0.0.1:8000`)
```bash
py -m src.code_reviewer.server
```

---

## Software Engineering Artefacts

- [Software Requirements Specification (SRS)](./docs/SRS.md)
- [Data-Flow Diagrams & UML Workflow Models](./docs/ARCHITECTURE_UML_DFD.md)
- [Functional Test Scenarios](./docs/TEST_SCENARIOS.md)
