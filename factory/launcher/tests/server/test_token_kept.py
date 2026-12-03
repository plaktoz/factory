"""The session token is kept across restarts (module 15, owner decision 2026-12-03-dashboard-keeps-its-token).

A start reuses the token in dashboard.json when the file is valid JSON with a string token and mode 0600. Any other
state makes a new token, and the old one stops working. `factory dashboard --rotate-token` always makes a new one.
"""

import json
import os
import stat
import threading
import urllib.error
import urllib.request

import pytest

from factory_launcher.server.serve import start
from factory_launcher.server.settings import Settings

from helpers import FakeLauncher


def _start(home, rotate=False):
    return start(Settings(home=home, port=0), launcher=FakeLauncher(), rotate=rotate)


def _serve(running, token):
    """Serve one GET /api/state.json with `token` (None sends no token) and return its HTTP status."""
    thread = threading.Thread(target=running.server.serve_forever, daemon=True)
    thread.start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{running.server.server_address[1]}/api/state.json",
                                     headers={"X-Factory-Token": token} if token else {})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
    finally:
        running.server.shutdown()


def _old_token(home):
    """A first start that ends the way a crash or a reboot does: the socket closes and dashboard.json stays behind.
    (`Running.close()` also deletes the file, which is what a clean stop does, so it is not used here.)"""
    running = _start(home)
    running.server.server_close()
    return running.token


def test_a_second_start_keeps_the_token_and_the_old_link_still_works(home):
    old = _old_token(home)
    again = _start(home)
    try:
        assert again.token == old
        assert again.url.endswith(f"/?token={old}")
        assert _serve(again, old) == 200
    finally:
        again.close()


def test_a_rotate_ends_the_old_token(home):
    old = _old_token(home)
    rotated = _start(home, rotate=True)
    try:
        assert rotated.token != old
        assert json.loads((home / "dashboard.json").read_text())["token"] == rotated.token
        assert _serve(rotated, old) == 403
        assert _serve(rotated, rotated.token) == 200
    finally:
        rotated.close()


@pytest.mark.parametrize("mode", [0o644, 0o640, 0o604])
def test_a_file_wider_than_0600_is_not_trusted_and_its_token_is_replaced(home, mode):
    old = _old_token(home)
    path = home / "dashboard.json"
    os.chmod(path, mode)
    again = _start(home)
    try:
        assert again.token != old
        assert again.replaced is True
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
        assert _serve(again, old) == 403
    finally:
        again.close()


@pytest.mark.parametrize("content", ["not json", "{}", '{"token": 7}', '["token"]', '{"token": ""}'])
def test_a_file_with_no_usable_token_is_replaced(home, content):
    path = home / "dashboard.json"
    path.write_text(content)
    os.chmod(path, 0o600)
    running = _start(home)
    try:
        assert len(running.token) >= 40
        assert json.loads(path.read_text())["token"] == running.token
        assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    finally:
        running.close()


def test_a_first_start_with_no_file_is_not_reported_as_replacing_old_links(home):
    running = _start(home)
    try:
        assert running.replaced is False
    finally:
        running.close()


def test_a_clean_stop_keeps_the_token_and_drops_the_pid_so_the_next_start_reuses_it(home):
    running = _start(home)
    token = running.token
    running.close()
    assert json.loads((home / "dashboard.json").read_text()) == {"token": token}
    assert stat.S_IMODE(os.stat(home / "dashboard.json").st_mode) == 0o600
    again = _start(home)
    try:
        assert again.token == token and again.replaced is False
    finally:
        again.close()


def test_a_rotate_on_a_first_start_is_not_reported_as_replacing_old_links(home):
    running = _start(home, rotate=True)
    try:
        assert running.replaced is False
    finally:
        running.close()


def test_a_rotate_over_a_kept_token_reports_that_old_links_stop_working(home):
    _old_token(home)
    rotated = _start(home, rotate=True)
    try:
        assert rotated.replaced is True
    finally:
        rotated.close()


def test_the_token_is_still_required_on_every_api_request_after_a_restart(home):
    old = _old_token(home)
    again = _start(home)
    try:
        assert _serve(again, None) == 403
        assert _serve(again, "wrong") == 403
        assert _serve(again, old) == 200
    finally:
        again.close()
