"""Offline CP6a-H tests: the bounded startup retry around the G2/G8 gate.

No database, socket or real server is involved. The gate is a scripted callable,
``sleep``/``clock``/``logger`` are injected, and the server run uses recording
fakes, so every assertion is deterministic and nothing waits on real time.
"""

from __future__ import annotations

import pytest
import uvicorn

import src.api as api_module
import src.api_guard as guard_module
from src.config import AppSettings
from src.db import DatabaseUnavailableError
from src.startup_retry import (
    PERMANENT_SQLSTATES,
    STARTUP_RETRY_POLICY,
    StartupRetryPolicy,
    is_transient_startup_failure,
    verify_startup_with_retry,
)
from src.startup_schema import (
    DATABASE_TARGET_INVALID,
    DATABASE_UNAVAILABLE,
    MIGRATION_LOCK_UNAVAILABLE,
    MIGRATIONS_PENDING,
    SCHEMA_INCOMPATIBLE,
    StartupSchemaError,
)

APP_DSN = "postgresql://app_user:app-secret@localhost:5432/attendance"
TEST_DSN = "postgresql://tester:test-secret@127.0.0.1:5432/attendance_test"


# ---------------------------------------------------------------------------
# Test doubles
# ---------------------------------------------------------------------------


class _DriverError(Exception):
    """Stand-in for a psycopg error: only ``sqlstate`` is consulted."""

    def __init__(self, sqlstate: str | None = None) -> None:
        super().__init__("driver detail must never reach a log line")
        self.sqlstate = sqlstate


def _refusal(code: str, *, sqlstate: str | None = None) -> StartupSchemaError:
    """A real refusal whose ``__cause__`` carries ``sqlstate``."""
    cause = _DriverError(sqlstate)
    try:
        raise StartupSchemaError(code, "fixed sanitized message") from cause
    except StartupSchemaError as exc:
        return exc


class _Clock:
    """A monotonic-clock stand-in that only moves when a test moves it."""

    def __init__(self, start: float = 0.0) -> None:
        self.value = start

    def __call__(self) -> float:
        return self.value


class _Sleeps(list):
    """Records requested delays instead of sleeping."""

    def __call__(self, seconds: float) -> None:
        self.append(seconds)


