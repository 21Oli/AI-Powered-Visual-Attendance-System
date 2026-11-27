# CP6b-B2-Diagnostic Report

Read-only diagnostic of the B2 employee-collection verification failure.
Date: 2026-11-27. No mutation, no login, no journal or source change was performed.

## 1. Executive summary

The B2 individual read passed; the collection assertion failed on parse, not on status.
The probe received `HTTP 200` in 203.5 ms and then printed `list_count=None ids=[]`.

Everything that can still be inspected satisfies the documented contract:

* the running backend registers exactly one `GET /api/v1/employees` (`list_employees`);
* that route builds `{"employees": [...], "count": N, "limit": N, "next_after": ...}`
  (`src/api.py:1121-1124`) and, executed in-process against the live database, it yields
  `count = 1` with the synthetic employee and a 202-byte body;
* the BFF re-serves the upstream body verbatim (verified against a real endpoint:
  `/api/v1/backend/api/v1/health` returned exactly the backend's 15-byte `{"status":"ok"}`);
* the probe's own parser, fed the endpoint's real payload bytes, produces
  `count = 1`, `ids = ['CP6B-SYN-20261127-01']`, and the assertion passes;
* PostgreSQL holds exactly one employee row — the synthetic one — with no duplicates.

So the failure is **not** in the stored data, the route implementation, the response
contract, the pagination parameters or the BFF. It is at the observation layer: the body
the probe parsed was structurally not the documented page object, and the probe discarded
every artifact (content type, length, byte count, top-level keys) that could attribute it.
The raw bytes are no longer observable, because re-observing them requires a new login,
which this checkpoint forbids.

**Classification: F — Other** (observation-layer discrepancy, not reproducible in state),
with an adjacent **probe-observability defect** described in §3 and §10.

## 2. Failure reproduction evidence

Probe transcript (`tmp/cp6b-activation/lifecycle_verify.py`, single pass, `retries=0`):

```
PASS login: status=200 ... cookie_present=True
PASS B1 create: status=201 ... ms=484.1
    ok: body has exactly the four approved fields ['created_at','employee_id','full_name','is_active']
PASS B2 read one: status=200 ... ms=276.8
PASS B2 list page: status=200 expected=200 code=<no-error-envelope> ms=203.5
    list_count=None ids=[]
    MISMATCH: collection holds exactly one employee
STOP: collection holds exactly one employee -- no further requests were sent
```

Backend access log for the same window (all three requests from the frontend container):

```
POST /api/v1/auth/login                      200 OK
POST /api/v1/employees                       201 Created
GET  /api/v1/employees/CP6B-SYN-20261127-01  200 OK
GET  /api/v1/employees?limit=100             200 OK
```

No `unhandled error`, no 5xx, no second attempt: the abort-on-mismatch logic worked as
designed and nothing was retried.

## 3. Probe code analysis

Exact request:

| item | value |
|---|---|
| method | `GET` |
| client URL | `/api/v1/backend/api/v1/employees?limit=100` |
| upstream URL (per log) | `/api/v1/employees?limit=100` |
| query parameters | `limit=100` (BFF allowlist: only `after` and `limit`, `^[1-9][0-9]{0,3}$`) |
| headers sent | `accept`, `origin: http://localhost:3000` (not forwarded on reads), `cookie: va_session=…` (value never printed) |
| expected status | 200 |

Parsing:

```python
page = body_of(step("B2 list page", s, ms, raw, 200))
ids = [row.get("employee_id") for row in page.get("employees", [])]
require(page.get("count") == 1, "collection holds exactly one employee")

def body_of(raw):                      # silent coercion
    payload = json.loads(raw.decode("utf-8"))
    return payload if isinstance(payload, dict) else {}

def code_of(raw):                      # error envelope or "<no-error-envelope>"
    ...
```

The assertion itself is **correct for the documented schema**. `count=None` and `ids=[]`
together can only be produced by one of:

1. valid JSON that is not an object (e.g. an array) → `body_of` returns `{}`;
2. a JSON object whose keys are not `employees`/`count`;
3. `employees: []` with `count` absent or `null`.

`code=<no-error-envelope>` proves the body *was* valid JSON and was not an error
envelope, so cases 1 and 2 are both live; the probe cannot distinguish them because it
never recorded the body's top-level keys, content type, length or a size.

**Probe defects found (independent of this event):**

* **P-1 (diagnostic blindness):** `body_of` silently converts any non-object JSON into
  `{}`, and the failure message prints only `None/[]`. No content type, content length,
  byte count or key list is captured, so a mismatch is unattributable after the fact.
* **P-2 (confirmed, earlier):** the Activation-E probe parsed the same endpoint with the
  wrong key (`payload.get("items", [])`) and therefore always reported
  `employees_returned=0`; the list body was never actually asserted in that checkpoint.
* **P-3 (no structural assertion):** `limit` and `next_after` are never checked, so the
  pagination half of the contract is untested even on success.

None of these can *by themselves* turn a correct page body into `count=None`; P-1 is what
made the event unattributable, and P-2/P-3 mean the collection contract has never really
been verified.

## 4. Actual collection response structure (what could and could not be observed)

Could not be observed: the authenticated 200 body from 14:44:55. The probe's session token
was never printed or stored, so the session cannot be reused; obtaining a new one requires
a login (and a new session), which this checkpoint prohibits. The raw bytes are gone.

Observed instead, all read-only and unauthenticated:

| observation | result |
|---|---|
| BFF transparency, real endpoint: `GET /api/v1/backend/api/v1/health` | `200`, `application/json; charset=utf-8`, **15 bytes**, body `{"status":"ok"}` |
| same endpoint direct in the backend container | `{"status":"ok"}` — byte-identical, so the BFF neither wraps nor reshapes |
| BFF unauthenticated list `GET /api/v1/backend/api/v1/employees` | `401`, `application/json`, error envelope only |
| running frontend build | current: compiled server chunk contains `PROXY_ROUTE_NOT_ALLOWED`; no compiled code in `.next/server/app/api` references `employees`/`next_after`, i.e. no reshaping |
| Next response cache | `.next/cache` holds only `.previewinfo`/`.rscinfo` from 2026-11-26; nothing written during the checkpoint, so no cached list body |
| backend access log | exactly one `GET /api/v1/employees?limit=100` → `200`, no retry, no other 2xx/5xx |

Sanitized structural summary of the response the endpoint *does* produce (see §5): object
with exactly four keys `count`, `employees`, `limit`, `next_after`; `count = 1`;
`employees[0].employee_id = CP6B-SYN-20261127-01`; 202 bytes compact / 217 bytes as
`json.dumps` defaults.

## 5. API / source contract

`src/api.py` (deployed `sha256 daa3964d…` = worktree at HEAD):

```python
@app.get(f"{API_PREFIX}/employees", dependencies=[guard(Permission.EMPLOYEES_READ)])
def list_employees(after: str | None = None, limit: int | None = None) -> JSONResponse:
    if limit is not None and limit < 1:  -> 422 EMPLOYEE_INVALID
    page = get_employee().list(after=after, limit=limit)
    return JSONResponse(status_code=200, content={
        "employees": [employee_payload(row) for row in page.employees],
        "count": len(page.employees),
        "limit": page.limit,
        "next_after": page.next_after,
    })
```

* `employee_payload` (`src/api_service.py:530`) emits exactly four fields:
  `employee_id`, `full_name`, `is_active`, `created_at`.
* `EmployeePage` (`src/api_service.py:210`) carries `employees`, `limit`, `next_after`;
  `next_after` is the last id only when the page is full, else `None`.
* Pagination: keyset on `employee_id` ascending, default page 20, clamped at 100; `limit`
  non-positive → 422, `after` non-string/blank → 422.
* The frontend's own parser (`frontend/src/lib/api/types.ts:144`) destructures exactly
  `{ employees, count, limit, next_after }` and rejects anything else — the probe and the
  product agree on the schema.

Runtime checks (read-only, in the container):

```
registered routes  -> ['GET'] /api/v1/employees list_employees   (single registration)
service + route    -> keys ['count','employees','limit','next_after']
                      ids ['CP6B-SYN-20261127-01'], page_limit 100, next_after None,
                      count 1, body 202 bytes
probe parser on those real bytes -> parser_count 1, parser_ids ['CP6B-SYN-20261127-01'],
                      code <no-error-envelope>, assert_would_pass True
```

## 6. Database verification (SELECT only)

```
database attendance | role attendance_admin | PostgreSQL 16.16
employee            -> 1 row
  CP6B-SYN-20261127-01 | CP6b Synthetic Test Employee | is_active = true
  created_at = 2026-11-27 14:44:55.019914+00
duplicates for that id -> 0    other employees -> none
app_user -> 1 (1 active, role Admin)      schema_version -> 1, 2
user_session -> 6 total, 4 revoked, 1 live, 1 expired-unrevoked
  live: issued 2026-11-27 14:44:54.566956+00, expires 22:44:55Z, absolute 2026-11-28 02:44:54Z
  expired-unrevoked: issued 2026-11-26 15:59:02Z (pre-existing, not this checkpoint)
```

The row is exactly what B1 created: correct id, correct normalised name, active, and the
`created_at` the API echoed (`…14:44:55.019914+00`). No update or deactivation was applied
(the probe stopped before B3), so B3/B4 remain untested.

**Session finding (F-S1):** the checkpoint's login session is still **live** because the
probe aborted before logout. It cannot be revoked from here without a logout call (a
mutation) or another login, so it was left untouched. It naturally expires at
2026-11-27T22:44:55Z (hard cap 2026-11-28T02:44:54Z).

## 7. Audit verification

```
python -m tools.audit_verify   -> PASS (exit 0)
Records verified   18          (baseline after Activation-E: 15)
Global sequence    1..18
Journal size       11526 bytes (was 9530)
Segments           1 (2026-11-001), no manifest, no archives
Coverage           full-record-chain
Final record hash  04de992aa4b5be7aee35d8bbdf6d07656df240720fd7de09002467f234b3dd1d
Read-only: no journal, manifest or archive was modified or repaired.
```

New records since the accepted baseline, all attributable:

| seq | timestamp (Z) | action | outcome | target |
|---|---|---|---|---|
| 16 | 14:44:54.656480 | auth.login | success | admin-001 |
| 17 | 14:44:54.899789 | employee.create | uncertain (intent) | CP6B-SYN-20261127-01 |
| 18 | 14:44:55.117315 | employee.create | success | CP6B-SYN-20261127-01 |

Exactly the checkpoint's login and its single create (intent + result). **No**
`employee.update`, `employee.deactivate`, `attendance.*`, `user.*` or `authz.denied`
records exist; the probe's forged-Origin probes would have written nothing and were never
sent. No unrelated event changed.

## 8. Attendance and biometric integrity

```
/app/data/attendance  -> 0 entries (only . and ..)
/app/data/embeddings  -> 0 entries
/app/models           -> 0 entries
/app/data/audit       -> audit.jsonl 11526 bytes (18 records)
```

The attendance journal contains no record at all — no check-in was fabricated, no
check-out was attempted, and the collection failure cannot have written attendance data
(the route is read-only and calls no attendance service). No embedding, model file, image
or camera capture exists; no biometric enrollment occurred.

## 9. Git and container compliance

```
git branch main ; HEAD 387daf18fc126c90f10815323ef40918382a1beb   (unchanged)
git status --porcelain=v1 ->  M backend/Dockerfile
                             ?? tmp/cp6b-activation/
git diff --stat           -> backend/Dockerfile | 23 +  (previously authorized only)
git diff --cached         -> empty ; no commit, stash, checkout or fetch performed
```

| container | id (unchanged) | image (unchanged) | restarts | health |
|---|---|---|---|---|
| attendance-backend | 5e1cd0c7c954 | a1f12b8b370d | 0 | healthy |
| attendance-frontend | 3373b039a865 | e7404eaaaf43 | 0 | healthy |
| attendance-db | 9e538e13d202 | cd0e9518bda5 | 0 | healthy |

No container was created, removed, restarted, rebuilt or reconfigured; no compose action
ran; no volume was touched. Files created by this diagnostic are read-only evidence only:
`tmp/cp6b-activation/list-body-runtime.txt` (synthetic payload of the collection endpoint),
plus this report.

## 10. Root cause classification

**F — Other (observation-layer discrepancy).** Evidence for and against each candidate:

| class | verdict | evidence |
|---|---|---|
| A probe/parser defect | **partially implicated** | the assertion matches the contract, and the probe parser fed the endpoint's real bytes yields `count=1` and passes; but the probe's silent coercion + zero structural capture (P-1) is what made the event unattributable, and P-2/P-3 show the collection contract was never truly asserted |
| B pagination/query mismatch | **refuted** | `limit=100` is allowed by `LIMIT_PATTERN`, normalized by `validateQuery`, and appears verbatim in the upstream access log; the page object itself carries `limit`/`next_after` |
| C contract misunderstanding | **refuted** | backend route (`api.py:1121`), payload builder (`api_service.py:530`) and the product's own parser (`types.ts:144`) all use `employees/count/limit/next_after` |
| D backend endpoint defect | **refuted at runtime** | route introspection shows one `list_employees`; executing the same service + payload path against the live DB returns `count=1` with the synthetic row; the request logged `200` with no error line |
| E data inconsistency | **refuted** | exactly one employee row, correct fields, no duplicates, no unexpected rows |

What remains is that the body the probe parsed at 14:44:55 was structurally not that page
object (either a non-object JSON document or an object without `employees`/`count`), while
every layer that can still be inspected would have produced the page object. The one
artifact that could settle it — the response bytes, its content type or its length — was
not captured, and cannot be re-obtained without creating a new session.

## 11. Proposed correction (recommendation only — not implemented)

1. **Make the probe state what it saw.** On the collection step, record and print:
   status, `content-type`, `content-length` if present, byte count, whether the body
   parses, the body's top-level type and key names, and — because the only data involved
   is synthetic — a bounded raw excerpt on mismatch. Turn "`None/[]`" into a diagnosis.
2. **Assert the full contract, not just the count:** `count == 1`, `employees[0]` fields,
   `limit == 100`, `next_after is None`, and that no key outside the four approved ones is
   present.
3. **Stop silently coercing:** raise a distinct, explicit failure for
   "valid JSON that is not an object" and for "object missing the page keys", instead of
   collapsing both to `{}`.
4. **Fix the inherited key error** in the Activation-E probe (`items` → `employees`) so the
   earlier checkpoint's list result is no longer misleading.
5. **For this checkpoint:** either (a) re-observe the collection once, read-only, with the
   capture above under explicit authorization, or (b) accept the collection endpoint as
   verified by contract + runtime service + database (the evidence in §5/§6) and treat the
   probe assertion as the only unverified element.
6. **Housekeeping:** the checkpoint's login session is live until 22:44:55Z; let it expire
   or revoke it in a later authorized step.

## 12. Can lifecycle verification safely resume?

**Yes, and nothing needs repairing first.** State is intact and attributable:

* B1 create is complete and correct: one row, active, correct id/name/`created_at`.
* B2 individual read is complete and correct (four fields, byte-identical to create).
* B3 rename, the immutable-field probe, B4 deactivation and B6 were **not executed** — no
  partial mutation, no intent record, nothing to unwind.
* Audit chain PASS at 18 records; attendance journal and biometric/model directories empty;
  containers and Git unchanged.

One practical constraint: re-running `lifecycle_verify.py` as-is would issue `POST
/api/v1/employees` again and must be expected to fail with `409 EMPLOYEE_EXISTS` (which the
abort logic would treat as a stop). Resuming therefore needs a probe that **adopts the
existing `CP6B-SYN-20261127-01`** (read it, verify it, then continue at the collection
check and B3/B4) rather than creating it again. The probe also needs the capture fix from
§11, and a fresh login (a new session) — both outside this diagnostic's authorization.

The failure was a verification-instrument failure, not a system failure; no application
data, endpoint or journal needs correction.
