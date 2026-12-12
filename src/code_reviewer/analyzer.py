"""Static code analysis engine and deterministic quality scoring."""

from __future__ import annotations

import ast
import re

from .models import ReviewIssue, ReviewReport, SEVERITY_PENALTIES, Severity


def _compute_grade(score: int) -> str:
    if score >= 95:
        return "A+"
    if score >= 85:
        return "A"
    if score >= 75:
        return "B"
    if score >= 60:
        return "C"
    if score >= 45:
        return "D"
    return "F"


def _compute_score(issues: list[ReviewIssue]) -> int:
    penalty = sum(SEVERITY_PENALTIES[issue.severity] for issue in issues)
    return max(0, 100 - penalty)


class _PythonASTVisitor(ast.NodeVisitor):
    """Collects structural, security, and maintainability findings from Python AST."""

    def __init__(self) -> None:
        self.issues: list[ReviewIssue] = []
        self.imported_names: dict[str, int] = {}
        self.used_names: set[str] = set()
        self._nesting_depth = 0

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            bound = alias.asname or alias.name.split(".")[0]
            self.imported_names.setdefault(bound, node.lineno)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name == "*":
                self.issues.append(
                    ReviewIssue(
                        rule_id="PY-WILDCARD-IMPORT",
                        severity=Severity.MEDIUM,
                        line=node.lineno,
                        message="Wildcard import ('from ... import *') pollutes namespace.",
                        explanation="Wildcard imports obscure where symbols originate and can shadow names.",
                        recommendation="Import only explicit symbols needed by the module.",
                    )
                )
            else:
                bound = alias.asname or alias.name
                self.imported_names.setdefault(bound, node.lineno)
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            self.used_names.add(node.id)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
            self.issues.append(
                ReviewIssue(
                    rule_id="PY-SEC-EVAL",
                    severity=Severity.HIGH,
                    line=node.lineno,
                    message=f"Unsafe dynamic code execution via '{node.func.id}()'.",
                    explanation="Calling eval() or exec() on untrusted input enables arbitrary code execution.",
                    recommendation="Replace with ast.literal_eval() or explicit dispatch tables.",
                )
            )
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self.issues.append(
                ReviewIssue(
                    rule_id="PY-BARE-EXCEPT",
                    severity=Severity.MEDIUM,
                    line=node.lineno,
                    message="Bare 'except:' catches system-exiting exceptions.",
                    explanation="Bare except clauses swallow KeyboardInterrupt and SystemExit, masking failures.",
                    recommendation="Catch specific exception types such as 'except ValueError as exc:'.",
                )
            )
        self.generic_visit(node)

    def _check_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        # Mutable default arguments
        for default in list(node.args.defaults) + [
            d for d in node.args.kw_defaults if d is not None
        ]:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.issues.append(
                    ReviewIssue(
                        rule_id="PY-MUTABLE-DEFAULT",
                        severity=Severity.HIGH,
                        line=node.lineno,
                        message=f"Mutable default argument in function '{node.name}'.",
                        explanation="Default mutable objects are shared across calls and cause subtle state leaks.",
                        recommendation="Use 'None' as the default and initialize inside the function body.",
                    )
                )
                break

        # Missing docstring on public functions
        if not node.name.startswith("_") and ast.get_docstring(node) is None:
            self.issues.append(
                ReviewIssue(
                    rule_id="PY-MISSING-DOCSTRING",
                    severity=Severity.LOW,
                    line=node.lineno,
                    message=f"Public function '{node.name}' lacks a docstring.",
                    explanation="Docstrings clarify expected inputs, outputs, and side effects for reviewers.",
                    recommendation="Add a concise triple-quoted docstring summarizing behavior.",
                )
            )

        # Function length check
        if node.end_lineno is not None and (node.end_lineno - node.lineno) > 40:
            self.issues.append(
                ReviewIssue(
                    rule_id="PY-LONG-FUNCTION",
                    severity=Severity.MEDIUM,
                    line=node.lineno,
                    message=f"Function '{node.name}' spans {node.end_lineno - node.lineno} lines (>40).",
                    explanation="Long functions mix responsibilities and are harder to test in isolation.",
                    recommendation="Extract cohesive sub-steps into smaller helper functions.",
                )
            )

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def _visit_control_flow(self, node: ast.AST) -> None:
        self._nesting_depth += 1
        if self._nesting_depth == 4:
            self.issues.append(
                ReviewIssue(
                    rule_id="PY-DEEP-NESTING",
                    severity=Severity.MEDIUM,
                    line=getattr(node, "lineno", 1),
                    message="Control flow nested 4+ levels deep.",
                    explanation="Deep nesting increases cognitive load and hides edge-case branches.",
                    recommendation="Use early returns or guard clauses to flatten control flow.",
                )
            )
        self.generic_visit(node)
        self._nesting_depth -= 1

    def visit_If(self, node: ast.If) -> None:
        self._visit_control_flow(node)

    def visit_For(self, node: ast.For) -> None:
        self._visit_control_flow(node)

    def visit_While(self, node: ast.While) -> None:
        self._visit_control_flow(node)

    def finalize_unused_imports(self) -> None:
        for name, lineno in self.imported_names.items():
            if name not in self.used_names:
                self.issues.append(
                    ReviewIssue(
                        rule_id="PY-UNUSED-IMPORT",
                        severity=Severity.LOW,
                        line=lineno,
                        message=f"Imported symbol '{name}' appears unused.",
                        explanation="Unused imports add noise and slow module startup.",
                        recommendation=f"Remove unused import '{name}' if not re-exported.",
                    )
                )


