"""Login API: password verification, session issuance and Origin enforcement (P5.4.5).

``POST /api/v1/auth/login`` is the first authenticated surface of the system.
It composes the existing primitives rather than restating them:

* :class:`src.password.PasswordService` — Argon2id verification, rehash
  detection and rehashing;
* :class:`src.user_repository.UserRepository` — ``find_by_username`` (lookup
  key derived by ``username_key_for``) and ``update_password_hash``;
* :class:`src.session_service.SessionService` — session issuance (only the
  token digest is persisted);
* :func:`src.api_cookies.set_session_cookie` — the approved cookie;
* :class:`src.api_auth.AuthenticatedPrincipal` — the credential-free identity.

Credential handling
-------------------

* Passwords are never trimmed, normalised, logged or echoed. They exist as the
  ``password`` argument and as input to Argon2id.
* The success response carries identity only. The raw session token leaves the
  process solely as the ``Set-Cookie`` value.
* Unknown usernames are verified against :data:`DUMMY_PASSWORD_HASH`, a
  precomputed Argon2id hash of a random value that was discarded at generation
  time. The dummy plaintext is not stored, logged or derivable, and the hash
  is a module constant — one verification per attempt, never regenerated.
* Unknown username, wrong password and an inactive account all raise the same
  :class:`src.api_auth.AuthenticationRequired`, so the public 401 is identical
  and says nothing about account existence or status.

Origin enforcement
------------------

Login is cookie-authenticated, so it must not be reachable cross-site. The
route requires exactly one ``Origin`` header that is an exact member of the
owner-approved allowlist (:data:`src.config.TRUSTED_ORIGINS`, injected through
``AppSettings.login_trusted_origins``, supplied in deployments through
``ATTENDANCE_TRUSTED_ORIGINS`` and injected in tests). Missing, empty, ``null``,
malformed, duplicated or untrusted origins raise :class:`OriginNotAllowed`,
rendered as a sanitized ``403 ORIGIN_NOT_ALLOWED``. An empty allowlist (the
staging/production default until exact URLs are supplied) rejects everything.

The back-end does **not** compare ``Origin`` to ``Host`` and never consults
``X-Forwarded-Host``/``X-Forwarded-Proto``: the browser's origin is the trusted
value, and the same-origin Next.js proxy forwards it unchanged for this route.

CP6b-R2 extends the same parser and the same allowlist to the business
mutations that carry the session cookie
(:func:`require_trusted_origin_for_mutations_dependency`): once CP6b-R made
those routes reachable through the BFF with cookie forwarding, ``SameSite=Lax``
was their only CSRF defence. The mutation guard requires exactly one trusted
``Origin`` whenever the session cookie is present, so a forged cross-site
mutation is refused with the identical sanitized ``403 ORIGIN_NOT_ALLOWED``.
It has no ``Referer`` fallback, no wildcard and no disable switch, and it is
applied only to ``POST``/``PATCH`` business routes — never to ``GET``.
"""

from __future__ import annotations

from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from typing import Callable, Iterator

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.responses import Response

from src.api_audit import AuditSubsystem
from src.api_auth import AuthenticatedPrincipal, AuthenticationRequired
from src.api_cookies import set_session_cookie
from src.api_request_context import request_id_for
from src.api_timing import StageTimings, log_login_stages
from src.audit_schema import AuditAction, AuditOutcome, AuditReasonCode
from src.audit_service import AuditService
from src.config import PASSWORD_HASHING, SESSION_COOKIE, AppSettings
from src.db import DatabaseUnavailableError
from src.login_throttle import LoginRateLimited, LoginThrottle
from src.origin import OriginSyntaxError, normalize_origin, origin_is_allowed
from src.password import PasswordService
from src.session_service import AuthenticatedSession, SessionService
from src.user import MAX_USERNAME_LENGTH, Role, UserValidationError
from src.user_repository import UserRepository

__all__ = [
    "DUMMY_PASSWORD_HASH",
    "LOGIN_PATH",
    "LoginRequest",
    "LoginResponse",
    "LoginResult",
    "LoginService",
    "LoginUser",
    "ORIGIN_NOT_ALLOWED_CODE",
    "ORIGIN_NOT_ALLOWED_MESSAGE",
    "OriginNotAllowed",
    "build_login_service",
    "register_login_route",
    "require_trusted_origin_dependency",
    "require_trusted_origin_for_mutations_dependency",
]