class _Log:
    """Collects rendered log lines (never touches the real handlers)."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def _record(self, message: str, args: tuple) -> None:
        self.lines.append(message % args if args else message)

    def debug(self, message: str, *args) -> None:
        self._record(message, args)

    def info(self, message: str, *args) -> None:
        self._record(message, args)

    def warning(self, message: str, *args) -> None:
        self._record(message, args)

    def error(self, message: str, *args) -> None:
        self._record(message, args)


def _run(outcomes, *, policy, sleeps=None, clock=None, log=None):
    """Drive the retry loop over ``outcomes`` (last entry repeats).

    Returns ``(attempts, raised_or_none)``; ``raised`` is the original object.
    """
    script = list(outcomes)
    state = {"index": 0}
    attempts: list[int] = []

    def verify() -> None:
        attempts.append(len(attempts) + 1)
        index = min(state["index"], len(script) - 1)
        state["index"] += 1
        outcome = script[index]
        if isinstance(outcome, BaseException):
            raise outcome

    try:
        verify_startup_with_retry(
            verify,
            policy=policy,
            sleep=_Sleeps() if sleeps is None else sleeps,
            clock=_Clock() if clock is None else clock,
            logger=_Log() if log is None else log,
        )
    except BaseException as exc:  # the original refusal, unchanged
        return attempts, exc
    return attempts, None


# ---------------------------------------------------------------------------
# Retry behaviour
# ---------------------------------------------------------------------------


def test_a_transient_failure_is_retried_until_the_gate_passes() -> None:
    policy = StartupRetryPolicy(
        max_attempts=5,
        initial_delay_seconds=0.5,
        max_delay_seconds=2.0,
        max_total_seconds=60.0,
    )
    sleeps = _Sleeps()
    unable = _refusal(DATABASE_UNAVAILABLE, sqlstate="57P03")

    attempts, raised = _run([unable, unable, None], policy=policy, sleeps=sleeps)

    assert raised is None
    assert len(attempts) == 3
    assert sleeps == [0.5, 1.0]


def test_a_passing_gate_stops_further_attempts() -> None:
    policy = StartupRetryPolicy(
        max_attempts=9,
        initial_delay_seconds=0.0,
        max_delay_seconds=0.0,
        max_total_seconds=60.0,
    )
    sleeps = _Sleeps()

    attempts, raised = _run(
        [_refusal(DATABASE_UNAVAILABLE), None], policy=policy, sleeps=sleeps
    )

    assert raised is None
    assert len(attempts) == 2
    assert len(sleeps) == 1


def test_the_attempt_budget_is_exhausted_by_attempt_count() -> None:
    policy = StartupRetryPolicy(
        max_attempts=3,
        initial_delay_seconds=1.0,
        max_delay_seconds=1.0,
        max_total_seconds=600.0,
    )
    sleeps = _Sleeps()
    unable = _refusal(DATABASE_UNAVAILABLE)

    attempts, raised = _run([unable], policy=policy, sleeps=sleeps)

    assert raised is unable  # the original refusal, never a new error
    assert len(attempts) == 3
    assert sleeps == [1.0, 1.0]


def test_the_time_budget_prevents_a_further_attempt() -> None:
    policy = StartupRetryPolicy(
        max_attempts=99,
        initial_delay_seconds=10.0,
        max_delay_seconds=10.0,
        max_total_seconds=5.0,
    )
    sleeps = _Sleeps()
    log = _Log()

    attempts, raised = _run(
        [_refusal(DATABASE_UNAVAILABLE)], policy=policy, sleeps=sleeps, log=log
    )

    assert raised is not None
    assert len(attempts) == 1
    assert sleeps == []  # no sleep would have fit the budget
    assert "budget" in log.lines[-1]


def test_backoff_is_exponential_and_capped() -> None:
    policy = StartupRetryPolicy(
        initial_delay_seconds=1.0, multiplier=2.0, max_delay_seconds=15.0
    )

    assert [policy.delay_after(n) for n in range(1, 7)] == [
        1.0,
        2.0,
        4.0,
        8.0,
        15.0,
        15.0,
    ]


def test_the_default_policy_is_bounded_and_paced() -> None:
    policy = STARTUP_RETRY_POLICY
    assert policy.max_attempts >= 2
    assert 0 < policy.max_total_seconds <= 600
    total_delay = sum(
        policy.delay_after(attempt)
        for attempt in range(1, policy.max_attempts)
    )
    # The whole schedule fits the time budget: a dead database fails promptly.
    assert total_delay <= policy.max_total_seconds


def test_no_retry_policy_makes_exactly_one_attempt() -> None:
    sleeps = _Sleeps()
    attempts, raised = _run(
        [_refusal(DATABASE_UNAVAILABLE)],
        policy=StartupRetryPolicy.no_retry(),
        sleeps=sleeps,
    )

    assert raised is not None
    assert len(attempts) == 1
    assert sleeps == []


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_attempts": 0},
        {"initial_delay_seconds": -1.0},
        {"max_delay_seconds": -1.0},
        {"multiplier": 0.5},
        {"max_total_seconds": -1.0},
    ],
)
def test_invalid_policies_are_rejected(kwargs) -> None:
    with pytest.raises(ValueError):
        StartupRetryPolicy(**kwargs)


def test_delay_after_rejects_a_non_positive_attempt() -> None:
    with pytest.raises(ValueError):
        StartupRetryPolicy().delay_after(0)


# ---------------------------------------------------------------------------
# Transient versus fatal classification
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        MIGRATIONS_PENDING,
        MIGRATION_LOCK_UNAVAILABLE,
        SCHEMA_INCOMPATIBLE,
        DATABASE_TARGET_INVALID,
    ],
)
def test_non_availability_refusals_are_never_retried(code: str) -> None:
    policy = StartupRetryPolicy(
        max_attempts=5, initial_delay_seconds=1.0, max_total_seconds=60.0
    )
    sleeps = _Sleeps()
    refusal = _refusal(code)

    attempts, raised = _run([refusal], policy=policy, sleeps=sleeps)

    assert raised is refusal
    assert len(attempts) == 1
    assert sleeps == []


@pytest.mark.parametrize("sqlstate", sorted(PERMANENT_SQLSTATES))
def test_permanent_sqlstates_are_not_retried(sqlstate: str) -> None:
    refusal = _refusal(DATABASE_UNAVAILABLE, sqlstate=sqlstate)
    assert is_transient_startup_failure(refusal) is False

    attempts, raised = _run(
        [refusal],
        policy=StartupRetryPolicy(
            max_attempts=5, initial_delay_seconds=1.0, max_total_seconds=60.0
        ),
        sleeps=_Sleeps(),
    )
    assert raised is refusal
    assert len(attempts) == 1


@pytest.mark.parametrize("sqlstate", ["57P03", "53300", "08006", None])
def test_transient_connection_failures_are_retried(sqlstate) -> None:
    assert (
        is_transient_startup_failure(
            _refusal(DATABASE_UNAVAILABLE, sqlstate=sqlstate)
        )
        is True
    )


def test_transientness_survives_a_nested_cause_chain() -> None:
    inner = _DriverError("08006")
    middle = RuntimeError("wrapped")
    middle.__cause__ = inner
    refusal = StartupSchemaError(DATABASE_UNAVAILABLE, "fixed sanitized message")
    refusal.__cause__ = middle

    assert is_transient_startup_failure(refusal) is True


@pytest.mark.parametrize(
    "exc",
    [
        RuntimeError("programming error"),
        ImportError("missing module"),
        DatabaseUnavailableError("connection could not be opened"),
    ],
)
def test_non_schema_exceptions_are_never_retried(exc: BaseException) -> None:
    attempts, raised = _run(
        [exc],
        policy=StartupRetryPolicy(
            max_attempts=5, initial_delay_seconds=1.0, max_total_seconds=60.0
        ),
        sleeps=_Sleeps(),
    )

    assert raised is exc
    assert len(attempts) == 1
    assert is_transient_startup_failure(exc) is False


# ---------------------------------------------------------------------------
# Sanitization
# ---------------------------------------------------------------------------


def test_retry_logging_contains_no_sensitive_detail() -> None:
    log = _Log()
    policy = StartupRetryPolicy(
        max_attempts=3,
        initial_delay_seconds=1.0,
        max_delay_seconds=1.0,
        max_total_seconds=60.0,
    )

    _run(
        [_refusal(DATABASE_UNAVAILABLE, sqlstate="57P03")],
        policy=policy,
        sleeps=_Sleeps(),
        log=log,
    )

    text = "\n".join(log.lines)
    assert "DATABASE_UNAVAILABLE" in text
    assert "retrying in 1.0s" in text
    for fragment in (
        "driver detail",
        "postgresql://",
        "app-secret",
        "test-secret",
        "app_user",
        "psycopg",
        "Traceback",
        "sqlstate",
        "57P03",
        "attendance_test",
    ):
        assert fragment not in text


# ---------------------------------------------------------------------------
# Wiring: src.api.run_server keeps guard -> gate -> uvicorn, with the retry
# ---------------------------------------------------------------------------


def _settings(tmp_path) -> AppSettings:
    return AppSettings(
        data_dir=tmp_path,
        log_dir=tmp_path / "logs",
        database_url=APP_DSN,
        test_database_url=TEST_DSN,
    )


class _RecordingGuard:
    def __init__(self, tmp_path, events: list[str]) -> None:
        self.lock_path = tmp_path / "api_guard.lock"
        self._events = events

    def __enter__(self):
        self._events.append("guard_enter")
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self._events.append("guard_exit")
        return False


def _install_server_fakes(monkeypatch, tmp_path) -> list[str]:
    events: list[str] = []
    monkeypatch.setattr(
        guard_module,
        "acquire_startup_guard",
        lambda settings: _RecordingGuard(tmp_path, events),
    )

    class RecordingServer:
        def __init__(self, config) -> None:
            events.append("uvicorn_init")

        def run(self) -> None:
            events.append("uvicorn_run")

    monkeypatch.setattr(uvicorn, "Server", RecordingServer)
    return events


_FAST_POLICY = StartupRetryPolicy(
    max_attempts=4,
    initial_delay_seconds=0.0,
    max_delay_seconds=0.0,
    max_total_seconds=10.0,
)


def test_run_server_retries_a_transient_gate_then_serves(
    tmp_path, monkeypatch
) -> None:
    events = _install_server_fakes(monkeypatch, tmp_path)
    attempts = {"count": 0}

    def verifier(settings: AppSettings) -> None:
        attempts["count"] += 1
        events.append(f"verify{attempts['count']}")
        if attempts["count"] < 3:
            raise _refusal(DATABASE_UNAVAILABLE, sqlstate="57P03")

    api_module.run_server(
        _settings(tmp_path),
        startup_verifier=verifier,
        startup_retry_policy=_FAST_POLICY,
    )

    assert events == [
        "guard_enter",
        "verify1",
        "verify2",
        "verify3",
        "uvicorn_init",
        "uvicorn_run",
        "guard_exit",
    ]


def test_run_server_does_not_retry_a_schema_refusal(tmp_path, monkeypatch) -> None:
    events = _install_server_fakes(monkeypatch, tmp_path)

    def verifier(settings: AppSettings) -> None:
        events.append("verify")
        raise _refusal(MIGRATIONS_PENDING)

    with pytest.raises(StartupSchemaError) as excinfo:
        api_module.run_server(
            _settings(tmp_path),
            startup_verifier=verifier,
            startup_retry_policy=_FAST_POLICY,
        )

    assert excinfo.value.code == MIGRATIONS_PENDING
    assert events == ["guard_enter", "verify", "guard_exit"]
    assert "uvicorn_init" not in events and "uvicorn_run" not in events


def test_run_server_bounded_exhaustion_never_starts_uvicorn(
    tmp_path, monkeypatch
) -> None:
    events = _install_server_fakes(monkeypatch, tmp_path)

    def verifier(settings: AppSettings) -> None:
        events.append("verify")
        raise _refusal(DATABASE_UNAVAILABLE, sqlstate="57P03")

    with pytest.raises(StartupSchemaError) as excinfo:
        api_module.run_server(
            _settings(tmp_path),
            startup_verifier=verifier,
            startup_retry_policy=StartupRetryPolicy(
                max_attempts=2,
                initial_delay_seconds=0.0,
                max_delay_seconds=0.0,
                max_total_seconds=10.0,
            ),
        )

    assert excinfo.value.code == DATABASE_UNAVAILABLE
    assert events == ["guard_enter", "verify", "verify", "guard_exit"]
    assert "uvicorn_init" not in events and "uvicorn_run" not in events
