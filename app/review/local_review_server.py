from __future__ import annotations

import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from app.config import Settings
from app.linkedin.errors import LinkedInError
from app.linkedin.service import publish_draft
from app.storage.db import connect, get_draft


def run_review_server(settings: Settings, draft_id: int) -> None:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._render_review()
                return
            self.send_error(404)

        def do_POST(self) -> None:
            if self.path == "/approve":
                self._approve_and_publish()
                return
            self.send_error(404)

        def log_message(self, format: str, *args: object) -> None:
            return

        def _render_review(self) -> None:
            with connect(settings.database_path) as conn:
                draft = get_draft(conn, draft_id)
            image_html = ""
            if draft.image_path:
                image_src = html.escape(draft.image_path)
                image_html = f'<p><img src="{image_src}" alt="Draft image" /></p>'
            body = f"""
            <html><head><title>LinkedIn Draft Review</title>
            <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif;
              max-width: 880px; margin: 40px auto; line-height: 1.5; }}
            img {{ max-width: 420px; border: 1px solid #ddd; }}
            pre {{ white-space: pre-wrap; background: #f6f8fa; padding: 18px; border-radius: 8px; }}
            button {{ font-size: 16px; padding: 10px 16px; }}
            </style></head><body>
            <h1>Review LinkedIn Draft #{draft.id}</h1>
            <p><strong>Topic:</strong> {html.escape(draft.topic_title)}</p>
            <p><a href="{html.escape(draft.topic_url)}">Source article</a></p>
            {image_html}
            <pre>{html.escape(draft.post_text)}</pre>
            <form method="post" action="/approve">
              <button type="submit">Approve and publish to LinkedIn</button>
            </form>
            <p>Authorize first with <code>python main.py linkedin-auth</code>.</p>
            <p>Close this window to keep the draft unpublished.</p>
            </body></html>
            """
            self._send_html(body)

        def _approve_and_publish(self) -> None:
            try:
                post_id = publish_draft(settings, str(draft_id))
            except FileNotFoundError as exc:
                self.send_error(403, str(exc))
                return
            except LinkedInError as exc:
                self.send_error(502, str(exc))
                return
            self._send_html(f"<p>Published to LinkedIn: {html.escape(post_id)}</p>")

        def _send_html(self, body: str) -> None:
            encoded = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    server = ThreadingHTTPServer((settings.review_host, settings.review_port), Handler)
    print(f"Review page: http://{settings.review_host}:{settings.review_port}/")
    server.serve_forever()