#: Exact route this milestone adds (the only login surface).
LOGIN_PATH: str = "/api/v1/auth/login"

#: Stable machine code for the sanitized Origin refusal.
ORIGIN_NOT_ALLOWED_CODE: str = "ORIGIN_NOT_ALLOWED"
#: Fixed human message; never names the offending value.
ORIGIN_NOT_ALLOWED_MESSAGE: str = "The request origin is not allowed."

#: Non-secret Argon2id hash used to equalise the unknown-account path.
#:
#: Generated **once** with the approved parameters (m=19456, t=2, p=1, 16-byte
#: salt, 32-byte hash) from a random value that was discarded immediately. No
#: password matches it, the plaintext is not recorded anywhere, and it is
#: never returned by an endpoint or written to a log. It is a constant so the
#: unknown-user path performs one real verification without hashing per
#: request, and so its parameters can be pinned by a test.
DUMMY_PASSWORD_HASH: str = (
    "$argon2id$v=19$m=19456,t=2,p=1$zvGe7uE2bqnKNGhNakd7bw"
    "$3Xhkhp9j3YLf58DZBtZcbb7BjTLuEm9AJrgGWnFySJY"
)


class OriginNotAllowed(Exception):
    """The request did not carry exactly one trusted ``Origin``.

    Carries no detail: the client learns that the origin is unacceptable, not
    which header was sent, whether the allowlist is empty, or which entry
    would have matched.
    """


class LoginRequest(BaseModel):
    """The only accepted login input: a username and a password.

    ``extra="forbid"`` rejects client-supplied ``user_id``/``role``/
    ``is_active`` or any other field, so identity can only come from the
    database row. Length bounds mirror the existing user/password
    configuration limits; the password is passed through untouched.
    """

    username: str = Field(min_length=1, max_length=MAX_USERNAME_LENGTH)
    password: str = Field(min_length=1, max_length=PASSWORD_HASHING.max_password_length)

    model_config = {"extra": "forbid"}


class LoginUser(BaseModel):
    """The public identity returned by a successful login."""

    user_id: str
    username: str
    role: Role
    is_active: bool


class LoginResponse(BaseModel):
    """Envelope for the success body: identity only, never a credential."""

    user: LoginUser


@dataclass(frozen=True, slots=True)
class LoginResult:
    """A successful authentication: public identity plus the one-time token.

    ``token`` is excluded from ``repr`` so an accidental log of this object
    cannot leak the credential; only ``set_session_cookie`` consumes it.
    """

    principal: AuthenticatedPrincipal
    token: str = field(repr=False)


#: Fixed stage names recorded by :class:`StageTimings` (CP6a-H). These are
#: module constants: a stage name never contains a username, identifier or any
#: other request value.
STAGE_USERNAME_LOOKUP: str = "username_lookup"
STAGE_PASSWORD_VERIFY: str = "password_verify"
STAGE_PASSWORD_REHASH: str = "password_rehash"
STAGE_SESSION_ISSUE: str = "session_issue"
STAGE_AUDIT_APPEND: str = "audit_append"


@contextmanager
def _untimed(stage: str) -> Iterator[None]:
    """No-op stage recorder used when the caller requested no timing."""
    yield


def _stage_recorder(
    timings: StageTimings | None,
) -> Callable[[str], AbstractContextManager[None]]:
    """Return the stage context manager for ``timings`` (or a no-op)."""
    return _untimed if timings is None else timings.track


