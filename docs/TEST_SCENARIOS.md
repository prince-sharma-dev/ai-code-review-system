# Functional Test Scenarios

| ID | Scenario | Input | Expected Output |
| :--- | :--- | :--- | :--- |
| TC-01 | User registration & login | Valid username + 8+ char password | Registration succeeds; login issues valid session token |
| TC-02 | Invalid login rejection | Wrong password | Raises `PermissionError` |
| TC-03 | Input validation rejection | Empty code or unsupported language (`ruby`) | Raises `ValidationError` |
| TC-04 | Python AST security & bug detection | `eval()`, bare `except:`, mutable default `[]`, unused import | Flags `PY-SEC-EVAL`, `PY-BARE-EXCEPT`, `PY-MUTABLE-DEFAULT`, `PY-UNUSED-IMPORT` and lowers quality score |
| TC-05 | Syntax error handling | Unclosed parenthesis in Python snippet | Flags `CRITICAL` `PY-SYNTAX-ERROR` |
| TC-06 | Clean Python function | Documented, clean function | High score (`>= 95`, Grade `A+`) and zero issues |
| TC-07 | Review history persistence | Save report to SQLite and query history | Retrieved record matches score, grade, and issue count |
