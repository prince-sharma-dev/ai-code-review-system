# Software Requirements Specification (SRS)
## AI-Based Code Review System

### 1. Purpose
Provide developers and computer science students with an automated, structured code review platform combining deterministic static analysis and AI-assisted remediation recommendations.

### 2. Functional Requirements
- **FR-1 User Authentication:** Users register and authenticate via salted PBKDF2-HMAC-SHA256 credential verification and receive session tokens.
- **FR-2 Code & Language Submission:** Users submit source code snippets (`python`, `java`, `c`) via Web UI, HTTP API, or CLI.
- **FR-3 Input Validation:** Reject unsupported languages, empty code payloads, or oversized inputs (`> 50,000` characters).
- **FR-4 Static Analysis:** Parse Python AST (detecting syntax errors, dynamic `eval`/`exec`, bare `except`, mutable default arguments, unused imports, deep nesting, missing docstrings, long functions) and apply Java/C safety checks.
- **FR-5 AI-Assisted Recommendations:** Generate concrete remediation guidance via configured LLM provider with deterministic offline fallback.
- **FR-6 Output & History Persistence:** Produce issue severity levels (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO`), `0–100` code-quality score + grade, and persist reports in SQLite.

### 3. Non-Functional Requirements
- **NFR-1 Security:** Passwords are never stored in plaintext; constant-time hash comparison (`hmac.compare_digest`) prevents timing leaks.
- **NFR-2 Reliability:** Offline fallback guarantees deterministic output even when external LLM APIs are unreachable.
- **NFR-3 Maintainability:** Modular separation across `auth`, `validator`, `analyzer`, `ai_advisor`, `storage`, and transport layers.
