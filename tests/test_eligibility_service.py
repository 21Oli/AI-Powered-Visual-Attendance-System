"""Phase 7 P7.4.11 — batch eligibility service, timeouts, and the
repository's single-statement active-status read.

Everything here is **deterministic**: the repository tests inject a
scripted connection factory (no server is contacted) and the service tests
inject a scripted reader. No PostgreSQL server, camera, or biometric data
is involved, and nothing is measured against real latency.
"""

from __future__ import annotations

import re
import time

import pytest

from src import db as db_module
from src.eligibility import (
    DEFAULT_CONNECT_TIMEOUT_SECONDS,
    DEFAULT_STATEMENT_TIMEOUT_MS,
    DEFAULT_TOTAL_BUDGET_SECONDS,
    EligibilityInputError,
    EligibilityService,
    EligibilityTimeouts,
    EligibilityUnavailable,
)
from src.employee import EmployeeValidationError
from src.employee_repository import EmployeeRepository

# ---------------------------------------------------------------------------
# Scripted connection doubles (psycopg-shaped; no network)
# ---------------------------------------------------------------------------


class _Result:
    def __init__(self, rows: list[tuple[object, ...]]) -> None:
        self._rows = list(rows)

    def fetchall(self) -> list[tuple[object, ...]]:
        return list(self._rows)

    def fetchone(self) -> tuple[object, ...] | None:
        return self._rows[0] if self._rows else None


class _Connection:
    def __init__(self, rows: list[tuple[object, ...]], log: list) -> None:
        self._rows = rows
        self._log = log

    def execute(self, sql: str, params: object = None) -> _Result:
        self._log.append((sql, params))
        return _Result(self._rows)


class _Factory:
    """Connection factory recording one acquisition per call."""

    def __init__(
        self,
        rows: list[tuple[object, ...]] | None = None,
        error: BaseException | None = None,
    ) -> None:
        self.rows = list(rows or [])
        self.error = error
        self.opened = 0
        self.executed: list[tuple[str, object]] = []

    def __call__(self):
        self.opened += 1
        factory = self

        class _Scope:
            def __enter__(self) -> _Connection:
                if factory.error is not None:
                    raise factory.error
                return _Connection(factory.rows, factory.executed)

            def __exit__(self, *_exc: object) -> bool:
                return False

        return _Scope()


# ---------------------------------------------------------------------------
# A. Repository batch read — one statement for the whole candidate set
# ---------------------------------------------------------------------------


class TestBatchRead:
    def test_one_connection_and_one_statement_for_many_ids(self) -> None:
        factory = _Factory([("A", True), ("B", False)])
        repository = EmployeeRepository(factory)

        statuses = repository.active_status(["A", "B", "C"])

        assert statuses == {"A": True, "B": False}
        assert factory.opened == 1, "one batch must open one connection"
        assert len(factory.executed) == 1, "one batch must issue one statement"
        sql, params = factory.executed[0]
        assert "ANY(%s)" in sql
        assert params == (["A", "B", "C"],)

    def test_query_is_parameterized_never_interpolated(self) -> None:
        factory = _Factory([])
        EmployeeRepository(factory).active_status(["O'BRIEN; DROP TABLE employee"])
        sql, params = factory.executed[0]
        assert "DROP TABLE" not in sql
        assert params == (["O'BRIEN; DROP TABLE employee"],)

    def test_nonexistent_ids_are_absent_not_false(self) -> None:
        factory = _Factory([("A", True)])
        statuses = EmployeeRepository(factory).active_status(["A", "GHOST"])
        assert statuses == {"A": True}
        assert "GHOST" not in statuses

    def test_duplicate_ids_collapse(self) -> None:
        factory = _Factory([("A", True)])
        EmployeeRepository(factory).active_status(["A", "A", "A"])
        assert factory.executed[0][1] == (["A"],)

    def test_empty_input_never_opens_a_connection(self) -> None:
        factory = _Factory([])
        assert EmployeeRepository(factory).active_status([]) == {}
        assert factory.opened == 0

    def test_non_boolean_status_is_refused(self) -> None:
        factory = _Factory([("A", "yes")])
        with pytest.raises(RuntimeError, match="non-boolean"):
            EmployeeRepository(factory).active_status(["A"])

    def test_row_shape_mismatch_is_refused(self) -> None:
        factory = _Factory([("A", True, "extra")])
        with pytest.raises(RuntimeError, match="shape"):
            EmployeeRepository(factory).active_status(["A"])

    @pytest.mark.parametrize("bad", [None, 7, "", "   "])
    def test_invalid_ids_are_rejected_before_any_db_call(self, bad: object) -> None:
        factory = _Factory([])
        with pytest.raises(EmployeeValidationError):
            EmployeeRepository(factory).active_status([bad])  # type: ignore[list-item]
        assert factory.opened == 0

    def test_a_bare_string_is_not_accepted_as_a_batch(self) -> None:
        with pytest.raises(EmployeeValidationError):
            EmployeeRepository(_Factory([])).active_status("ABC")  # type: ignore[arg-type]

    def test_batch_failure_is_atomic(self) -> None:
        factory = _Factory(error=RuntimeError("driver exploded"))
        with pytest.raises(RuntimeError):
            EmployeeRepository(factory).active_status(["A", "B"])


