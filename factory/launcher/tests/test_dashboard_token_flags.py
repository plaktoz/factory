"""`factory dashboard --rotate-token` and the token note on a detached start (module 15, module 16 command table).

The detached child is replaced by a fake that writes the dashboard.json the real child would write, so no process
starts. The foreground path is checked through the real `start()` on port 0, with the server stopped at once.
"""

import json
from types import SimpleNamespace

import pytest

from factory_launcher import cli
from factory_launcher.server import serve


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("FACTORY_HOME", str(h))
    return h


def _parse(argv):
    return cli._parser().parse_args(["dashboard", *argv])


def test_rotate_token_is_an_option_of_the_dashboard_command(home):
    args = _parse(["--rotate-token", "--detach"])
    assert args.rotate_token is True and args.detach is True
    assert _parse([]).rotate_token is False


def test_detach_passes_rotate_to_the_child(home, monkeypatch):
    seen = {}

    def fake_spawn(argv, home):
        seen["argv"] = argv
        (home / "dashboard.json").write_text(json.dumps({"pid": 7, "port": 8765, "token": "t"}))
        return SimpleNamespace(pid=7, poll=lambda: None)

    monkeypatch.setattr(cli, "_spawn_dashboard_child", fake_spawn)
    assert cli._dashboard(_parse(["--detach", "--rotate-token"]), home) == 0
    assert "--rotate-token" in seen["argv"]


def test_detach_without_rotate_does_not_pass_it(home, monkeypatch):
    seen = {}

    def fake_spawn(argv, home):
        seen["argv"] = argv
        (home / "dashboard.json").write_text(json.dumps({"pid": 7, "port": 8765, "token": "t"}))
        return SimpleNamespace(pid=7, poll=lambda: None)

    monkeypatch.setattr(cli, "_spawn_dashboard_child", fake_spawn)
    cli._dashboard(_parse(["--detach"]), home)
    assert "--rotate-token" not in seen["argv"]


def test_the_server_main_rotates_when_asked(home, monkeypatch, capsys):
    """The child's own entry point takes --rotate-token and makes a new token over a kept one."""
    first = serve.start(_settings(home))
    old = first.token
    first.close()
    seen = {}

    real_start = serve.start

    def spy(settings, **kw):
        running = real_start(settings, **kw)
        seen["running"] = running
        running.server.serve_forever = lambda: None  # main() returns at once; its finally block closes the socket
        return running

    monkeypatch.setattr(serve, "start", spy)
    monkeypatch.setattr(serve, "settings_from_home", lambda home, port: _settings(home, port=0))
    assert serve.main(["--port", "0", "--rotate-token"]) == 0
    rotated = seen["running"]
    assert rotated.token != old
    assert rotated.replaced is True


def _settings(home, port=0):
    from factory_launcher.server.settings import Settings
    return Settings(home=home, port=port)
