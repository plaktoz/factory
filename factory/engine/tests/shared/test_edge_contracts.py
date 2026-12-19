"""Edge cases of small contracts other modules lean on: boundary values, empty and malformed input, ordering under
threads, idempotency, retries and error codes. Every test here is `unit`: no process, no git, no clock that waits."""

from __future__ import annotations

import json
import threading

import pytest

from factory_engine import rework, slots
from factory_engine.adapters.worker.fake import failed, ok
from factory_engine.atomic import append_jsonl, read_jsonl, write_json_atomic
from factory_engine.clock import FakeClock
from factory_engine.errors import CATALOGUE, FactoryError
from factory_engine.gitops import _classify


def _transient() -> FactoryError:
    code = next(c for c, e in CATALOGUE.items() if e.kind == "transient")
    return FactoryError(code, "down")


# ---- retries: rework.with_backoff -------------------------------------------------------------------------------------

def test_backoff_with_no_delays_tries_once_and_raises_the_transient_error_without_waiting():
    clock = FakeClock()
    calls = []

    def down():
        calls.append(1)
        raise _transient()

    with pytest.raises(FactoryError) as e:
        rework.with_backoff(down, delays=(), clock=clock)
    assert len(calls) == 1 and clock.sleeps == [] and e.value.kind == "transient"


def test_backoff_makes_one_more_try_than_it_has_delays_and_waits_each_in_order():
    clock = FakeClock()
    calls = []

    def down():
        calls.append(1)
        raise _transient()

    with pytest.raises(FactoryError):
        rework.with_backoff(down, delays=(1, 2, 3), clock=clock)
    assert len(calls) == 4 and clock.sleeps == [1, 2, 3]


def test_backoff_returns_the_first_success_and_waits_no_more():
    clock = FakeClock()
    results = iter([_transient(), "done", "never"])

    def flaky():
        r = next(results)
        if isinstance(r, Exception):
            raise r
        return r

    assert rework.with_backoff(flaky, clock=clock) == "done"
    assert clock.sleeps == [rework.DEFAULT_DELAYS[0]]


def test_backoff_raises_the_last_transient_error_not_the_first():
    clock = FakeClock()
    errors = iter([FactoryError("git.network", "first"), FactoryError("git.network", "last")])

    def down():
        raise next(errors)

    with pytest.raises(FactoryError, match="last"):
        rework.with_backoff(down, delays=(0,), clock=clock)


def test_backoff_does_not_retry_a_failed_attempt_that_is_not_a_rate_limit():
    clock = FakeClock()
    calls = []
    result = failed("crash")

    def worker():
        calls.append(1)
        return result

    assert rework.with_backoff(worker, clock=clock) is result
    assert len(calls) == 1 and clock.sleeps == []


def test_backoff_does_not_retry_a_value_error_and_lets_it_through_unchanged():
    clock = FakeClock()
    with pytest.raises(ValueError, match="bad input"):
        rework.with_backoff(lambda: (_ for _ in ()).throw(ValueError("bad input")), clock=clock)
    assert clock.sleeps == []


@pytest.mark.parametrize("attempt, retries, again", [(1, 0, False), (0, 0, True), (2, 2, True), (3, 2, False),
                                                     (1, 1, True), (2, 1, False)])
def test_may_retry_is_true_up_to_and_including_the_retry_count(attempt, retries, again):
    assert rework.may_retry(attempt, retries) is again


# ---- error contracts: git stderr to catalogue codes -------------------------------------------------------------------

@pytest.mark.parametrize("stderr, args, code", [
    ("fatal: Unable to create '/r/.git/index.lock': File exists.", ("commit",), "git.index_locked"),
    ("error: '/wt' contains modified or untracked files, use --force", ("worktree", "remove"), "git.worktree_dirty"),
    ("fatal: '/wt/x' already exists", ("worktree", "add"), "git.path_exists"),
    (" ! [rejected]        b -> b (non-fast-forward)\nerror: failed to push some refs", ("push",), "git.push_rejected"),
    ("husky - pre-push hook exited with code 1\nerror: failed to push some refs to 'origin'", ("push",), "git.hook_failed"),
    ("remote: Invalid username or password.\nfatal: Authentication failed", ("fetch",), "git.auth_expired"),
    ("", ("status",), "git.command_failed"),
    ("something nobody has seen", ("rev-parse",), "git.command_failed"),
])
def test_each_git_failure_maps_to_one_catalogue_code_with_a_hint(stderr, args, code):
    got, hint = _classify(stderr, args)
    assert got == code and got in CATALOGUE and hint


def test_a_rejected_line_outside_a_push_is_not_a_push_rejection():
    assert _classify("hint: Updates were rejected", ("fetch",))[0] == "git.command_failed"


def test_the_index_lock_wins_over_a_later_auth_line():
    """The first matching row decides: a held index is retried, so it must not read as an expired login."""
    assert _classify("index.lock exists\nAuthentication failed", ("pull",))[0] == "git.index_locked"


# ---- malformed input: tolerant .jsonl reads ---------------------------------------------------------------------------

