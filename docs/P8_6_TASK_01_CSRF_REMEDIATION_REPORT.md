# P8.6 Task 01 — CSRF Remediation: Trusted-Origin Guard on User Administration

**Status:** IMPLEMENTATION COMPLETE — PENDING OWNER REVIEW
**Date:** 2026-12-08
**Baseline:** `main` @ `b3dd2cb7d33de61b2631a33f1c80a0d947a58d97`
**Scope:** the three cookie-authenticated user-administration mutations and their tests

This is implementation work. It changes application code, tests and the documentation that
describes them. It does **not** accept P8.5, does not modify the owner acceptance ledger, and
makes **no** production-readiness or deployment-clearance claim.

## Addendum — security verification (2026-12-08)

One sentence in the original version of this report was imprecise. §10 said that "a request
that presents no `Origin` at all is decided by authentication alone". That is true **only**
for a request that also presents **no session cookie**. The guard is cookie-conditional: a
cookie-authenticated request with no `Origin` is refused `403 ORIGIN_NOT_ALLOWED`, which is
what §7's table and the original tests asserted all along. The limitation and the behaviour
statement were therefore about two different request shapes, not in conflict about the same
one.

What the addendum did:

- re-read `src/api_user.py`, `src/origin.py` and
  `require_trusted_origin_for_mutations_dependency`, and re-confirmed that nothing in the
  three routes runs before the guard when a session cookie is present;
- added three regression tests (composition wiring through the real `create_app`, an empty
  `va_session=` value, and a live cookie among other cookie pairs);
- added §7.1, which states the exact behaviour for all six request shapes and records the
  conclusion: **there is no Origin-omission bypass** for a cookie-authenticated
  state-changing request.

No application-code change was made in this pass — inspection and tests found no bypass to
fix. R-01 remains **open** in the acceptance record and is not closed by this report.

---

## 1. Preflight (verified before any change)

| Check | Result |
|---|---|
| Branch | `main` |
| HEAD | `b3dd2cb7d33de61b2631a33f1c80a0d947a58d97` (matches the expected baseline) |
| Working tree | clean except `?? docs/P8_5_FINAL_PROJECT_ACCEPTANCE_REPORT.md` (preserved, untouched) |
| Ledger | `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` — 711 lines / 45,386 bytes, SHA-256 `2777502bf68d357a3010c08f1c2b96fd6f94433da7d179445dd2122b6529f1d2` (unchanged) |
| P8.5 report | present, SHA-256 `dbc8951581eed85c1301446a9cc4a0dba3b54da18621266a6a38d9dc23f812d1` (untouched) |

No reset, checkout, stash, clean or overwrite was performed.

---

## 2. Files inspected

Application:

- `src/api.py` — application factory, route registration, exception handlers, the existing
  `mutation_origin_guard` used by the employee/attendance mutations.
- `src/api_user.py` — the four user-administration routes (the defect).
- `src/api_login.py` — `require_trusted_origin_dependency` (login/logout, unconditional) and
  `require_trusted_origin_for_mutations_dependency` (business mutations, cookie-conditional).
- `src/origin.py` — strict RFC 6454 parsing, canonicalisation, exact allowlist matching.
- `src/config.py` — `ATTENDANCE_TRUSTED_ORIGINS` validation, `SESSION_COOKIE`, `AppSettings`.
- `src/api_auth.py`, `src/authz.py` — session authentication, `users:manage` RBAC.
- `src/api_cookies.py`, `src/session_service.py` — cookie issuance and session lifetime.
- `frontend/src/lib/server/proxy.ts` — the BFF allowlist (whether the dashboard proxies
  these routes at all).

Tests:

- `tests/test_api_user.py`, `tests/test_user_audit_request_id.py`,
  `tests/test_api_mutation_origin.py`, `tests/test_api_rbac.py`, `tests/test_api_login.py`,
  `tests/test_api_logout.py`, `tests/test_api_me.py`, `tests/test_api.py`,
  `tests/test_api_cookies.py`.

Documentation:

- `README.md`, `docs/API_REFERENCE.md` (§5.5, §8.2, §8.3, error table),
  `docs/CONFIGURATION_AND_LIMITATIONS.md` (§6.1, §6.2), `CHANGELOG.md`,
  `docs/P8_5_FINAL_PROJECT_ACCEPTANCE_REPORT.md` (read only).

---

## 3. Root cause

`POST /api/v1/users`, `PATCH /api/v1/users/{user_id}/role` and
`POST /api/v1/users/{user_id}/deactivate` authenticate with the ambient `va_session`
cookie and are registered by `register_user_routes` (`src/api_user.py`), which had no
Origin dependency at all. `register_user_routes` was called from `create_app` without the
settings object, so there was no allowlist available to it even in principle.

The employee and attendance mutations had already been given
`require_trusted_origin_for_mutations_dependency` in CP6b-R2, and login/logout had
`require_trusted_origin_dependency`. The user-administration routes were the one
cookie-authenticated mutation family left out, so `SameSite=Lax` was their only CSRF
defence — and `SameSite` is evaluated per site (scheme + registrable domain), not per
origin or port, so it is not comprehensive CSRF protection. This is P8.5 risk **R-01
(High)**.

Why it mattered even though the dashboard never called these routes: the BFF allowlist
constrains the dashboard, not the backend. Anything that can send a request to the API
origin (a browser, a script, another origin on the same site) could reach them with a live
administrator cookie.

---

## 4. Security design selected

**Reuse the existing, already-reviewed mutation guard — no new mechanism.**

Each of the three mutations now declares the same dependency the employee/attendance
mutations use, taken from the injected, validated settings:

```python
mutation_origin_guard = Depends(
    require_trusted_origin_for_mutations_dependency(settings)
)
```

and lists it **after** the RBAC dependency in the handler signature:

```python
def create_user(payload, request, principal=Depends(users_guard),
                _origin: None = mutation_origin_guard): ...
```

Properties, each of which is asserted by a test:

- **Fail closed.** With the session cookie present, exactly one `Origin` header is
  required and it must canonicalise to an exact member of
  `ATTENDANCE_TRUSTED_ORIGINS`. Missing, empty, `null`, malformed, duplicated, lookalike
  and untrusted origins all raise `OriginNotAllowed` → the existing sanitized
  `403 ORIGIN_NOT_ALLOWED` (`handle_origin_not_allowed`). No wildcard; an empty allowlist
  rejects everything.
- **No header inference.** `Host`, `X-Forwarded-Host`, `X-Forwarded-Proto`,
  `X-Forwarded-For` and `Referer` are never consulted — only the browser-supplied
  `Origin`, parsed by `src/origin.py` (scheme/host/port exact match after
  canonicalisation, no paths, no userinfo, no `null`, no suffix matching).
- **Authentication and RBAC keep precedence.** Because the guard is resolved after
  `principal`, an absent/expired/revoked session still answers `401
  AUTHENTICATION_REQUIRED` and an authenticated non-Admin still answers `403
  PERMISSION_DENIED`; a forged cross-site request from an Admin gets `403
  ORIGIN_NOT_ALLOWED`. This ordering is what the existing guard's docstring requires, and
  it is preserved.
- **Non-browser clients are not broken.** The guard is cookie-conditional: a caller that
  presents no session cookie is decided by authentication alone, exactly as before. That is
  not a CSRF bypass — CSRF exists only where a browser attaches a credential the caller
  does not know it has. (There is no separate non-cookie authentication mechanism in this
  API today, so nothing extra needed accommodating.)
- **Scope is the state-changing routes only.** Read-only `GET /users` carries no guard.
- **No CORS added.** No `Access-Control-Allow-Origin` header exists on any response,
  including the refusal (asserted).
- **Sanitized errors.** The refusal body is the fixed `ORIGIN_NOT_ALLOWED` envelope; it
  never names the offending origin, the allowlist, the session token or any internal
  detail, and the server log records only a request ID.
- **Session cookie untouched.** No change to `src/api_cookies.py`, cookie attributes,
  lifetimes or revocation.