# ---------------------------------------------------------------------------
# B. Timeout configuration (owner-approved defaults, structural validation)
# ---------------------------------------------------------------------------


class TestTimeoutPolicy:
    def test_defaults_are_the_approved_values(self) -> None:
        timeouts = EligibilityTimeouts()
        assert timeouts.connect_seconds == 2.0
        assert timeouts.statement_timeout_ms == 250.0
        assert timeouts.total_seconds == 3.0
        assert DEFAULT_CONNECT_TIMEOUT_SECONDS == 2.0
        assert DEFAULT_STATEMENT_TIMEOUT_MS == 250.0
        assert DEFAULT_TOTAL_BUDGET_SECONDS == 3.0

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"connect_seconds": 0},
            {"statement_timeout_ms": -1},
            {"total_seconds": 0},
            {"connect_seconds": float("nan")},
            {"statement_timeout_ms": float("inf")},
            {"connect_seconds": True},
        ],
    )
    def test_invalid_values_are_rejected(self, kwargs: dict) -> None:
        with pytest.raises(EligibilityInputError):
            EligibilityTimeouts(**kwargs)

    def test_statement_bound_must_fit_inside_the_total_budget(self) -> None:
        with pytest.raises(EligibilityInputError, match="statement_timeout_ms"):
            EligibilityTimeouts(statement_timeout_ms=4000.0, total_seconds=3.0)

    def test_connect_bound_must_fit_inside_the_total_budget(self) -> None:
        with pytest.raises(EligibilityInputError, match="connect_seconds"):
            EligibilityTimeouts(connect_seconds=5.0, total_seconds=3.0)

    def test_configurable_within_the_structural_invariants(self) -> None:
        timeouts = EligibilityTimeouts(
            connect_seconds=1.0,
            statement_timeout_ms=100.0,
            total_seconds=2.0,
        )
        assert timeouts.total_seconds == 2.0


# ---------------------------------------------------------------------------
# C. Connection/statement bounds reach the driver
# ---------------------------------------------------------------------------


class TestConnectionBounds:
    def test_bounds_travel_with_the_connection_conninfo(self, monkeypatch) -> None:
        captured: dict[str, str] = {}

        def fake_connect(conninfo: str) -> object:
            captured["conninfo"] = conninfo
            return object()

        monkeypatch.setattr(db_module, "_connect", fake_connect)
        db_module.open_connection(
            "postgresql://user@127.0.0.1:5432/attendance",
            connect_timeout=2,
            statement_timeout_ms=250,
        )
        conninfo = captured["conninfo"]
        assert "connect_timeout=2" in conninfo
        assert "statement_timeout=250" in conninfo

    def test_no_bounds_by_default(self, monkeypatch) -> None:
        captured: dict[str, str] = {}
        monkeypatch.setattr(
            db_module, "_connect", lambda conninfo: captured.setdefault(
                "conninfo", conninfo
            )
        )
        db_module.open_connection("postgresql://user@127.0.0.1:5432/attendance")
        assert "connect_timeout" not in captured["conninfo"]
        assert "statement_timeout" not in captured["conninfo"]

    @pytest.mark.parametrize(
        "kwargs", [{"connect_timeout": 0}, {"statement_timeout_ms": -5}]
    )
    def test_invalid_bounds_are_caller_errors(self, kwargs: dict) -> None:
        with pytest.raises(ValueError):
            db_module.open_connection(
                "postgresql://user@127.0.0.1:5432/attendance", **kwargs
            )