def test_a_missing_or_empty_jsonl_file_reads_as_no_lines(tmp_path):
    assert read_jsonl(tmp_path / "none.jsonl") == []
    (tmp_path / "empty.jsonl").write_bytes(b"")
    assert read_jsonl(tmp_path / "empty.jsonl") == []


def test_blank_and_corrupt_middle_lines_are_skipped_and_the_whole_ones_kept_in_order(tmp_path):
    path = tmp_path / "e.jsonl"
    path.write_bytes(b'{"i":1}\n\n   \n{not json}\n{"i":2}\n')
    assert read_jsonl(path) == [{"i": 1}, {"i": 2}]


def test_a_cut_off_last_line_is_ignored_even_when_it_happens_to_be_valid_json(tmp_path):
    path = tmp_path / "e.jsonl"
    path.write_bytes(b'{"i":1}\n{"i":2}')       # no newline: the writer may still be inside this line
    assert read_jsonl(path) == [{"i": 1}]


def test_non_utf8_bytes_on_one_line_do_not_lose_the_others(tmp_path):
    path = tmp_path / "e.jsonl"
    path.write_bytes(b'{"i":1}\n\xff\xfe\n{"i":2}\n')
    assert read_jsonl(path) == [{"i": 1}, {"i": 2}]


# ---- concurrency and ordering: appends from many threads --------------------------------------------------------------

def test_lines_appended_from_many_threads_are_all_whole_and_each_thread_keeps_its_order(tmp_path):
    path = tmp_path / "events.jsonl"
    threads, per = 8, 50
    pad = "x" * 300  # long enough that a split write would show as a broken line

    def writer(t):
        for i in range(per):
            append_jsonl(path, {"t": t, "i": i, "pad": pad})

    workers = [threading.Thread(target=writer, args=(t,)) for t in range(threads)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    lines = read_jsonl(path)
    assert len(lines) == threads * per
    assert len(path.read_bytes().splitlines()) == threads * per   # no line was torn into two
    for t in range(threads):
        assert [r["i"] for r in lines if r["t"] == t] == list(range(per))


# ---- idempotency: atomic writes ---------------------------------------------------------------------------------------

def test_writing_the_same_document_twice_leaves_one_file_and_no_temp_files(tmp_path):
    path = tmp_path / "run.json"
    write_json_atomic(path, {"a": 1})
    first = path.read_bytes()
    write_json_atomic(path, {"a": 1})
    assert path.read_bytes() == first
    assert [p.name for p in tmp_path.iterdir()] == ["run.json"]


def test_a_document_that_cannot_be_written_leaves_the_old_file_and_no_temp_file(tmp_path):
    path = tmp_path / "run.json"
    write_json_atomic(path, {"a": 1})
    with pytest.raises(TypeError):
        write_json_atomic(path, {"a": object()})
    assert json.loads(path.read_text()) == {"a": 1}
    assert [p.name for p in tmp_path.iterdir()] == ["run.json"]


# ---- boundary values: worker slots ------------------------------------------------------------------------------------

def test_slots_are_all_or_none_and_a_release_frees_them_for_the_next_taker(tmp_path):
    pool = tmp_path / "slots"
    first = slots.acquire(pool, 3, 2)
    assert first is not None and len(first) == 2
    assert slots.acquire(pool, 3, 2) is None          # one free, two asked: none taken
    one = slots.acquire(pool, 3, 1)
    assert one is not None and len(one) == 1          # the one left is still free after the refusal
    slots.release_all(first + one)
    again = slots.acquire(pool, 3, 3)
    assert again is not None and len(again) == 3
    slots.release_all(again)


@pytest.mark.parametrize("limit, count, taken", [(0, 1, None), (2, 3, None), (2, 0, 0), (1, 1, 1)])
def test_slot_limits_at_their_edges(tmp_path, limit, count, taken):
    held = slots.acquire(tmp_path / "slots", limit, count)
    assert (None if held is None else len(held)) == taken
    if held:
        slots.release_all(held)


def test_slots_for_two_repos_do_not_share_a_pool(tmp_path):
    a, b = slots.repo_pool(tmp_path, "acme/api"), slots.repo_pool(tmp_path, "acme/web")
    assert a != b and "/" not in a.name
    ha, hb = slots.acquire(a, 1, 1), slots.acquire(b, 1, 1)
    assert ha is not None and hb is not None
    slots.release_all(ha + hb)


# ---- the fake clock that every engine test runs on --------------------------------------------------------------------

def test_a_zero_sleep_is_recorded_and_does_not_move_the_clock():
    clock = FakeClock()
    start = clock.now()
    clock.sleep(0)
    assert clock.sleeps == [0] and clock.now() == start


def test_a_fractional_sleep_moves_the_clock_by_exactly_that_much():
    clock = FakeClock()
    start = clock.now()
    clock.sleep(0.05)
    clock.sleep(0.05)
    assert (clock.now() - start).total_seconds() == pytest.approx(0.1)


def test_ok_and_failed_fakes_carry_the_exit_the_backoff_reads():
    assert ok(None).exit == "ok" and failed("crash").exit != "ok"