class LoginService:
    """Authenticate a username/password pair and issue a server-side session.

    Parameters
    ----------
    users, passwords, sessions:
        Existing P5.2/P5.3/P5.3 implementations. Nothing here re-implements
        verification, hashing or session storage.
    throttle:
        The application's shared :class:`src.login_throttle.LoginThrottle`
        (P5.4.9). The application injects one instance; when omitted a private
        instance with the approved policy is used, so a directly constructed
        service (tests, tooling) is never unlimited.
    """

    def __init__(
        self,
        *,
        users: UserRepository,
        passwords: PasswordService,
        sessions: SessionService,
        throttle: LoginThrottle | None = None,
    ) -> None:
        self._users = users
        self._passwords = passwords
        self._sessions = sessions
        self._throttle = LoginThrottle() if throttle is None else throttle

    def authenticate(
        self,
        username: str,
        password: str,
        *,
        timings: StageTimings | None = None,
    ) -> LoginResult:
        """Return the identity and token, or raise the generic refusal.

        The failed-attempt limiter is consulted **before** any lookup or
        password verification, so a blocked key costs no Argon2id work and can
        never create a session. Only a genuine credential failure is counted;
        a database or internal failure aborts the reservation instead, so an
        outage neither consumes attempts nor becomes a 429.

        Inside that guard the order is unchanged and still guarantees an
        identical public response for every failure:

        1. ``find_by_username`` (normalization is the repository's contract),
           falling back to :data:`DUMMY_PASSWORD_HASH` for an unknown account;
        2. one real Argon2id verification in every case — including inactive
           accounts, whose stored hash is verified before the refusal;
        3. ``needs_rehash`` and persistence *before* issuance, so a failed
           rehash cannot produce a session;
        4. ``issue_session`` — the only place a token exists;
        5. the credential-free principal projection.

        ``timings`` (CP6a-H) is an optional sanitized stopwatch sink. When
        supplied, the fixed stage names above are recorded into it as durations
        only — never the username, user ID, digest or token — so a future login
        test can attribute latency without logging credential material.
        """
        reservation = self._throttle.begin_attempt(username)
        try:
            result = self._authenticate(username, password, timings)
        except AuthenticationRequired:
            self._throttle.record_failure(reservation)
            raise
        except BaseException:
            # Infrastructure/clock/programming failure: not a guessed password,
            # so the reservation is released rather than counted.
            self._throttle.abort_attempt(reservation)
            raise
        self._throttle.record_success(reservation)
        return result

    def _authenticate(
        self,
        username: str,
        password: str,
        timings: StageTimings | None = None,
    ) -> LoginResult:
        """Verify one credential pair and issue a session (see authenticate)."""
        stage = _stage_recorder(timings)
        try:
            with stage(STAGE_USERNAME_LOOKUP):
                user = self._users.find_by_username(username)
        except UserValidationError:
            # A username that cannot even form a lookup key (too short, control
            # characters) is just another failed credential. The dummy
            # verification still runs so the response is indistinguishable from
            # an unknown account.
            with stage(STAGE_PASSWORD_VERIFY):
                self._passwords.verify_password(password, DUMMY_PASSWORD_HASH)
            raise AuthenticationRequired() from None
        stored_hash = DUMMY_PASSWORD_HASH if user is None else user.password_hash
        with stage(STAGE_PASSWORD_VERIFY):
            verified = self._passwords.verify_password(password, stored_hash)

        if user is None or not verified:
            raise AuthenticationRequired()
        if not user.is_active:
            # Verified above (real hash) so timing does not distinguish an
            # inactive account; no rehash and no session for an account that
            # cannot authenticate.
            raise AuthenticationRequired()

        if self._passwords.needs_rehash(user.password_hash):
            with stage(STAGE_PASSWORD_REHASH):
                replacement = self._passwords.hash_password(password)
                self._users.update_password_hash(user.user_id, replacement)

        with stage(STAGE_SESSION_ISSUE):
            issued = self._sessions.issue_session(user.user_id)
        principal = AuthenticatedPrincipal.from_session(
            AuthenticatedSession(user=user, session=issued.session)
        )
        return LoginResult(principal=principal, token=issued.token)


def _canonical_trusted_origins(settings: AppSettings) -> tuple[str, ...]:
    """The canonical allowlist, or a hard failure for unvalidated settings.

    Settings validate every entry at construction, so an invalid value here
    means the settings object never came from validated configuration: raise
    rather than silently dropping the entry (fail closed, loudly).
    """
    return tuple(
        normalize_origin(entry) for entry in settings.login_trusted_origins or ()
    )


def _require_one_trusted_origin(
    request: Request, trusted: tuple[str, ...]
) -> None:
    """Require exactly one ``Origin`` header that is an allowlist member.

    Duplicate headers are rejected because Starlette keeps them separately — a
    proxy that appends rather than replaces must not turn into "first one
    wins".
    """
    values = request.headers.getlist("origin")
    if len(values) != 1:
        raise OriginNotAllowed()
    try:
        origin = normalize_origin(values[0])
    except OriginSyntaxError:
        raise OriginNotAllowed() from None
    if not origin_is_allowed(origin, trusted):
        raise OriginNotAllowed()


