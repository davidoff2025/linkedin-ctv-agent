from __future__ import annotations

import html
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from app.config import Settings
from app.linkedin.oauth import build_authorization_url, exchange_code_for_token, fetch_person_urn
from app.linkedin.token_store import LinkedInToken, save_token


def run_linkedin_auth(settings: Settings) -> None:
    if not settings.linkedin_client_id or not settings.linkedin_client_secret:
        raise RuntimeError("Missing LINKEDIN_CLIENT_ID or LINKEDIN_CLIENT_SECRET in .env.")
    auth_url, expected_state = build_authorization_url(settings)
    done = threading.Event()
    result: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path != urlparse(settings.linkedin_redirect_uri).path:
                self.send_error(404)
                return

            params = parse_qs(parsed.query)
            if params.get("state", [""])[0] != expected_state:
                self.send_error(400, "Invalid OAuth state")
                return
            if "error" in params:
                message = params.get("error_description", params["error"])[0]
                result["error"] = message
                self._send_html(f"<p>LinkedIn authorization failed: {html.escape(message)}</p>")
                done.set()
                return

            code = params.get("code", [""])[0]
            if not code:
                self.send_error(400, "Missing OAuth code")
                return

            try:
                token_payload = exchange_code_for_token(settings, code)
                person_urn = fetch_person_urn(
                    token_payload["access_token"],
                    settings.request_timeout_seconds,
                )
                save_token(
                    settings.linkedin_token_path,
                    LinkedInToken(
                        access_token=token_payload["access_token"],
                        expires_at=int(token_payload.get("expires_at") or 0),
                        person_urn=person_urn,
                        scope=token_payload.get("scope", settings.linkedin_scopes),
                    ),
                )
                result["ok"] = "1"
                self._send_html("<p>LinkedIn authorization saved. You can close this window.</p>")
            except Exception as exc:
                result["error"] = str(exc)
                self._send_html(
                    "<p>LinkedIn authorization failed. Check the terminal for details.</p>"
                )
            finally:
                done.set()

        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_html(self, body: str) -> None:
            encoded = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    server = ThreadingHTTPServer((settings.review_host, settings.review_port), Handler)
    print("Opening LinkedIn authorization page...")
    print(f"Listening for OAuth callback at {settings.linkedin_redirect_uri}")
    webbrowser.open(auth_url)
    while not done.is_set():
        server.handle_request()
    server.server_close()
    if result.get("error"):
        raise RuntimeError(result["error"])
    print(f"LinkedIn token saved to {settings.linkedin_token_path}")
