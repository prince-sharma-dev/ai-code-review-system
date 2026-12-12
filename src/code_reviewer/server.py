"""Zero-dependency HTTP server and dark Bento dashboard UI for code reviews."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .ai_advisor import enrich_with_ai_guidance
from .analyzer import analyze_code
from .auth import AuthService
from .storage import ReviewHistoryStore
from .validator import ValidationError, validate_submission

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Code Review System</title>
  <style>
    :root { --bg:#0B0F17; --card:#131B29; --border:#2D3B4E; --cyan:#38BDF8; --amber:#F59E0B; --text:#F8FAFC; --muted:#94A3B8; }
    * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
    body { margin:0; padding:24px; background:var(--bg); color:var(--text); }
    .grid { max-width:1100px; margin:0 auto; display:grid; grid-template-columns:1.2fr 0.8fr; gap:18px; }
    .card { background:var(--card); border:2px solid var(--border); border-radius:16px; padding:20px; }
    .full { grid-column: 1 / -1; }
    h1 { margin:0 0 6px; font-size:24px; }
    .tag { color:var(--cyan); font-family:monospace; font-size:12px; letter-spacing:1px; }
    textarea, select, button { width:100%; border-radius:10px; border:1.5px solid var(--border); background:#0B111C; color:var(--text); padding:10px; margin-top:10px; }
    textarea { min-height:240px; font-family:Consolas, monospace; font-size:13px; }
    button { background:var(--cyan); color:#0B0F17; font-weight:700; cursor:pointer; border:none; }
    .score { font-size:44px; font-weight:800; color:var(--cyan); }
    .issue { background:#0B111C; border-left:4px solid var(--amber); padding:10px 12px; border-radius:8px; margin-top:10px; }
    .muted { color:var(--muted); font-size:13px; }
  </style>
</head>
<body>
  <div class="grid">
    <div class="card full">
      <div class="tag">AI-BASED CODE REVIEW SYSTEM</div>
      <h1>Static + AI-Assisted Review Workbench</h1>
      <div class="muted">Submit Python, Java, or C code for AST validation, severity triage, quality scoring, and review history.</div>
    </div>
    <div class="card">
      <div class="tag">01 // SUBMIT SOURCE</div>
      <select id="lang">
        <option value="python">Python</option>
        <option value="java">Java</option>
        <option value="c">C Programming</option>
      </select>
      <textarea id="code">def process(items=[]):
    try:
        return eval(items[0])
    except:
        return None</textarea>
      <button onclick="runReview()">Run Code Review</button>
    </div>
    <div class="card">
      <div class="tag">02 // QUALITY SCORE & FINDINGS</div>
      <div id="score" class="score">-- / 100</div>
      <div id="summary" class="muted">Submit code to generate review metrics.</div>
      <div id="issues"></div>
    </div>
  </div>
  <script>
    async function runReview() {
      const res = await fetch('/api/review', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ language: document.getElementById('lang').value, code: document.getElementById('code').value })
      });
      const data = await res.json();
      if (!res.ok) { document.getElementById('summary').textContent = data.error; return; }
      document.getElementById('score').textContent = data.quality_score + ' / 100 (' + data.grade + ')';
      document.getElementById('summary').textContent = data.summary;
      document.getElementById('issues').innerHTML = data.issues.map(i =>
        `<div class="issue"><strong>[${i.severity}] Line ${i.line} · ${i.rule_id}</strong><div>${i.message}</div><div class="muted">${i.recommendation}</div></div>`
      ).join('') || '<div class="issue">No issues detected!</div>';
    }
  </script>
</body>
</html>
"""


class CodeReviewApp:
    """Application container holding auth and persistent review store."""

    def __init__(self, db_path: str = "reviews.db") -> None:
        self.auth = AuthService()
        self.store = ReviewHistoryStore(db_path=db_path)


def create_handler(app: CodeReviewApp) -> type[BaseHTTPRequestHandler]:
    """Bind request handler class to application state."""

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/":
                html = DASHBOARD_HTML.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return
            if self.path == "/api/history":
                self._send_json(HTTPStatus.OK, {"history": app.store.list_history()})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/api/review":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length)
            try:
                body = json.loads(raw_body.decode("utf-8"))
                code, lang = validate_submission(body.get("code", ""), body.get("language", ""))
            except (json.JSONDecodeError, ValidationError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            username = str(body.get("username", "guest")).strip() or "guest"
            report = enrich_with_ai_guidance(code, analyze_code(code, lang))
            record_id = app.store.save_report(username, report)
            payload = report.to_dict()
            payload["review_id"] = record_id
            self._send_json(HTTPStatus.OK, payload)

    return Handler


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the local HTTP server."""
    app = CodeReviewApp()
    server = ThreadingHTTPServer((host, port), create_handler(app))
    print(f"AI Code Review Workbench running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.store.close()
        server.server_close()


if __name__ == "__main__":
    run_server()