def require_trusted_origin_dependency(
    settings: AppSettings,
) -> Callable[[Request], None]:
    """Build the Origin guard for the login (and logout) route.

    Exactly one ``Origin`` header is required and must equal (after
    canonicalisation) an allowlist entry — unconditionally, because login
    *establishes* the credential and can therefore be targeted without one.
    """
    trusted = _canonical_trusted_origins(settings)

    def require_trusted_origin(request: Request) -> None:
        _require_one_trusted_origin(request, trusted)

    return require_trusted_origin


def require_trusted_origin_for_mutations_dependency(
    settings: AppSettings,
) -> Callable[[Request], None]:
    """Origin guard for cookie-authenticated business mutations (CP6b-R2).

    CSRF is only possible against an *ambient* credential, so the guard is
    scoped to requests that actually present the session cookie:

    * **No session cookie** — nothing ambient can be forged. The route's own
      authentication dependency rejects the request with the usual ``401``.
      This keeps non-browser callers that authenticate without a browser
      cookie (operator tooling, offline test seams) working, and it is
      deliberately **not** a CSRF bypass: a forged cross-site request is
      dangerous precisely because the browser attaches a cookie it owns.
    * **Session cookie present** — the request is CSRF-capable, so exactly one
      ``Origin`` header must canonicalise to an allowlist member. Missing,
      duplicated, ``null``, malformed and untrusted origins all raise
      :class:`OriginNotAllowed` → sanitized ``403 ORIGIN_NOT_ALLOWED``. No
      ``Referer`` fallback and no ``Host``/``X-Forwarded-*`` inference: the
      browser-supplied ``Origin`` (forwarded unchanged by the same-origin BFF)
      is the only accepted evidence.

    The dependency must run **after** the authentication/RBAC dependency so an
    expired or revoked session still answers ``401`` rather than a misleading
    origin refusal; that ordering is fixed by parameter position at each route.
    """
    trusted = _canonical_trusted_origins(settings)

    def require_trusted_origin_for_mutation(request: Request) -> None:
        if not request.cookies.get(SESSION_COOKIE.name):
            return
        _require_one_trusted_origin(request, trusted)

    return require_trusted_origin_for_mutation


#: Failure class → the approved login audit outcome/reason. Unknown account,
#: wrong password and inactive account are deliberately indistinguishable in
#: the existing API, so all three map to INVALID_CREDENTIALS and no username is
#: ever recorded. Anything else is an internal error.
_LOGIN_FAILURE_EVENTS: dict[
    type[BaseException], tuple[AuditOutcome, AuditReasonCode]
] = {
    LoginRateLimited: (AuditOutcome.DENIED, AuditReasonCode.RATE_LIMITED),
    AuthenticationRequired: (
        AuditOutcome.DENIED,
        AuditReasonCode.INVALID_CREDENTIALS,
    ),
    DatabaseUnavailableError: (
        AuditOutcome.ERROR,
        AuditReasonCode.DATABASE_UNAVAILABLE,
    ),
}


def _login_failure_event(
    exc: BaseException,
) -> tuple[AuditOutcome, AuditReasonCode]:
    """The best-effort audit outcome for a failed login attempt."""
    for failure, event in _LOGIN_FAILURE_EVENTS.items():
        if isinstance(exc, failure):
            return event
    return AuditOutcome.ERROR, AuditReasonCode.INTERNAL_ERROR


def _record_login_best_effort(
    audit: AuditSubsystem | None,
    request: Request,
    *,
    outcome: AuditOutcome,
    reason_code: AuditReasonCode,
    principal: AuthenticatedPrincipal | None = None,
) -> None:
    """Emit one ``auth.login`` event without ever changing the response.

    A missing/restricted subsystem skips the event (one sanitized warning in
    the subsystem); the caller's status, headers and body are untouched.
    """
    if audit is None:
        return
    request_id = request_id_for(request)
    try:
        context = AuditService.context(principal, request_id=request_id)
    except Exception:  # pragma: no cover - defensive; fixed constants only
        return

    audit.best_effort(
        lambda service: service.record_login(
            outcome=outcome,
            reason_code=reason_code,
            context=context,
        ),
        action=AuditAction.AUTH_LOGIN,
        request_id=request_id,
    )