`register_user_routes` now takes a required keyword `settings`, so a future composition
cannot silently register these routes without an allowlist. `create_app` passes its
already-resolved settings — **no new environment variable and no configuration change**.

---

## 5. Files modified

| File | Change |
|---|---|
| `src/api_user.py` | Module docstring documents the CSRF guard; imports `require_trusted_origin_for_mutations_dependency`; `register_user_routes` takes `settings: AppSettings`; builds `mutation_origin_guard`; adds `_origin: None = mutation_origin_guard` to the three mutation handlers (not the GET). |
| `src/api.py` | Passes `settings=resolved_settings` to `register_user_routes`. 3 lines, no behaviour change elsewhere. |
| `tests/test_api_user.py` | Harness now supplies the trusted-origin setting and a BFF-shaped `Origin` header (`origin=` parameter, `extra_headers=` for duplicates/forgeries); `OriginNotAllowed` handler mirrors the shipped one; new CSRF section (15 test functions, 36 collected cases, including the composition-wiring and cookie-shape regressions added by the verification addendum in §7.1). |
| `tests/test_user_audit_request_id.py` | Harness supplies the trusted-origin setting; the two route-level calls send `Origin`. |
| `README.md` | Route table marks `Origin required` on the three mutations; the CSRF bullet now describes the guard and the limitations that remain. |
| `docs/API_REFERENCE.md` | §5.5 intro, the three route entries, §8.2 (six → seven guarded mutations), §8.3 rewritten as the implemented guard plus retained limitations, error table row. |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` | §6.1 list of guarded mutations; §6.2 rewritten from "not established" to the implemented guard plus limitations. |
| `CHANGELOG.md` | New `Unreleased` section for P8.6 Task 01 (Fixed / Changed / Notes). |

Not modified: `src/origin.py`, `src/api_login.py`, `src/config.py`, `src/api_cookies.py`,
any migration, any frontend file, the owner acceptance ledger, and the P8.5 report.

---

## 6. Tests executed and results

Environment: project virtual environment (`.venv/Scripts/python.exe`), offline — in-memory
repositories and ASGI clients only. No database, container, camera, biometric data or
network use.

**Focused run**

```
.venv/Scripts/python.exe -m pytest tests/test_api_user.py \
    tests/test_user_audit_request_id.py tests/test_api_mutation_origin.py -q