# ---------------------------------------------------------------------------
# D. DSN resolution (the F-P7410-01 decision point)
# ---------------------------------------------------------------------------


class TestDsnResolution:
    def test_explicit_dsn_wins(self) -> None:
        assert (
            db_module.resolve_dsn("postgresql://x@127.0.0.1/db")
            == "postgresql://x@127.0.0.1/db"
        )

    def test_environment_dsn_is_resolved_when_settings_field_is_none(
        self, monkeypatch
    ) -> None:
        monkeypatch.setenv(
            "ATTENDANCE_DATABASE_URL", "postgresql://env@127.0.0.1:5432/db"
        )
        # This is exactly the value a default-constructed AppSettings carries.
        from src.config import AppSettings

        assert AppSettings().database_url is None
        assert (
            db_module.resolve_dsn(AppSettings().database_url)
            == "postgresql://env@127.0.0.1:5432/db"
        )

    def test_blank_explicit_value_is_absent_not_a_fallback(self, monkeypatch) -> None:
        monkeypatch.setenv(
            "ATTENDANCE_DATABASE_URL", "postgresql://env@127.0.0.1:5432/db"
        )
        assert db_module.resolve_dsn("   ") is None


# ---------------------------------------------------------------------------
# E. EligibilityService behaviour
# ---------------------------------------------------------------------------


