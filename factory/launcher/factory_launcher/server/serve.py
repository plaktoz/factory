"""Starts the dashboard on 127.0.0.1 (module 15): a new session token, dashboard.json (mode 0600), then the HTTP loop.

`factory dashboard` (module 16) calls start(). Run it directly for local use:
    python -m factory_launcher.server --port 8765
"""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from dataclasses import dataclass, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from factory_engine.atomic import write_json_atomic
from factory_engine.errors import FactoryError
from factory_engine.state import factory_home

from .app import App, Response
from .launcher import Launcher, SubprocessLauncher
from .security import new_token
from .settings import DEFAULT_PORT, HOST, Settings, settings_from_home

MAX_BODY = 1_000_000  # bytes; a decision answer or a note is far smaller


@dataclass
class Running:
    server: ThreadingHTTPServer
    url: str
    token: str
    info_path: Path
    replaced: bool = False  # True when an older token was in dashboard.json and was not trusted, so its links stop working

    def close(self) -> None:
        """Stop serving. dashboard.json keeps the token, so the next start reuses it, and loses the pid and port, so
        nothing reads this process as running (module 15)."""
        self.server.server_close()
        try:
            keep_token_only(self.info_path.parent, self.token)
        except OSError:
            pass


def _handler(app: App) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "factory-dashboard"

        def _run(self, method: str) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                self._send(Response(413, b'{"ok": false, "code": "dashboard.bad_request", '
                                         b'"message": "body too large", "hint": "", "data": {}}',
                                    "application/json; charset=utf-8"))
                return
            body = self.rfile.read(length) if length else b""
            resp = app.handle(method, self.path, dict(self.headers.items()), body)
            self._send(resp)

        def _send(self, resp: Response) -> None:
            self.send_response(resp.status)
            self.send_header("Content-Type", resp.content_type)
            self.send_header("Content-Length", str(len(resp.body)))
            for k, v in resp.headers.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(resp.body)

        def do_GET(self) -> None:  # noqa: N802 - the http.server name
            self._run("GET")

        def do_POST(self) -> None:  # noqa: N802
            self._run("POST")

        def log_message(self, format: str, *args) -> None:  # quiet: the page polls every 5 s
            return None

    return Handler


def write_info(home: Path, *, pid: int, port: int, token: str) -> Path:
    """dashboard.json: the pid, the port and the token, readable by this user only (module 15)."""
    path = home / "dashboard.json"
    write_json_atomic(path, {"pid": pid, "port": port, "token": token})
    os.chmod(path, 0o600)
    return path


def keep_token_only(home: Path, token: str) -> Path:
    """dashboard.json with the token and no pid or port: what is left when the server is not running (module 15)."""
    path = home / "dashboard.json"
    write_json_atomic(path, {"token": token})
    os.chmod(path, 0o600)
    return path


def kept_token(home: Path) -> tuple[str | None, bool]:
    """The token to reuse, and whether an older token existed and was refused.

    A token is reused only when dashboard.json is valid JSON with a non-empty string `token` and its mode is exactly
    0600. Any other state (no file, unreadable, wrong shape, mode wider than 0600) gives no token, so a new one is made.
    The second value is True only when a file was there and its token is being dropped."""
    path = home / "dashboard.json"
    try:
        st = os.stat(path)
    except OSError:
        return None, False
    try:
        doc = json.loads(path.read_text())
    except (OSError, ValueError):
        return None, True
    token = doc.get("token") if isinstance(doc, dict) else None
    if not isinstance(token, str) or not token:
        return None, True
    if stat.S_IMODE(st.st_mode) != 0o600:
        return None, True
    return token, False


def start(settings: Settings, *, launcher: Launcher | None = None, token: str | None = None,
          rotate: bool = False) -> Running:
    """Bind the port (fails fast when it is taken), write dashboard.json, and return the running server. The caller
    runs serve_forever(). Port 0 asks the OS for a free port; the app then checks Host and Origin against that port.

    The token is kept across restarts (module 15): the one in dashboard.json is reused when it is trusted, unless
    `rotate` is set, which makes a new one and so ends every old link. A token passed in is used as it is."""
    prior, untrusted = kept_token(settings.home)
    if token is None:
        token = new_token() if rotate or prior is None else prior
    replaced = untrusted or (prior is not None and token != prior)
    app = App(settings, token=token, launcher=launcher or SubprocessLauncher(home=settings.home))
    try:
        server = ThreadingHTTPServer((HOST, settings.port), _handler(app))
    except OSError as e:
        raise FactoryError("dashboard.port_in_use", f"port {settings.port} on {HOST} is not free: {e}",
                           hint=f"stop the process using port {settings.port}, or pass another --port") from e
    port = server.server_address[1]
    app.settings = replace(settings, port=port)
    info = write_info(settings.home, pid=os.getpid(), port=port, token=token)
    url = f"http://{HOST}:{port}/?token={token}"
    return Running(server, url, token, info, replaced=replaced)


REPLACED_NOTE = "a new dashboard token was made, so links from an earlier start no longer work"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="factory_launcher.server", description="Run the factory dashboard.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--rotate-token", action="store_true", help="make a new token; links from earlier starts stop working")
    args = parser.parse_args(argv)
    home = factory_home()
    settings = settings_from_home(home, port=args.port)
    try:
        running = start(settings, rotate=args.rotate_token)
    except FactoryError as e:
        print(f"{e.code}: {e.message}\nhint: {e.hint}", file=sys.stderr)
        return 1
    print(running.url, flush=True)
    try:
        running.server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        running.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