#: Failure class → the HTTP status the existing sanitized handlers render.
_LOGIN_FAILURE_STATUS: dict[type[BaseException], int] = {
    LoginRateLimited: 429,
    AuthenticationRequired: 401,
    DatabaseUnavailableError: 503,
}

_LOGIN_SUCCESS_STATUS: int = 200


def _login_failure_status(exc: BaseException) -> int:
    """The status the existing exception handlers will render for ``exc``."""
    for failure, status in _LOGIN_FAILURE_STATUS.items():
        if isinstance(exc, failure):
            return status
    return 500


def register_login_route(
    app: FastAPI,
    *,
    path: str,
    get_login_service: Callable[[], LoginService],
    settings: AppSettings,
    audit: AuditSubsystem | None = None,
) -> None:
    """Register ``POST {path}`` on ``app`` (the only login surface)."""
    origin_guard = Depends(require_trusted_origin_dependency(settings))

    @app.post(path, dependencies=[origin_guard])
    def login(payload: LoginRequest, request: Request) -> Response:
        """Authenticate, issue a session, and set the approved cookie.

        The success body contains identity only. The raw token is written to
        ``Set-Cookie`` and nowhere else; failures propagate as the existing
        sanitized 401/503/500 responses. Every outcome is audited best-effort:
        a failed audit write never changes this response.
        """
        # CP6a-H: one sanitized stage line per attempt (durations only).
        timings = StageTimings()
        try:
            result = get_login_service().authenticate(
                payload.username, payload.password, timings=timings
            )
        except Exception as exc:
            outcome, reason_code = _login_failure_event(exc)
            with timings.track(STAGE_AUDIT_APPEND):
                _record_login_best_effort(
                    audit,
                    request,
                    outcome=outcome,
                    reason_code=reason_code,
                )
            log_login_stages(
                timings,
                status=_login_failure_status(exc),
                outcome=outcome.value,
            )
            raise

        with timings.track(STAGE_AUDIT_APPEND):
            _record_login_best_effort(
                audit,
                request,
                outcome=AuditOutcome.SUCCESS,
                reason_code=AuditReasonCode.OK,
                principal=result.principal,
            )
        body = LoginResponse(
            user=LoginUser(
                user_id=result.principal.user_id,
                username=result.principal.username,
                role=result.principal.role,
                is_active=result.principal.is_active,
            )
        ).model_dump(mode="json")
        response = JSONResponse(content=body)
        set_session_cookie(response, token=result.token, settings=settings)
        log_login_stages(
            timings,
            status=_LOGIN_SUCCESS_STATUS,
            outcome=AuditOutcome.SUCCESS.value,
        )
        return response


def build_login_service(
    settings: AppSettings,
    *,
    throttle: LoginThrottle | None = None,
) -> LoginService:
    """Build the production login service lazily (no connection, no hashing).

    Mirrors ``build_session_service``: the DSN availability check happens
    before the repository modules (and psycopg) are imported, and constructing
    the service opens nothing and hashes nothing. ``throttle`` is the
    application's shared limiter; when omitted a private one is created, which
    is correct for a one-off service but not for the API (which injects).
    """
    from src.db import DatabaseUnavailableError

    # Validate the configured DSN *before* importing the repository layer, so a
    # missing/blank database fails closed (sanitized 503) instead of reaching
    # psycopg's implicit "local default target" behaviour. The message carries
    # no DSN, host, user or password.
    if not isinstance(settings.database_url, str) or not settings.database_url.strip():
        raise DatabaseUnavailableError(
            "No application database is configured for the API."
        )

    from src.db_security_repository import (
        open_session_repository,
        open_user_repository,
    )

    # One user repository serves both the credential lookup and the session
    # service's revocation lookups; nothing connects or hashes here.
    users = open_user_repository()
    return LoginService(
        users=users,
        passwords=PasswordService(),
        sessions=SessionService(users=users, sessions=open_session_repository()),
        throttle=throttle,
    )