→ 111 passed   (exit 0)   [Task 01: 108; the addendum added 3]
```

**Complete backend suite**

```
.venv/Scripts/python.exe -m pytest -q
→ 4449 passed, 43 skipped in 280.66s (0:04:40)   (exit 0)
```

(The first attempt was interrupted by a tool timeout at ~96% with no failure output; it was
re-run to completion as a background job. The 43 skips are the platform/tier-2 guards that
already skip in an offline Windows run, including the POSIX-permission and symlink cases
noted in the accepted P8.2/Phase 8 evidence.)

**What the new tests assert** (`tests/test_api_user.py`, CSRF section):

| Requirement | Test |
|---|---|
| Trusted origin accepted on all three routes | `test_user_mutations_accept_a_trusted_origin` (+ the pre-existing admin tests, which now pass a trusted Origin by default) |
| Untrusted origin rejected, no state change | `test_untrusted_origin_is_refused_without_a_state_change` (3 cases) |
| Missing origin rejected for cookie-authenticated mutations | `test_missing_origin_is_refused_for_a_cookie_authenticated_mutation` (3) |
| Malformed / lookalike rejected | `test_malformed_or_lookalike_origin_is_refused` (12: `null`, empty, whitespace, path, query, `ftp:`, userinfo, suffix-lookalike, wrong port, subdomain, junk, comma-list) |
| Origin duplication and spoofing | `test_duplicate_origin_headers_are_refused` (3) |
| Forwarded-header / `Referer` manipulation | `test_forwarded_headers_cannot_substitute_for_a_trusted_origin` (3 × {absent, untrusted}, with `Host`, `X-Forwarded-Host`, `X-Forwarded-Proto`, `X-Forwarded-For`, `Referer`) |
| Unauthenticated request rejected (401, not 403) | `test_no_cookie_answers_401_not_an_origin_refusal` (3), `test_invalid_session_with_untrusted_origin_answers_401` |
| Authenticated but unauthorized rejected | `test_non_admin_is_denied_before_the_origin_check` (RBAC 403 for trusted, untrusted and absent origin) |
| Authorized administrator succeeds | `test_user_mutations_accept_a_trusted_origin`; existing `test_production_app_admin_can_*` tests |
| Safe read unaffected | `test_user_listing_reads_ignore_origin` |
| Empty allowlist fails closed | `test_empty_allowlist_fails_closed` |
| Refusal is sanitized | `test_refusal_leaks_no_origin_token_or_cookie` |
| Guard is wired by `create_app`, not just the test harness | `test_production_composition_enforces_the_guard_on_user_mutations` (addendum) |
| Empty `va_session=` cannot skip the guard | `test_empty_session_cookie_value_cannot_skip_the_origin_guard` (addendum) |
| Extra cookie pairs cannot hide the session cookie | `test_a_live_cookie_among_other_pairs_still_requires_a_trusted_origin` (addendum) |

"**No state change**" is checked against the repository contents after the refusal: for
`POST /users` the new user must not exist, for `PATCH …/role` the target's role must be
unchanged, for `POST …/deactivate` the target must still be active — asserted for every
refusal path above.

Existing behaviour preserved (all still passing): authentication and RBAC suites
(`tests/test_api_user.py`, `tests/test_api_rbac.py`, `tests/test_api_auth.py`), the
CP6b-R2 mutation-origin suite, login/logout/me suites, and the audit request-ID
correlation tests.

---

## 7. Before / after behaviour

| Request | Before | After |
|---|---|---|
| Admin cookie + trusted `Origin` + `POST /users` | `201` | `201` (unchanged) |
| Admin cookie + no `Origin` + `POST /users` | `201` — **state changed** | `403 ORIGIN_NOT_ALLOWED`, **no user created** |
| Admin cookie + `Origin: https://evil.test` + `PATCH …/role` | `200` — **role changed** | `403 ORIGIN_NOT_ALLOWED`, **role unchanged** |
| Admin cookie + `Origin: null` + `POST …/deactivate` | `200` — **account deactivated** | `403 ORIGIN_NOT_ALLOWED`, **account still active** |
| Admin cookie + duplicated `Origin` (trusted + hostile) | `200` — **state changed** | `403 ORIGIN_NOT_ALLOWED`, no change |
| Admin cookie + `X-Forwarded-Host`/`Referer` claiming the dashboard | `200` — **state changed** | `403 ORIGIN_NOT_ALLOWED`, no change |
| No cookie + any `Origin` | `401` | `401` (unchanged) |
| Non-Admin cookie + any `Origin` | `403 PERMISSION_DENIED` | `403 PERMISSION_DENIED` (unchanged) |
| Admin cookie + untrusted `Origin` + `GET /users` | `200` | `200` (unchanged — safe read) |

Route inventory is unchanged: 15 routes, none added or removed; 9 now carry an Origin guard
(login, logout, seven cookie-authenticated mutations) and 6 are safe reads.

### 7.1 Exact behaviour by request shape (verification addendum)

The guard is **cookie-conditional**, which is why "no `Origin`" and "no guard" are not the
same statement. Read literally, the dependency is
(`src/api_login.py:392–397`):

```python
def require_trusted_origin_for_mutation(request: Request) -> None:
    if not request.cookies.get(SESSION_COOKIE.name):
        return                      # no ambient credential -> authentication decides
    _require_one_trusted_origin(request, trusted)   # else: fail closed on Origin
```

Verified behaviour for the three user-administration mutations (each row is exercised by
the named test in `tests/test_api_user.py`):