def _analyze_python(code: str) -> list[ReviewIssue]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [
            ReviewIssue(
                rule_id="PY-SYNTAX-ERROR",
                severity=Severity.CRITICAL,
                line=exc.lineno or 1,
                message=f"Syntax error: {exc.msg}",
                explanation="Python cannot compile code with syntax errors.",
                recommendation="Fix syntax near the highlighted line and re-run review.",
            )
        ]

    visitor = _PythonASTVisitor()
    visitor.visit(tree)
    visitor.finalize_unused_imports()
    return sorted(visitor.issues, key=lambda item: item.line)


def _analyze_c_or_java(code: str, language: str) -> list[ReviewIssue]:
    issues: list[ReviewIssue] = []
    lines = code.splitlines()
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if language == "c":
            if re.search(r"\b(gets|strcpy|strcat|sprintf)\s*\(", stripped):
                issues.append(
                    ReviewIssue(
                        rule_id="C-UNSAFE-BUFFER-FN",
                        severity=Severity.HIGH,
                        line=idx,
                        message="Potentially unsafe unbounded C string/buffer call.",
                        explanation="Functions like gets/strcpy/sprintf lack bounds checks and risk buffer overflows.",
                        recommendation="Prefer bounded alternatives such as fgets, strncpy/strlcpy, or snprintf.",
                    )
                )
        if language == "java":
            if re.search(r"catch\s*\([^)]*\)\s*\{\s*\}", stripped):
                issues.append(
                    ReviewIssue(
                        rule_id="JAVA-EMPTY-CATCH",
                        severity=Severity.MEDIUM,
                        line=idx,
                        message="Empty catch block silently swallows exceptions.",
                        explanation="Ignoring exceptions hides runtime failures during debugging.",
                        recommendation="Log the exception or rethrow a domain-specific exception.",
                    )
                )
            if "System.out.println" in stripped:
                issues.append(
                    ReviewIssue(
                        rule_id="JAVA-STDOUT-DEBUG",
                        severity=Severity.LOW,
                        line=idx,
                        message="Direct System.out.println found.",
                        explanation="Production code benefits from structured logging instead of stdout prints.",
                        recommendation="Replace debug prints with a logger (e.g., SLF4J / java.util.logging).",
                    )
                )
        if len(line) > 110:
            issues.append(
                ReviewIssue(
                    rule_id="STYLE-LINE-LENGTH",
                    severity=Severity.INFO,
                    line=idx,
                    message=f"Line exceeds 110 characters ({len(line)} chars).",
                    explanation="Very long lines reduce readability in side-by-side diffs.",
                    recommendation="Wrap long expressions across lines.",
                )
            )
    return issues


def analyze_code(code: str, language: str) -> ReviewReport:
    """Run static analysis and produce a ReviewReport (before AI enrichment)."""
    if language == "python":
        issues = _analyze_python(code)
    else:
        issues = _analyze_c_or_java(code, language)

    score = _compute_score(issues)
    grade = _compute_grade(score)
    summary = (
        f"Analyzed {len(code.splitlines())} lines of {language.upper()}: "
        f"found {len(issues)} issue(s), quality score {score}/100 ({grade})."
    )
    return ReviewReport(
        language=language,
        quality_score=score,
        grade=grade,
        summary=summary,
        issues=issues,
    )