class TestService:
    def test_one_reader_call_per_batch(self) -> None:
        calls: list[tuple[str, ...]] = []

        def reader(ids):
            calls.append(tuple(ids))
            return {i: True for i in ids}

        statuses = EligibilityService(batch_reader=reader).active_status(
            ["A", "B", "C"]
        )
        assert statuses == {"A": True, "B": True, "C": True}
        assert calls == [("A", "B", "C")]

    def test_empty_input_never_calls_the_reader(self) -> None:
        calls: list[tuple[str, ...]] = []

        def reader(ids):
            calls.append(tuple(ids))
            return {}

        assert EligibilityService(batch_reader=reader).active_status([]) == {}
        assert calls == []

    def test_reader_failure_is_typed_and_sanitized(self) -> None:
        def reader(_ids):
            raise RuntimeError(
                "could not connect postgresql://admin:sup3rs3cret@10.0.0.5/db"
            )

        service = EligibilityService(batch_reader=reader)
        with pytest.raises(EligibilityUnavailable) as excinfo:
            service.active_status(["A"])
        message = str(excinfo.value)
        assert "sup3rs3cret" not in message
        assert "postgresql://" not in message
        assert "RuntimeError" in message  # type name only

    def test_typed_failure_passes_through_unchanged(self) -> None:
        def reader(_ids):
            raise EligibilityUnavailable("no authority configured (test)")

        with pytest.raises(EligibilityUnavailable, match="no authority"):
            EligibilityService(batch_reader=reader).active_status(["A"])

    def test_total_budget_is_enforced_while_the_lookup_runs(self) -> None:
        def slow_reader(ids):
            time.sleep(0.20)
            return {i: True for i in ids}

        service = EligibilityService(
            batch_reader=slow_reader,
            timeouts=EligibilityTimeouts(
                connect_seconds=0.02,
                statement_timeout_ms=10.0,
                total_seconds=0.05,
            ),
        )
        started = time.monotonic()
        with pytest.raises(EligibilityUnavailable, match="budget"):
            service.active_status(["A"])
        assert time.monotonic() - started < 0.19, "the budget, not the reader, ends the wait"

    def test_a_late_result_is_discarded(self) -> None:
        def slow_reader(ids):
            time.sleep(0.15)
            return {i: True for i in ids}

        service = EligibilityService(
            batch_reader=slow_reader,
            timeouts=EligibilityTimeouts(
                connect_seconds=0.01,
                statement_timeout_ms=5.0,
                total_seconds=0.02,
            ),
        )
        with pytest.raises(EligibilityUnavailable):
            service.active_status(["A"])
        time.sleep(0.2)  # let the abandoned lookup finish
        assert service.last_lookup_seconds is None

    @pytest.mark.parametrize(
        "answer", [["A"], "A", 7, None], ids=["list", "str", "int", "none"]
    )
    def test_non_mapping_answer_is_refused(self, answer: object) -> None:
        with pytest.raises(EligibilityUnavailable, match="mapping"):
            EligibilityService(batch_reader=lambda _ids: answer).active_status(["A"])

    def test_non_boolean_value_is_refused(self) -> None:
        with pytest.raises(EligibilityInputError, match="booleans"):
            EligibilityService(
                batch_reader=lambda ids: {i: "yes" for i in ids}
            ).active_status(["A"])

    def test_non_string_key_is_refused(self) -> None:
        with pytest.raises(EligibilityInputError, match="keys"):
            EligibilityService(
                batch_reader=lambda _ids: {7: True}
            ).active_status(["A"])

    @pytest.mark.parametrize("bad", [None, 3, "", "  "])
    def test_invalid_ids_are_rejected(self, bad: object) -> None:
        service = EligibilityService(batch_reader=lambda ids: {i: True for i in ids})
        with pytest.raises(EligibilityInputError):
            service.active_status([bad])  # type: ignore[list-item]

    def test_bare_string_is_not_a_batch(self) -> None:
        service = EligibilityService(batch_reader=lambda ids: {i: True for i in ids})
        with pytest.raises(EligibilityInputError):
            service.active_status("ABC")  # type: ignore[arg-type]

    def test_no_state_is_retained_between_calls(self) -> None:
        answers = [[("A", True)], []]

        def reader(ids):
            rows = answers.pop(0)
            return {i: status for i, status in rows if i in ids}

        service = EligibilityService(batch_reader=reader)
        assert service.active_status(["A"]) == {"A": True}
        # Second call must ask again (no cache) and reflects the new answer.
        assert service.active_status(["A"]) == {}

    def test_successful_lookup_records_only_a_duration(self) -> None:
        service = EligibilityService(
            batch_reader=lambda ids: {i: True for i in ids}
        )
        assert service.last_lookup_seconds is None
        service.active_status(["A"])
        assert service.last_lookup_seconds is not None
        assert service.last_lookup_seconds >= 0.0

    def test_sanitized_message_has_no_identifier_or_sql(self) -> None:
        def reader(_ids):
            raise RuntimeError("SELECT employee_id FROM employee WHERE ... EMP-0042")

        with pytest.raises(EligibilityUnavailable) as excinfo:
            EligibilityService(batch_reader=reader).active_status(["EMP-0042"])
        message = str(excinfo.value)
        assert not re.search(r"EMP-\d+", message)
        assert "SELECT" not in message


# ---------------------------------------------------------------------------
# F. Composition
# ---------------------------------------------------------------------------


class TestComposition:
    def test_postgres_composition_uses_one_read_only_repository(self) -> None:
        from src.eligibility import open_postgres_eligibility

        opened: list[object] = []

        class _Bounded:
            # psycopg-shaped connection as the wiring requires it: the
            # repository scope enforces read-only and commits the read.
            def __init__(self) -> None:
                self.read_only = False

            def __enter__(self):
                return self

            def execute(self, _sql: str, _params: object = None) -> _Result:
                return _Result([("A", True)])

            def commit(self) -> None:
                pass

            def rollback(self) -> None:
                pass

            def close(self) -> None:
                pass

            def __exit__(self, *_exc):
                return False

        def opener(dsn):
            opened.append(dsn)
            return _Bounded()

        service = open_postgres_eligibility(connection_opener=opener)
        assert service.active_status(["A"]) == {"A": True}
        assert opened == [None], "dsn=None must leave resolution to the layer"