| # | Request shape | Result | Meaning |
|---|---|---|---|
| 1 | Session cookie + trusted `Origin` | handled (`200`/`201`) | normal same-origin BFF call |
| 2 | Session cookie + untrusted `Origin` | `403 ORIGIN_NOT_ALLOWED`, no state change | guard refuses |
| 3 | Session cookie + **missing** `Origin` | `403 ORIGIN_NOT_ALLOWED`, no state change | **no bypass**: the cookie alone triggers the guard |
| 4 | **No session cookie** + missing (or any) `Origin` | `401 AUTHENTICATION_REQUIRED`, no state change | authentication decides; nothing ambient to forge |
| 5 | Cookie-less, separately authenticated client | not supported today — the API has no non-cookie credential, so this case is unreachable; a caller that sends no cookie cannot authenticate at all | see §10 |
| 6 | Malformed / `null` / duplicated / spoofed `Origin` (with cookie) | `403 ORIGIN_NOT_ALLOWED`, no state change | strict parser + exactly-one-header rule; `Host`, `X-Forwarded-*` and `Referer` are never consulted |

Two boundary shapes were additionally pinned because they could have sidestepped the
cookie lookup:

- **`va_session=` with an empty value** — `request.cookies.get(...)` is falsy, so the guard
  returns early, but the session dependency then refuses the request with `401` and no
  handler runs (test `test_empty_session_cookie_value_cannot_skip_the_origin_guard`).
- **A cookie header carrying extra pairs around the live session cookie** — the guard still
  sees the session cookie and refuses an untrusted `Origin` (test
  `test_a_live_cookie_among_other_pairs_still_requires_a_trusted_origin`).

A third regression pins the wiring rather than the policy: the whole matrix above is also
exercised through the real `create_app` factory
(`test_production_composition_enforces_the_guard_on_user_mutations`), so a future change
that forgot to pass the settings object into `register_user_routes` would fail rather than
silently produce an empty allowlist in tests only.

**Conclusion: there is no Origin-omission bypass for a cookie-authenticated state-changing
request.** The only request that skips the guard is one that presents no session cookie at
all, and that request cannot reach a handler — it is refused by authentication.

---

## 8. Security review of the change

- **Authentication bypass** — none. The guard never authenticates; the existing session
  dependency is still first and is unchanged. A cookie-less request cannot reach a handler
  without passing `users:manage`.
- **Authorization bypass** — none. `permission_dependency(USERS_MANAGE, …)` is untouched and
  still resolved before the guard; no service call happens for a denied caller
  (asserted).
- **CSRF bypass** — the guard is fail-closed for the cookie-bearing case (including a
  missing `Origin`: see §7.1), rejects duplicates (no "first wins"), rejects `null`, paths,
  userinfo, lookalike suffixes and wrong ports, and consults no other header. An empty
  allowlist rejects everything. The one early-return path (`va_session` absent or empty) is
  covered by authentication and pinned by a test for the empty-value shape.
- **Session fixation / cookie behaviour** — no cookie code changed; `HttpOnly`,
  `SameSite=Lax`, host-only domain and lifetimes are as accepted. The refusal sets no
  cookie.
- **Sensitive information in errors or logs** — the refusal is the fixed envelope; the log
  line carries only a request ID. No origin value, token or allowlist entry appears in the
  body, headers or log line (asserted for body and headers).
- **Configuration / secret exposure** — no new variable, no default allowlist, no secret in
  code or tests (the test origins are `.invalid` hostnames; hashes are non-functional
  placeholders).

Additional vulnerabilities found during this task: **none new.** Two observations, neither a
defect and neither acted on:

1. The P8.5 risk register suggested `require_trusted_origin_dependency` (the unconditional
   login guard) for these routes. The cookie-conditional mutation guard is the correct
   equivalent, because it matches the authentication model (session cookie) and keeps
   documented non-browser callers working. Recorded here so the difference is deliberate,
   not an oversight.
2. The dashboard BFF still does not proxy user administration at all
   (`frontend/src/lib/server/proxy.ts` has no `/users` rule). That is pre-existing and
   out of scope; it also means no browser flow depends on the new guard today.

---

