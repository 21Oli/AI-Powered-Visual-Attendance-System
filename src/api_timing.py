"""Sanitized authentication timing — request completion and named stages (CP6a-H).

CP6a-IR2 could not attribute the ~22 s login stall to a stage because the backend
recorded no per-request or per-stage timings: the only evidence was the audit
record's arrival time. This module adds the smallest instrumentation that makes a
future single-login test answer "where did the time go?" without recording
anything sensitive.

Two surfaces
------------
* :class:`AuthRequestTimingMiddleware` — one line per HTTP request whose
  **matched route template** is an authentication route. Because it is ASGI-level
  it also covers requests that never reach the handler (an Origin refusal, a
  validation error, an unhandled fault), which is exactly where a stall could
  otherwise hide.
* :class:`StageTimings` — a monotonic stopwatch the login route passes into
  :meth:`src.api_login.LoginService.authenticate`, which records the durations of
  the fixed login stages (username lookup, password verification, rehash, session
  insertion) plus the route's audit append.

Sanitization contract
---------------------
Recorded fields are limited to values this codebase controls:

* HTTP method (uppercase),
* the matched **route template** (``/api/v1/auth/login``), never the raw path,
* the status code and a coarse outcome word derived from it,
* elapsed milliseconds, from a monotonic clock,
* fixed stage names (module constants — never a username, user ID, session ID,
  token, digest or table name).

Nothing here reads a request body, header, cookie, query string, DSN or SQL text,
so none of those can reach a log line. The middleware never modifies a request or
a response: it only observes the ``http.response.start`` status and re-sends every
message unchanged.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Callable, Iterable, Iterator

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.logging_setup import get_logger

__all__ = [
    "AuthRequestTimingMiddleware",
    "StageTimings",
    "log_login_stages",
]

_logger = get_logger(__name__)

#: The only clock used for elapsed time: monotonic, immune to wall-clock steps
#: (host suspend/resume moved the wall clock during the CP6a incident).
_monotonic: Callable[[], float] = time.perf_counter

#: Coarse outcome categories derived from the status code only.
_OUTCOME_SUCCESS: str = "success"
_OUTCOME_DENIED: str = "denied"
_OUTCOME_THROTTLED: str = "throttled"
_OUTCOME_ERROR: str = "error"


def _outcome_for_status(status: int) -> str:
    """Map an HTTP status to the coarse, sanitized outcome word."""
    if 200 <= status < 300:
        return _OUTCOME_SUCCESS
    if status in (401, 403):
        return _OUTCOME_DENIED
    if status == 429:
        return _OUTCOME_THROTTLED
    return _OUTCOME_ERROR


class StageTimings:
    """Named stage durations for one operation, measured with a monotonic clock.

    ``track`` is a context manager that adds the enclosed duration to the named
    stage (repeating a name accumulates). ``total_seconds`` is the elapsed time
    since construction. Stage names must be fixed constants chosen by the caller;
    the instance never stores a username, identifier or token, so it is safe to
    log and to keep in a request scope.
    """

    __slots__ = ("_clock", "_started", "_stages")

    def __init__(self, *, clock: Callable[[], float] | None = None) -> None:
        self._clock = _monotonic if clock is None else clock
        self._started = self._clock()
        self._stages: dict[str, float] = {}

    @contextmanager
    def track(self, stage: str) -> Iterator[None]:
        """Record the enclosed block's duration under ``stage``."""
        started = self._clock()
        try:
            yield
        finally:
            self._stages[stage] = self._stages.get(stage, 0.0) + (
                self._clock() - started
            )

    def total_seconds(self) -> float:
        """Elapsed seconds since this recorder was created."""
        return self._clock() - self._started

    def milliseconds(self) -> dict[str, float]:
        """The recorded stages in milliseconds, in first-recorded order."""
        return {name: seconds * 1000.0 for name, seconds in self._stages.items()}

    def formatted(self) -> str:
        """``name=1.2 name2=34.5`` for log output (fixed names only)."""
        return " ".join(
            f"{name}={value:.1f}" for name, value in self.milliseconds().items()
        )


def log_login_stages(
    timings: StageTimings, *, status: int, outcome: str
) -> None:
    """Write one sanitized login stage line (durations and fixed names only).

    ``outcome`` is the existing audit outcome word (``success`` / ``denied`` /
    ``error``). The line never carries a username, user ID, role, password,
    token, digest, cookie, request body, header or DSN — ``StageTimings`` holds
    durations under fixed stage names and nothing else, by construction.
    """
    _logger.info(
        "login stages outcome=%s status=%d total_ms=%.1f stages=%s",
        outcome,
        status,
        timings.total_seconds() * 1000.0,
        timings.formatted() or "none",
    )


class AuthRequestTimingMiddleware:
    """Pure-ASGI timing for the authentication routes only.

    ``route_templates`` is the exact set of matched route templates to report;
    any other request (business route, unmatched path, ``/health``) passes
    through with no log line. The template is read from Starlette's
    ``scope["route"]`` after the application has handled the request, so a
    request whose path was never routed is never reported and the raw path never
    appears in a log line.

    Ordering: register this *before* the request-ID middleware so the request-ID
    middleware stays outermost; the ID is then already assigned when this line is
    written. Non-HTTP scopes pass through untouched.
    """

    def __init__(self, app: ASGIApp, route_templates: Iterable[str]) -> None:
        self.app = app
        self._route_templates = frozenset(route_templates)

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = _monotonic()
        # 500 is the documented last-resort status: it is what the application's
        # outermost error handler renders when no response started at all.
        status = 500

        async def observe(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = int(message.get("status", 500))
            await send(message)

        try:
            await self.app(scope, receive, observe)
        finally:
            template = getattr(scope.get("route"), "path", None)
            if template in self._route_templates:
                duration_ms = (_monotonic() - started) * 1000.0
                _logger.info(
                    "auth request completed method=%s route=%s status=%d "
                    "outcome=%s duration_ms=%.1f",
                    str(scope.get("method", "")).upper(),
                    template,
                    status,
                    _outcome_for_status(status),
                    duration_ms,
                )