## 9. Findings: closed, retained, new

| Finding | State after this task |
|---|---|
| **P8.5 R-01 (High)** — three user-administration mutations lack a trusted-Origin guard | **REMEDIATED IN CODE AND TESTS.** Guard applied to all three; 36 new cases plus the pre-existing suites pass; the addendum confirmed no Origin-omission bypass; full backend suite green. Recorded here as *recommended for closure* — the owner records the closure, and this report does not modify the ledger or the P8.5 report. |
| P8.5 R-02 (High) — audit rotation cannot seal a fresh installation until `archive/` exists | **RETAINED**, untouched. Out of scope for Task 01. |
| Phase 6 F7 — authenticated forged-`Origin` case not re-tested end to end | **RETAINED, narrowed.** It is now covered by offline ASGI tests for these three routes; still not exercised against a running server. |
| Phase 6 F1/F2, F6, F-P83-01/02, F-P82-02/03, F-P848-01…08, DOC-* | **RETAINED**, untouched. |
| New findings | **None.** |

---

## 10. Remaining limitations (stated, not repaired)

1. **No CSRF token.** The defence is Origin-based, and there is no double-submit token or
   equivalent anywhere in the API. The precise statement of what that costs: **when a
   session cookie is present, a missing `Origin` is refused** (row 3 of §7.1); the only
   request that is decided by authentication alone is one that carries **no session cookie**
   (row 4). That is not a CSRF path, because CSRF requires an ambient credential the browser
   attaches for the attacker; a caller with no cookie has no session to abuse and is refused
   `401`. The residual gap a token would close is the one Origin cannot see: a same-site,
   cross-origin request is covered by the allowlist, but a request that reaches the server
   *without* an `Origin` header while carrying a valid session cookie is refused rather than
   distinguished from an intentional non-browser client — the guard fails closed and there is
   no opt-out for such a client today.
2. **`SameSite=Lax` is per site, not per origin.** It does not separate two origins of the
   same registrable domain; only the Origin allowlist does.
3. **The allowlist is operator-supplied and exact.** Staging/production default to an empty
   list, which fails closed and makes the routes unusable until
   `ATTENDANCE_TRUSTED_ORIGINS` is set correctly. A wrong value is a self-inflicted outage,
   not a bypass.
4. **Not validated against a running server or a real browser.** All evidence is offline
   ASGI with in-memory seams; no service was started, no deployment exists, and the
   authenticated forged-Origin flow has still not been reproduced end to end (Phase 6 F7).
5. **The guard checks `Origin` only**, by design. It does not inspect `Sec-Fetch-Site` and
   does not implement per-request tokens.
6. **No per-process coordination or rate limiting on refusals** beyond the existing
   request-ID logging.

None of this is a production-readiness claim: production readiness remains **NOT VERIFIED**
and release packaging remains **FAIL** as recorded in P8.5.

---

## 11. Git status and final HEAD

```
branch: main
HEAD:   b3dd2cb7d33de61b2631a33f1c80a0d947a58d97   (unchanged)

 M CHANGELOG.md
 M README.md
 M docs/API_REFERENCE.md
 M docs/CONFIGURATION_AND_LIMITATIONS.md
 M src/api.py
 M src/api_user.py
 M tests/test_api_user.py
 M tests/test_user_audit_request_id.py
?? docs/P8_5_FINAL_PROJECT_ACCEPTANCE_REPORT.md   (pre-existing, preserved)
?? docs/P8_6_TASK_01_CSRF_REMEDIATION_REPORT.md   (this report)
```

Nothing was staged, committed, amended, rebased or pushed. The ledger hash is unchanged at
`2777502bf68d357a3010c08f1c2b96fd6f94433da7d179445dd2122b6529f1d2`. P8.5 remains
**EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE**.

---

## 12. Stop line

**P8.6 TASK 01 — IMPLEMENTATION COMPLETE — PENDING OWNER REVIEW.**

Task 02 (audit `archive/` creation, R-02) has **not** been started. No further remediation,
acceptance entry, commit or deployment was performed.
