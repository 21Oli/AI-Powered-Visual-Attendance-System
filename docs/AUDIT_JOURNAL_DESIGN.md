# P5.5 — Audit Journal: Design and Decision Record (P5.5.1)

**Status: P5.5.1 design approved by the project owner. P5.5.2 (audit event
schema, canonical serialization, SHA-256 record hashing and hash-chain
verification primitives) is implemented in `src/audit_schema.py` and awaits
independent review; the owner-approved `YYYY-MM-NNN` segment-identity correction
is applied (§16). P5.5.3 (the durable, verified, poisoning writer) is
implemented in `src/audit_writer.py` (§17), P5.5.4 (the audit service layer) in
`src/audit_service.py` (§18), P5.5.5 (route integration and restricted mode) in
`src/api_audit.py`/`src/api.py` (§19) and P5.5.6 (the read-only verifier CLI) in
`tools/audit_verify.py` (§11). **P5.5.6 and P5.5.7.2 are accepted by the project
owner; P5.5.2–P5.5.5 await review.** P5.5.7.2 (the manifest schema, canonical
hashing, manifest-chain verification and archive-reference validation) lives in
`src/audit_manifest.py`. **P5.5.7 is implemented and awaits independent
review**: durable manifest persistence (`src/audit_manifest_store.py`),
file-level archive and history verification (`src/audit_archive.py`),
operator-controlled rotation, crash recovery and retention recording
(`src/audit_rotation.py`, `tools/audit_rotate.py`), manifest-aware writer startup
(`src/audit_writer.py`) and the three-mode read-only verifier
(`tools/audit_verify.py`). Nothing rotates automatically, nothing is deleted
automatically, and no rotation has been run against a live deployment.**
This document supersedes the first P5.5.1 design summary (which lived only in
the review report), resolves the independent engineering review findings and
records the owner's decisions (§14) plus the P5.5.2 implementation notes (§15).

Scope: a separate, append-only, hash-chained audit journal for security events.
Not an audit database table, not an external logging service, not biometric
storage, and not a change to employee or attendance semantics.

---

## 1. Confirmed architecture

* Journal separate from the attendance JSONL journal.
* Active journal: `data/audit/audit.jsonl`.
* Append-only JSON Lines, one JSON object per line, UTF-8, `\n` terminated.
* SHA-256 over canonical JSON; per-record digest plus previous-hash link.
* Every append is `write` → `flush` → `os.fsync` before it is treated as
  durable.
* No automatic repair, truncation or rewriting of torn or corrupt records.
* Employee and attendance mutations are **mandatory, fail-closed** audited.
* Login, logout and permission-denial events are **best-effort**.
* Verification CLI is read-only.
* Retention is **at least 365 days**, initially **archive-only**; there is no
  automatic deletion and no deletion schedule in P5.5.
* Rotation is **operator-controlled**, never automatic at startup.
* No new database table, Redis, external logging service, or biometric data.
* Timestamps are application-generated UTC from the existing clock seam.
* Actor identity comes only from the validated `AuthenticatedPrincipal`.
* Tamper-evident, **not** tamper-proof: an attacker who can rewrite the whole
  journal and manifest can rebuild every digest. No document or CLI output may
  claim otherwise.

---

## 2. Record schema (event journal)

One line per record, exactly these top-level fields; unknown or missing fields
are invalid.

| Field | Type | Nullable | Rule |
|---|---|---|---|
| `schema_version` | int | no | `1` for P5.5 |
| `sequence` | int | no | **Global** 1-based sequence, never reset (see §4) |
| `segment_id` | string | no | `YYYY-MM-NNN` — UTC **allocation** month plus a `001`–`999` ordinal (§4, §16); unique across all segments; never an ordering claim |
| `segment_sequence` | int | no | 1-based position **within** the segment |
| `audit_id` | string (UUIDv4) | no | Stable record identity |
| `timestamp` | string | no | UTC, `YYYY-MM-DDTHH:MM:SS.ffffffZ` |
| `actor_user_id` | string | **yes** | `null` iff `actor_role` is `null` (§2.2) |
| `actor_role` | string | **yes** | `Admin` \| `HR Manager` \| `Operator` \| `Auditor` |
| `action` | string | no | Closed vocabulary (§2.3) |
| `target_type` | string | **yes** | `employee` \| `attendance_event` \| `account` \| `session` \| `endpoint` |
| `target_id` | string | **yes** | Opaque identifier only; ≤ 256 chars; never a name, hash, token or free text |
| `outcome` | string | no | `success` \| `denied` \| `error` \| `uncertain` |
| `reason_code` | string | no | Closed vocabulary (§2.4) |
| `correlation_id` | string (UUIDv4) | **yes** | Result records: the intent's `audit_id`; standalone events: `null` |
| `request_id` | string (UUIDv4) | **yes** | Server-generated request ID; `null` outside an HTTP request |
| `source` | string | no | `api` \| `cli` \| `system` (no other values; no `test`) |
| `metadata` | object | no | Allowlisted scalar keys only, `{}` when empty (§2.5) |
| `previous_hash` | string | no | Lowercase 64-hex SHA-256; genesis per §4 |
| `record_hash` | string | no | Lowercase 64-hex SHA-256 of the canonical body |

Size bounds (enforced at construction, before any write): serialized record
≤ 8192 bytes; `metadata` ≤ 16 keys and ≤ 1024 bytes serialized; `target_id`
≤ 256 chars; strings must be valid UTF-8 without lone surrogates.

### 2.1 Binding rules

* `schema_version`, `sequence`, `segment_id`, `segment_sequence`, `audit_id`,
  `timestamp`, `action`, `outcome`, `reason_code`, `source`, `previous_hash`
  and `record_hash` are always present and non-null.
* `actor_user_id`/`actor_role` are both `null` (pre-authentication/system) or
  both set. A null actor is only valid for `auth.login`/`auth.logout` with a
  pre-session outcome, and always with a reason code that does not describe an
  authenticated actor's action.
* `correlation_id` equals the intent record's `audit_id` for result records and
  is `null` for standalone events (`auth.login`, `auth.logout`, `authz.denied`).
* `target_type`/`target_id` are both `null` or both set. Login failures use
  `target_type="account"` and **`target_id=null`** (no username key retained).
* `metadata` values must be `str`, `int` or `bool`; no floats, no nested
  objects, no arrays.

### 2.2 Actor model

`AuthenticatedPrincipal` supplies `user_id` and `role`; nothing else is read
from the request. Unauthenticated events (failed login, rate-limited login,
malformed credentials) are system events with a null actor. There is no
"system user" pseudo-identity with a grantable role.

### 2.3 Closed action vocabulary

`employee.create`, `employee.update`, `employee.deactivate`,
`attendance.checkin`, `attendance.checkout`, `auth.login`, `auth.logout`,
`authz.denied`.

Deliberately absent: `audit.verify` (the verifier is read-only and writes no
events) and `audit.rotate` (rotation evidence lives in the **manifest**, not the
event journal — see §9). Callers cannot supply action names; the enum refuses
unknown values.

### 2.4 Closed reason-code vocabulary

`OK`, `AWAITING_RESULT`, `EMPLOYEE_EXISTS`, `EMPLOYEE_NOT_FOUND`,
`EMPLOYEE_INVALID`, `EMPLOYEE_INACTIVE`, `NO_OPEN_SESSION`, `OPEN_SESSION_EXISTS`,
`CHECKIN_COOLDOWN`, `CHECKOUT_COOLDOWN`, `PERSISTENCE_UNCONFIRMED`,
`JOURNAL_CORRUPT`, `INVALID_CREDENTIALS`,
`ACCOUNT_INACTIVE`, `RATE_LIMITED`, `SESSION_ABSENT`, `SESSION_INVALID`,
`PERMISSION_DENIED`, `DATABASE_UNAVAILABLE`, `DATABASE_OUTCOME_UNKNOWN`,
`INTERNAL_ERROR`, `VALIDATION_FAILED`.

`AUDIT_WRITE_FAILED` is deliberately **not** a reason code: a failed audit write
cannot be recorded in the journal that just failed. Such failures are surfaced
as structured operational logs only (§8).

### 2.5 Metadata allowlist

Only these keys may appear, with scalar values:

`endpoint` (route template such as `/api/v1/employees/{employee_id}`, never a
raw URL, never a query string), `method`, `http_status`,
`employee_active_after`, `journal_event_id`, `prior_role`, `new_role`.

Request bodies, query strings, headers, cookies, file paths, DSNs, usernames,
names and biometric values are never valid metadata. `endpoint` is a route
template so an attacker cannot inject a path into the audit trail.

### 2.6 Example (result record)

```json
{"schema_version":1,"sequence":42,"segment_id":"2026-11","segment_sequence":42,
 "audit_id":"6a0e…","timestamp":"2026-11-14T11:02:33.123456Z",
 "actor_user_id":"user-1","actor_role":"Admin","action":"employee.deactivate",
 "target_type":"employee","target_id":"E1","outcome":"success","reason_code":"OK",
 "correlation_id":"c6f1…","request_id":"0b1d…","source":"api",
 "metadata":{"endpoint":"/api/v1/employees/{employee_id}/deactivate","method":"POST","http_status":200},
 "previous_hash":"<64 hex>","record_hash":"<64 hex>"}
```

---

## 3. Canonical serialization and hashing

* `record_hash = sha256(canonical_body_bytes).hexdigest()` where
  `canonical_body_bytes = json.dumps(body, ensure_ascii=False, sort_keys=True,
  separators=(",", ":"), allow_nan=False).encode("utf-8")` and `body` is every
  field except `record_hash`.
* Timestamps are normalized **before** serialization: timezone-aware UTC,
  microseconds always present, `%Y-%m-%dT%H:%M:%S.%06dZ`. `isoformat()` output
  (`+00:00`) is never stored, so one logical record has exactly one digest.
* Integers only for `schema_version`, `sequence`, `segment_sequence`; metadata
  values are int/str/bool.
* Verification re-serializes the parsed body canonically; formatting
  differences in the file (key order, whitespace) do not change the digest, but
  any change to a field value, type or nullability does.
* Digests are compared with `hmac.compare_digest`.
* A record with an unknown `schema_version` is invalid — it is never parsed
  "best effort".

---

## 4. Chain, sequence and genesis

* Genesis: the first-ever audit record has `previous_hash = "0" * 64`.
* Every later record's `previous_hash` equals the immediately preceding
  record's `record_hash` — **including across segment boundaries**. Segment
  rotation never resets the chain to zeros.
* `sequence` is **global**: the first record is `1` and each later record is
  `previous.sequence + 1`, across all segments, forever.
* `segment_sequence` is segment-local: the first record of each segment is `1`
  and each later record in that segment increments by one.
* `segment_id` is `YYYY-MM-NNN`: the UTC month in which the segment was
  **allocated**, plus a `001`–`999` allocation ordinal (e.g. `2026-11-001`,
  `2026-11-002`, `2026-12-001`). Ordinal `000` and four-digit ordinals are
  invalid. The identifier is unique across all segments (current and archived);
  a segment cannot be reopened once sealed. Any number of segments may be
  allocated in one calendar month — "monthly" is a rotation cadence target, not
  a uniqueness guarantee (§16).
* Segment order is established by global sequence continuity, segment-local
  restart at 1, and the predecessor `record_hash` link — **never** by comparing
  segment labels. The verifier performs no lexical ordering check; manifest
  seal order is added in P5.5.7.
* A record's `timestamp` is independent of its segment's allocation month: the
  schema validates the fixed UTC form only and never requires month equality
  (§16.5).
* Verifier continuity rules:
  1. within a segment: `segment_sequence` rises by exactly 1, and global
     `sequence` rises by exactly 1;
  2. at a segment boundary: the first record's global `sequence` equals the last
     record of the preceding segment + 1, and its `previous_hash` equals that
     record's `record_hash`;
  3. the first available segment's first record is either the true genesis
     (`"0"*64`, `sequence == 1`) or an anchor whose predecessor is declared
     unavailable by a `retention_decision` manifest entry (§9) — in the latter
     case the run is reported as anchor-only coverage, never full-chain.
* There are **no trusted checkpoints** in P5.5: none may be created, and the
  writer has no shortcut that skips verification (§5).

---

## 5. Writer trust, poisoning and durability

* **Full verification before the first write.** A writer construction reads the
  active journal **and** the manifest **and** every declared sealed segment,
  verifies the entire available chain (§4, §9.4) and only then accepts writes.
  It never trusts the tail record's hash alone, never trusts a cached last hash
  from a previous run, and never trusts a file's size. A file-size or serial
  mismatch is used only as a change detector that makes the writer refuse; it is
  never evidence of integrity.
* If verification fails, the writer is not created; the application enters
  restricted mode (§7) and no appends occur.
* **Process-local `threading.Lock`** serializes append steps inside the process
  (sync routes run in a thread pool). An OS advisory lock on the journal
  (`msvcrt.locking` on Windows, `fcntl.flock` on POSIX) is held for the append as
  defense-in-depth against an accidental second process; this is **not**
  multi-process support and is documented as best-effort.
* **Single writer state machine**: `initializing → ready → poisoned`.
  * Append steps are ordered: build body (sequence = last+1, previous_hash =
    last hash) → canonicalize → digest → `write(line + "\n")` → `flush()` →
    `os.fsync(fd)` → update cached last sequence/hash → return.
  * Only a successful `fsync` advances the cache.
  * **Any ambiguous failure poisons the writer**: a raised `OSError` from
    `write`, `flush`, `fsync`, a partial write, a short write, an interrupted
    call, or a file-size/serial mismatch. A failed write does **not** prove no
    bytes reached disk.
  * A poisoned writer refuses every subsequent append with
    `AuditJournalPoisonedError`. It never retries, never truncates, never
    repairs, and never "reopens" the file.
  * Recovery is explicit: stop the process, run the read-only verifier, resolve
    the tail by operator procedure, then start a fresh writer (which performs
    full verification again). There is no automatic recovery path.
* Typed errors (all `AuditJournalError` subclasses; messages are safe for
  server logs, never for clients):
  `AuditJournalIntegrityError` (verification failed, carries line/position),
  `AuditJournalCorruptError` (torn/malformed tail or schema violation),
  `AuditJournalUnavailableError` (directory/file/permission/disk I/O),
  `AuditJournalPoisonedError` (instance poisoned), and
  `AuditJournalContendedError` (external writer detected).
* Diagnostics: server-side structured log with the error class and the journal
  path only; client responses carry a stable code and a fixed sentence, never a
  path, exception message or stack trace.
* No directory `fsync` is claimed as a guarantee: file `fsync` is the durability
  boundary for record contents, and directory-entry durability (segment rename)
  is explicitly best-effort and re-verified by the manifest (§9).

---

## 6. Crash and corruption behavior

| Scenario | Journal state | Behaviour |
|---|---|---|
| Crash before append | unchanged | No record; for a mutation this is "intent not written", so the mutation was never attempted |
| Crash during append | torn tail (no final newline) | Writer refuses to start (restricted mode); verifier reports integrity failure at the tail; nothing is repaired |
| Crash after append, before response | record durable | The record is the truth; a client retry creates a second, correlated record |
| Crash between intent and result | intent `outcome=uncertain`, `reason_code=AWAITING_RESULT` | Pending, not success; result may never exist |
| Corrupt middle record | chain broken | Full verification fails; writer refuses; verifier names the line |
| Corrupt manifest / missing segment | archive inconsistency | Verifier exit 5 (recovery required); writer refuses (restricted mode) |
| Duplicate sequence or reordered records | chain/sequence invalid | Verification failure; never "fixed" |
| Disk full / permission denied | append raises | Writer poisons; mutation fails closed (§7, §10) |
| Journal path is a directory or unreadable | unavailable | Writer refuses; restricted mode |

Normal operation never truncates, rewrites or repairs. Remediation is an
operator procedure documented in P5.5.7 (inspect, move aside, re-verify).

---

## 7. Startup, missing journal and restricted mode

* **Safe initialization** is allowed only when `data/audit/` contains no
  journal, no manifest and no archive files (absent or empty directory): the
  writer creates `audit.jsonl` and the manifest, both starting at genesis.
* In every other case the writer performs full verification (§5). Success →
  `ready`. Any failure → **restricted mode**:
  * the four audited mutation routes answer `503 AUDIT_UNAVAILABLE` and perform
    no business operation;
  * reads (`GET` employees/attendance), `/health`, login, logout and `/auth/me`
    keep working; best-effort events are skipped and surfaced in logs;
  * one critical structured log line records the failure class and path;
  * `/health` keeps its existing liveness contract (process is up) and does not
    become an audit-readiness claim; P5.5 does not change its schema.
* An optional strict mode (`AUDIT_REQUIRE_INTEGRITY`, staging/production) may
  refuse to start at all instead of running restricted; that is an owner
  decision (§13) and is not implemented in P5.5.2–P5.5.6.
* P5.5.3 implements startup verification in `src/audit_writer.py` (typed
  construction failure, no writer returned). The restricted-mode **wiring** —
  the 503 responses and the critical startup log — remains P5.5.5.

---

## 8. Best-effort events and failure surfacing

For `auth.login`, `auth.logout` and `authz.denied`:

* The audit write is attempted but never changes the HTTP response, status code,
  headers or cookies. Login throttling, origin checks, session behavior and
  authorization decisions are untouched.
* A failure produces one structured `WARNING` log carrying: the action, the
  request ID (when present), and a safe error classification
  (`AuditJournalUnavailableError`, `AuditJournalPoisonedError`,
  `AuditJournalCorruptError`, `AuditJournalIntegrityError`). No username, no
  actor identity for failures, no password/hash/token/cookie/DSN value, no
  metadata content.
* A failed best-effort write cannot record `AUDIT_WRITE_FAILED` in the journal
  that failed; it is observable only through logs. Operational alerting on that
  log line is the documented mechanism.
* Record size bounds (§2) keep a disk-fill attempt from writing arbitrarily
  large lines; login attempts are already bounded by the existing 5/15-minute
  throttle. **No new throttling is added** and the approved throttle policy is
  unchanged.
* Login failure records use `target_type="account"`, `target_id=null`: the
  normalized username is deliberately not retained.

---

## 9. Retention, rotation and the manifest

Policy: **retain at least 365 days; initial implementation is archive-only; no
automatic deletion and no deletion schedule.** Rotation is operator-controlled
(target cadence: monthly) and runs while the application is stopped, or under
the writer's exclusive lock with the writer disabled; rotation is implemented in
**P5.5.7**, not P5.5.3.

### 9.1 Layout

```
data/audit/
  audit.jsonl                       active segment (append-only, chained)
  archive/audit-<first>-<last>.jsonl sealed segments (immutable, chained)
  manifest.jsonl                    append-only segment index (own chain)
  .rotation.lock                    operator rotation lock (no secrets)
```

### 9.2 Manifest schema (distinct from the event schema)

One line per entry: `manifest_version` (1), `manifest_sequence` (global, 1-based),
`entry_type` (`segment_sealed` | `retention_decision`), `segment_id`,
`disposition` (`archived` | `archived_offsite`), `segment_file` (relative path
under `data/audit/`, `null` for an offsite disposition), `first_global_sequence`,
`last_global_sequence`, `record_count`, `first_previous_hash`,
`last_record_hash`, `sealed_at` (same fixed UTC format), `tool`,
`tool_version`, `previous_manifest_hash`, `entry_hash`. Unknown or missing
manifest fields are invalid, exactly like event records.

`entry_hash = sha256(canonical_json(body without entry_hash))`, chained by
`previous_manifest_hash` with the same `"0"*64` genesis. Sealed-segment entries
are unique per `segment_id`; a duplicate is an integrity failure. Retention
entries record `segment_id` and the disposition (`archived_offsite`) plus the
record count — never a claim that contents were verified after removal.

**Schema implemented in P5.5.7.2** (`src/audit_manifest.py`). The immutable
`ManifestEntry` carries exactly the sixteen fields above — nothing more is
accepted, nothing less is optional — and enforces:

* `manifest_version` is `1`; `manifest_sequence` is a positive integer
  contiguous from 1; `segment_id` uses the approved `YYYY-MM-NNN` form
  (ordinal `001`–`999`).
* `record_count` must equal `last_global_sequence - first_global_sequence + 1`
  and be at least 1. The segment-local bounds are therefore implied (1 and
  `record_count`) and are exposed as derived values rather than stored fields,
  so the approved field set is unchanged.
* `entry_type` and `disposition` are closed vocabularies paired by rule:
  `segment_sealed` requires `archived` and a non-null `segment_file`;
  `retention_decision` requires `archived_offsite` and a null `segment_file`.
* `segment_file` must be exactly
  `archive/audit-<first_global_sequence>-<last_global_sequence>.jsonl`
  (§9.1/§9.3): a relative POSIX path with the approved `archive` component and
  no absolute path, drive/UNC/scheme prefix, backslash separator, `.`/`..`
  component, other extension or leading zero; the file-name bounds must agree
  with the entry's own sequences. Nothing is opened or resolved.
* `sealed_at` uses the event schema's fixed UTC microsecond form; `tool` is a
  lowercase stable name of at most 64 characters and `tool_version` at most 32
  characters of letters, digits or `.`, `_`, `+`, `-`.
* `entry_hash` is the SHA-256 digest of the canonical JSON body without
  `entry_hash`, using the **event schema's** canonical serializer (sorted
  keys, `","`/`":"` separators, no ASCII escaping, no NaN) and constant-time
  comparison on verification. Manifest hashes never reuse event hashes.
* Unknown or missing fields, wrong types, oversized values, unknown
  vocabularies and unsupported versions are refused, exactly like events.

**Manifest chain implemented in P5.5.7.2** (`verify_manifest`):
`previous_manifest_hash` links from the `"0"*64` genesis; `manifest_sequence`
is contiguous from 1; every `entry_hash` matches its canonical body; a
`segment_id` is sealed at most once; a `segment_file` is referenced at most
once; each sealed segment continues the global sequence
(`first_global_sequence` = previous `last_global_sequence` + 1) and the anchor
(`first_previous_hash` = previous `last_record_hash`); a `retention_decision`
follows its seal, appears once per segment and repeats that seal's bounds,
record count and anchors exactly (a contradicting decision is refused). Order
is the **manifest order**; segment labels are never sorted and the allocation
month is never compared with event timestamps. An empty manifest is valid and
invents no segment. All of this is in-memory and pure: P5.5.7.2 reads no file,
so it proves the manifest's own chain and its statements about segments — never
that segment or archive bytes exist or match them.

### 9.3 Rotation steps (operator tool — implemented in P5.5.7)

1. Stop the application (or take the exclusive writer lock with the writer
   disabled); verify the full available chain; ensure the active file ends with
   a newline.
2. `os.replace(active, archive/audit-<first>-<last>.jsonl)`; `fsync` the
   directory (best effort, verified by step 3/4 and by the verifier).
3. Append the `segment_sealed` manifest entry with the segment's first/last
   global sequence, record count, `first_previous_hash`, `last_record_hash` and
   fsync; mark the archive file read-only where the OS allows.
4. Create the new empty active journal under a fresh `YYYY-MM-NNN` id (the
   deterministic successor of the sealed segment); its first record links to the
   sealed segment's `last_record_hash` and continues the global sequence. No
   `audit.rotate` event is written to the event journal.

**Implemented** in `src/audit_rotation.py`, driven only by
`tools/audit_rotate.py`. Every precondition is checked before anything changes:

* the application is stopped, and the tool additionally takes the writer's own
  non-blocking byte-0 lock on `audit.jsonl`, refusing on contention. On Windows
  that lock is mandatory for other handles, so a live writer makes verification
  fail closed rather than race;
* the exclusive `data/audit/.rotation.lock` is held, which also serialises
  manifest appends;
* the manifest chain and every declared archive verify, and no unregistered
  archive, stray archive entry or recovery state is present;
* the active journal verifies against the sealed history, ends with a newline,
  and contains exactly one non-empty segment that is not already sealed;
* the destination `archive/audit-<first>-<last>.jsonl` does not exist.

On a fresh installation the `archive/` directory may not exist yet. The writer creates
it when it initializes an installation (`src/audit_writer.py` `_initialize`), and the
rotation itself creates the empty directory under the lock immediately before the
rename, after the checks above, if it is still absent (P8.6 Task 02, F-P83-01). Only an
empty directory is created: a missing declared archive is an integrity failure long
before this point, no audit file is touched, and a creation failure aborts the rotation
with `ARCHIVE_DIRECTORY_NOT_CREATED` before anything is renamed. `--status` and
`--dry-run` never create it.

`--dry-run` performs exactly the same verification and prints the plan without
changing anything — it does not even create the lock file. The real run
re-verifies under the lock, re-checks that the journal's size, mtime and
identity still match the plan, `os.replace`s the journal, attempts a directory
`fsync` (best effort; reported as supported or not), appends exactly one
`segment_sealed` entry and confirms it durably, marks the archive read-only
where the OS allows it (reported, never fatal), and creates the next active
journal empty and exclusively. A failure after the rename reports **recovery
required** with the command to run and never renames anything back.

### 9.4 Rotation crash recovery

| Crash point | Saved state | Behaviour and operator action |
|---|---|---|
| During step 1 | Nothing changed | Re-run rotation; no journal change. Verifier still passes. |
| After rename, before manifest entry | Archive present, manifest lacks the segment | The verifier exits **5** (`ARCHIVE_UNREGISTERED`). Run `python -m tools.audit_rotate --register-existing [PATH]`, which re-verifies the archive's schema, digests, sequence continuity, segment identity, bounds and anchors against the existing manifest and the remaining active journal before appending exactly one seal. Never silent, never a second seal. |
| After manifest entry, before new active file | Manifest declares the segment, active journal absent | The verifier exits **5** (`ACTIVE_SEGMENT_MISSING`) and the writer refuses to start. Run `python -m tools.audit_rotate --create-active`, which verifies the whole history first, then creates an empty active journal and never overwrites one. |
| After new active file, before first record | Empty active file | Normal. The next segment id is derived from the sealed predecessor (same allocation month, ordinal + 1), so every restart agrees; the first append links to the manifest's final record hash and continues the global sequence. |
| Crash mid-manifest append | Torn manifest tail | The verifier exits **5** (`MANIFEST_TORN_TAIL`) and the writer refuses. No truncation or reconstruction exists: investigate, then resolve with the verifier's evidence. |

A crash may never produce silent loss, duplicate acceptance of one segment, or a
chain reset; an inconsistent state is detected and reported, never "fixed".
Exit code 4 remains "unexpected internal error" and is **not** used for
recovery states (§11).

### 9.5 Verification coverage (three distinct modes — implemented in P5.5.7)

1. **Full historical record-chain verification** (`full-record-chain`) — every
   record of every available segment, all digests, sequences, predecessor links
   and segment boundaries, including the active journal.
2. **Segment/manifest continuity** (`segment-manifest-continuity`) — the
   manifest chain, every declared archive's presence, and each archive's record
   count, global bounds and both hash anchors matched against the declaration.
3. **Anchor-only** (`anchor-only`) — a segment whose archive is absent after a
   valid owner-approved `archived_offsite` retention decision. Its manifest
   entry, anchors and continuity are verified; its records are **not**
   content-verified. The report says so explicitly and never calls the run a
   full historical verification.

The read-only verifier always prints the applied modes, every anchor-only
segment, and `Segments not content-verified`. A missing archive **without** a
retention decision is an integrity failure; a missing archive **with** one is
anchor-only coverage; a restored archive under an offsite decision is
content-verified again.

### 9.6 Manifest persistence and durability

`src/audit_manifest_store.py` is the only writer of `manifest.jsonl`:

* one canonical entry per line, UTF-8, `\n` terminated, append only;
* the whole existing manifest is re-read and its chain verified before every
  append, so an idle process cannot append onto stale state and fork the chain;
* the candidate entry is validated together with the existing chain **in
  memory** before a byte is written, so a rejected seal or retention decision
  never reaches the file;
* the write is `canonical_json_text(entry) + "\n"`, then `flush`, then
  `os.fsync`, then a size/identity/path confirmation; the in-memory state
  advances only afterwards;
* a failed or ambiguous write poisons the instance for the rest of its life,
  exactly like the journal writer;
* there is no truncate, rewrite, repair, normalisation or automatic recovery.

A verified manifest proves its own chain and its statements about segments. It
never proves that an archive exists or matches; only re-reading the archive
does (§9.5).

### 9.7 Segment allocation

Segment identifiers are `<UTC allocation month>-<ordinal>` with ordinal
`001`-`999` (design §16). Implemented in `src/audit_layout.py`:

* a brand-new installation (no sealed segment) opens the current UTC month with
  ordinal `001`;
* every later segment is the **successor of the last sealed segment** — same
  allocation month, next ordinal. An empty active journal stores no identifier
  of its own, so this derivation from persisted state is the only rule that
  makes a restart, an interrupted rotation and a re-run agree (§9.4 rows 3-4);
  the month is an allocation label and is never compared with event timestamps;
* ordinal `999` raises an explicit error and requires an operator decision; no
  identifier is ever reused, renamed or wrapped around;
* ordering is never derived from the label — never lexically sorted.

### 9.8 Retention decisions

Retention is archive-only, at least 365 days, with no automatic deletion, no
deletion schedule, no background job and no automatic offsite movement. The only
implemented retention action is the explicit operator record:

```
python -m tools.audit_rotate --retention <SEGMENT_ID>
```

It requires an existing seal, refuses a second decision for the same segment,
re-verifies the archive contents first, and appends a `retention_decision` entry
with `disposition=archived_offsite`, `segment_file=null` and the seal's exact
bounds, count and anchors. It never moves, deletes or blesses the removal of a
file, and a decision never proves that contents were verified after removal.

### 9.9 Operator CLI

```
python -m tools.audit_rotate --status
python -m tools.audit_rotate --dry-run
python -m tools.audit_rotate
python -m tools.audit_rotate --register-existing [PATH]
python -m tools.audit_rotate --create-active
python -m tools.audit_rotate --retention SEGMENT_ID
```

`--audit-dir PATH` or `--journal PATH` selects the installation (default
`PROJECT_ROOT/data/audit`). Exit codes: `0` success, `1` integrity failure with
nothing changed, `2` unavailable or contended, `3` usage error, `4` unexpected
internal error, `5` recovery required. Output is sanitized: no record bodies,
identifiers from records, metadata values, credentials, OS error text or stack
traces.

### 9.10 Recovery runbook

1. **Stop audited writes.** Stop the application (or confirm it is stopped).
   Do not delete, truncate, rename or recreate any audit file by hand.
2. **Establish the state.** `python -m tools.audit_verify` — note the exit code
   and category. `0` needs no recovery; `5` means one of the documented crash
   states below; `1` is corruption/data loss and must be investigated before
   anything else; `2` means a file could not be read reliably (permissions, a
   live writer, or a file changing during the read).
3. **`ARCHIVE_UNREGISTERED`.** An archive exists without a seal. Confirm the file
   is the one produced by the interrupted rotation, then run
   `python -m tools.audit_rotate --register-existing archive/audit-<first>-<last>.jsonl`.
   The command refuses a torn, tampered, misnamed, non-contiguous, already-sealed
   or ambiguous archive. Re-run the verifier afterwards.
4. **`ACTIVE_SEGMENT_MISSING`.** A segment is sealed and the active journal is
   gone. Run `python -m tools.audit_rotate --create-active`; it verifies the whole
   history first and refuses to replace any existing file. Re-run the verifier.
5. **`MANIFEST_TORN_TAIL`.** A manifest append was interrupted. Nothing
   reconstructs or truncates it. Preserve the file, record its exact size and the
   verifier output, and decide explicitly whether the incomplete entry is the
   operation you were performing. There is no automated repair, and this milestone
   provides none.
6. **`ARCHIVE_MISSING` / `ARCHIVE_HASH_MISMATCH` / `ARCHIVE_COUNT_MISMATCH`.**
   Historical data is missing or does not match the manifest. Do not create a new
   chain and do not register a substitute. Treat it as a data-loss incident; the
   writer stays restricted until the state verifies.
7. **Restart.** Start the application only after the verifier exits `0`. The
   writer re-verifies the manifest, every archive and the active boundary before
   becoming ready and refuses otherwise.
8. **Retention.** Record an offsite decision *before* moving media, with the
   archive still present and verified (`--retention`). Afterwards the verifier
   reports that segment as anchor-only until the archive is restored.

### 9.11 Filesystem limitations and what is validated

* Locks are **advisory** and non-blocking. They defend against an accidental
  second process; they do not stop a non-cooperating process or a privileged
  adversary. Windows byte locks are mandatory for other handles, while POSIX
  `flock` is advisory — the two platforms therefore do not behave identically.
* Directory `fsync` is not available on Windows and is attempted best-effort on
  POSIX; the rotation report states which happened.
* **Concurrency model (P5.5.8.4).** A module-level `threading.Lock` serialises
  every append inside one process, so concurrent threads queue rather than
  interleave. The single-writer assumption is unchanged: a second writer or
  process is refused and poisoned rather than merged, and rotation is an
  exclusive operator operation that must not overlap a live writer. The bounded
  soak (20 threads × 50 appends; 12 rotations across a month boundary) verifies
  ordering, hash continuity, manifest chaining and archive preservation in one
  process on a local filesystem **only**. No multi-process, distributed,
  network-filesystem or production-load guarantee is made.
* Read-only marking uses `chmod` and is not an immutability guarantee on either
  platform (Windows in particular does not prevent deletion or rename).
* Each file is read whole into memory, as the P5.5.6 verifier already did for the
  active journal. A very large segment is therefore bounded by available
  memory; streaming verification is not implemented and is not claimed.
* The verifier takes no lock and promises no filesystem snapshot: it detects a
  file changing during its own read and refuses PASS, but it cannot prove
  cross-file atomicity.
* Verified offline: schema, hashing, manifest chain, archive contents, rotation
  ordering, every crash stage above, retention/anchor-only reporting and the
  CLI. **Not** validated: a live PostgreSQL deployment, a running FastAPI
  process rotating under real load, camera/biometric data, network filesystems,
  distributed writers, or any production deployment.

---

## 10. Mutation audit protocol and HTTP contract

Applies to `employee.create`, `employee.update`, `employee.deactivate`,
`attendance.checkin`, `attendance.checkout` (and, from P5.6, user/role changes).

1. **Intent**: build and durably append `outcome=uncertain`,
   `reason_code=AWAITING_RESULT`, with actor, action and target. If this write
   fails or the writer is not `ready`, the mutation is **not executed** and the
   response is `503 AUDIT_UNAVAILABLE`.
2. **Execute** the unchanged business operation.
3. **Classify the outcome** into exactly one of:
   * **Confirmed applied** — success was returned and (for attendance) the
     durable append returned.
   * **Confirmed not applied** — evidence proves no effect: request validation,
     business refusal (`CheckinRejected`, `CheckoutRejected`,
     `EmployeeValidationError`), a unique
     constraint rejection during `INSERT`, or a connection that could not be
     opened before any statement ran.
   * **Unknown** — everything else: commit failure, connection loss or timeout
     after a statement was sent, process interruption, or any error whose
     post-state cannot be established. **A database exception is not assumed to
     mean rollback.**
4. **Result** record with `correlation_id` = intent `audit_id`:
   * applied → `outcome=success`, `reason_code=OK`;
   * not applied → `outcome=error`, the matching reason code;
   * unknown → `outcome=uncertain`, `reason_code=DATABASE_OUTCOME_UNKNOWN`
     (or `PERSISTENCE_UNCONFIRMED` for the attendance journal).
5. **Result-write failure**: if the result cannot be recorded after step 2 may
   have succeeded, respond `503 AUDIT_RESULT_UNCERTAIN` — the operation may have
   applied and is not fully audited. Never a 2xx. No retry, no compensating
   write.
6. If the mutation itself failed and the result write also failed, the original
   business error response stands (the state is known unchanged) and the audit
   gap is surfaced in logs.

An intent record proves only that an attempt was started. It is never treated as
success, and a pending intent is reported as unknown.

### 10.1 HTTP contract

| Condition | Status | Code | Fixed message |
|---|---|---|---|
| Writer not ready/poisoned, or intent write failed | 503 | `AUDIT_UNAVAILABLE` | "The operation was not attempted because it could not be audited." |
| Result write failed after the mutation may have applied | 503 | `AUDIT_RESULT_UNCERTAIN` | "The operation may have been applied, but its audit result could not be recorded. Do not retry blindly." |
| Mutation outcome unknown, result record written (`outcome=uncertain`, `reason_code=DATABASE_OUTCOME_UNKNOWN`) | 503 | `DATABASE_UNAVAILABLE` (existing status/code mapping) | "The operation's outcome could not be confirmed; it may or may not have been applied." — the message must state the uncertainty and must never imply definite failure |
| Best-effort event write failed (login/logout/denied) | unchanged | unchanged | unchanged |

Both audit 503s are sanitized: no exception text, path, stack trace, SQL, token
or username. A 503 under `AUDIT_RESULT_UNCERTAIN` explicitly does not mean the
business operation failed.

---

## 11. Verification CLI (`tools/audit_verify.py`) — P5.5.6 implemented

**Status: P5.5.6 accepted by the owner (committed in `87c73e5`); P5.5.7 extends
it to the manifest and archives and awaits independent review.** The command
line is unchanged (`--journal PATH`), and the installation is the journal's
parent directory, so the same invocation verifies the active journal, the
manifest and every declared archive. The earlier "exit 4" wording for recovery
states is superseded by exit code 5 below.

Read-only: the only filesystem operations are `os.stat` and one binary
read-only open. The tool never creates a missing journal or directory, appends,
truncates, repairs a torn tail, rewrites JSON, recomputes or saves hashes,
changes permissions, deletes, creates a manifest or archive, or constructs
`AuditJournalWriter`. A missing journal is reported and exits non-zero.

Usage:

```
python -m tools.audit_verify [--journal PATH]
python tools/audit_verify.py [--journal PATH]
```

Default: `PROJECT_ROOT/data/audit/audit.jsonl`, derived from the tool's own
location (independent of the working directory); no `.env`, credential,
database or biometric access.

Checks: the path exists and is a regular readable file; UTF-8 and JSON syntax
per line; no empty lines; a non-empty journal ends with a newline (torn tail);
full `AuditEvent` schema; genesis and every predecessor link; every canonical
SHA-256 digest through the schema's constant-time verifier; global sequence
from 1 and contiguous; segment-local sequence from 1 and contiguous; a segment
id never repeats; `YYYY-MM-NNN` identity; timestamps in the fixed UTC form and
non-decreasing within each segment (event month is never compared to the
allocation month and segment labels are never sorted); duplicate `audit_id`.
Timestamps and duplicate ids are checked by the CLI after `verify_chain`, which
owns links, sequences and digests.

Exit codes (stable):

| Code | Meaning |
|---|---|
| 0 | PASS |
| 1 | FAIL — integrity, corruption, schema or history-content failure |
| 2 | FAIL — a required file is missing, not a regular file, unreadable, or changed during verification (no reliable verification was possible) |
| 3 | usage error (invalid command line arguments) |
| 4 | unexpected internal error (verification incomplete) |
| 5 | FAIL — RECOVERY REQUIRED: a documented crash state (torn manifest tail, unregistered archive, sealed segment with a missing active journal) needs an explicit operator action (§9.10) |

Exit 5 is deliberately distinct from both an ordinary integrity failure (1) and
an internal error (4); P5.5.6's meanings for 0-4 are unchanged.

Output: PASS report — journal path, manifest entry count, archived segment
count, active segment identity, total available record count, first/last global
sequence, first/last segment ids in **chain order**, first/last timestamp where
available, final record hash, final manifest hash, the applied coverage modes,
the segments not content-verified and any anchor-only retention coverage. An
empty installation is reported as a valid empty chain and remains
distinguishable from an incomplete historical installation. FAIL report: stable
category, segment id and line when available, one fixed sanitized explanation,
and the next step (the recovery runbook for exit 5, otherwise "stop audited
writes and investigate"). Output never contains record bodies, metadata values,
identifiers from records, usernames, tokens, cookies, biometric data, raw OS
exception text or stack traces.

Concurrency: no lock is taken, so the verifier cannot block or interfere with
the writer's non-blocking exclusive append lock. It reads through one handle
and compares size, mtime and file identity before and after the read, then
re-stats the path after closing; a detected change reports `JOURNAL_CHANGED`,
exit 2, and never PASS. This detects appends and replacements during the run
but is not a transactional snapshot and does not coordinate multiple processes;
run it while audited writes are stopped when a stable snapshot is required
(P5.5.7's operator procedure owns that quiescence).

## 12. Test matrix (planned)

| Area | Cases | Expected |
|---|---|---|
| Schema | missing/unknown fields, wrong types, null-actor rules, unknown action/reason/outcome/source, oversized record/metadata, non-scalar metadata | typed validation error, nothing written |
| Canonicalization | key order, whitespace, `ensure_ascii`, timestamp normalization, int sequences | identical digest; any value change changes it |
| Chain/sequence | genesis, segment boundary link, global vs segment sequence, gap, duplicate, reorder, forged digest | valid chain passes; every defect fails with position |
| Writer trust | existing journal, dirty tail, corrupt middle, manifest mismatch, missing archive | construction refused; restricted mode; no append |
| Poisoning | partial write, short write, `os.fsync` failure, `flush` failure, size mismatch | writer poisoned, no cache advance, all later appends refused, restart requires full verification |
| Concurrency | 20 threads × 50 appends, external writer, OS lock conflict | contiguous unique sequences, valid chain, contention refused |
| Crash | torn tail, crash between intent/result, crash at each rotation stage | explicit integrity/consistency failures, no repair, no duplicate seal, no chain reset |
| Disk/permission | read-only dir, disk-full simulation, unreadable file | typed unavailable error, poison, fail-closed mutation |
| Mutation protocol | intent fail, result fail, applied, not-applied, unknown, both fail | no mutation; 503 `AUDIT_UNAVAILABLE`; 503 `AUDIT_RESULT_UNCERTAIN`; correct result outcomes |
| Best-effort | login success/failure/429, logout, 403 write failures | response unchanged, warning logged, no identity or secret logged |
| Propagation | actor/role, request ID, correlation IDs, `source` | exact values; nulls only where allowed |
| Exclusion | password/hash/token/cookie/DSN/embedding/body in any field | rejected or absent; sweep finds nothing |
| Rotation/retention | seal/rename/manifest/next-active, missing segment with retention entry, offsite disposition | chain continuity preserved; coverage reported honestly; exit 5 for a documented recovery state |
| CLI | healthy, empty, tampered, torn, unreadable, changed during read, bad args, documented recovery state | exit 0/0/1/1/2/2/3/5; no file modification or creation |

All tests use temporary directories, injected clocks and monkeypatched I/O; no
PostgreSQL and no biometric data are required.

---

## 13. P5.5 sub-milestones

| # | Scope | Prerequisites | Exclusions | Verification | Exit criteria |
|---|---|---|---|---|---|
| **P5.5.1** | This design: schema, vocabulary, hash/chain rules, writer trust/poisoning, mutation protocol, startup policy, retention/rotation, CLI contract, test matrix | P5.4.10 accepted | Any code | Owner review of consistency | Owner approves; no open contradiction |
| **P5.5.2** | Schema module: field types/nullability, vocabularies, metadata allowlist, size bounds, canonical serialization, SHA-256, genesis, record validation errors, `YYYY-MM-NNN` segment identity | P5.5.1 | Writer, filesystem, HTTP | 172 unit tests (schema, canonicalization, digests, tamper at record level) | All matrix rows for schema/hash pass; no I/O |
| **P5.5.3** | Durable writer: initialization, full verification before first write, process + OS lock, append/flush/fsync, poisoning, typed errors, restricted-mode signal; **no rotation** — **implemented, awaiting review**: `src/audit_writer.py` | P5.5.2 | Rotation, manifest writes, HTTP wiring | Concurrency, poisoning, verification-before-write, crash/torn tests (57 tests) | Writer never appends to an unverified journal; ambiguous failures poison; rotation absent |
| **P5.5.4** | `AuditService`: actor/request-ID binding, action/reason API, intent/result helpers, best-effort wrapper, safe logging — **implemented, awaiting review**: `src/audit_service.py` | P5.5.3 | Route behavior changes | Unit tests for actor/request propagation, intent/result pairing, logging redaction (40 tests) | Service can emit every event type; no secret in any output |
| **P5.5.5** | Route integration: mandatory intent→mutate→result for the five mutation actions, best-effort login/logout/403, `AUDIT_UNAVAILABLE`/`AUDIT_RESULT_UNCERTAIN` handlers, startup restricted mode — **implemented, awaiting review**: `src/api_audit.py`, `src/api.py`, `src/api_login.py`, `src/api_logout.py`, `src/authz.py` | P5.5.4 | User admin, frontend, new endpoints | Endpoint tests for applied/not-applied/unknown, fail-closed, best-effort (40 tests) | No unaudited success possible; existing auth/authz behavior unchanged |
| **P5.5.6** | Read-only active-journal verifier CLI — **accepted by the owner, committed in `87c73e5`**: `tools/audit_verify.py` | P5.5.3 | Rotation, deletion, manifest/archive verification | CLI tests: tamper matrix, journal bytes unchanged, no creation (38 tests) | Exit 0/1/2/3/4 correct; never writes |
| **P5.5.7.2** | Manifest schema and integrity foundation: `ManifestEntry`, canonical hashing, manifest-chain verification, archive-reference validation — **accepted by the owner**: `src/audit_manifest.py` | P5.5.6 accepted | Manifest file I/O, sealing, archives, rotation, recovery, CLI | Schema/hash/chain/path matrix, no filesystem access (163 tests) | Exact §9.2 field set; chain and continuity rules enforced; no file read or write |
| **P5.5.8.2** | Exclusion sweep harness: escape-aware value and key scanner over journal, manifest, archive, CLI output, logs and sanitized errors — **implemented, awaiting review**: `tests/test_audit_exclusion.py` | P5.5.8.1 | Production code | 52 tests; positive control — done | Detects every category without echoing the value |
| **P5.5.8.3** | Failure and recovery regression: runtime poisoning, restricted-mode entry from history defects, crash → verify → recover → continue cycles — **implemented, awaiting review**: `tests/test_audit_failure_regression.py` | P5.5.8.1 | Production code | 18 tests — done | No false success, no automatic recovery, archives byte-identical |
| **P5.5.8.4** | Bounded concurrency and rotation soak — **implemented, awaiting review**: `tests/test_audit_concurrency_soak.py` | P5.5.8.3 | Multi-process or distributed claims | 5 tests: 20 × 50 appends, 12 rotations, month boundary — done | Ordered unique sequences, intact links, chained manifest, byte-identical archives |
| **P5.5.8.5** | Documentation reconciliation: exit codes, concurrency model, status language — **implemented, awaiting review** | P5.5.8.4 | Production behaviour | Source-versus-document comparison, `git diff --check` — done | No stale contract statements remain |
| **P5.5.8.6** | Acceptance evidence pack — **prepared, awaiting review**: `docs/P5_5_AUDIT_ACCEPTANCE_EVIDENCE.md` | P5.5.8.5 | Acceptance itself | Traceability, test evidence, limitations, owner checklist — done | Evidence complete; acceptance is the owner's decision |
| **P5.5.7** | Durable manifest persistence, archive/history verification, operator rotation, explicit crash recovery, retention recording, manifest-aware writer startup and three-mode verifier; runbook — **implemented, awaiting review**: `src/audit_manifest_store.py`, `src/audit_archive.py`, `src/audit_rotation.py`, `src/audit_layout.py`, `src/audit_locking.py`, `tools/audit_rotate.py`, `tools/audit_verify.py`, `src/audit_writer.py` | P5.5.6, P5.5.7.2 | Automatic rotation scheduler, automatic deletion, automatic repair, database audit tables | Focused, fault-injection and regression suites: 190 new tests (rotation stages, recovery commands, retention/anchor-only, manifest persistence, verifier modes) | Rotation preserves chain; every crash state detected and requires an explicit command; no silent mutation, deletion or repair of history |
| **P5.5.8** | Security regression, fault injection, exclusion sweep, docs and acceptance | P5.5.1–P5.5.7 | P5.6 work | Full matrix + soak + review | All criteria met; owner acceptance |
| **P5.5.8.2** | Exclusion sweep harness: escape-aware sentinel and key scanner over journal, manifest, archive, CLI output, logs and sanitized errors — **implemented, awaiting review**: `tests/test_audit_exclusion.py` | P5.5.8.1 | Production code | 52 tests; planted-sentinel positive control | Detects every category without echoing the value |
| **P5.5.8.3** | Failure and recovery regression: runtime poisoning, restricted-mode entry from history defects, crash → verify → recover → continue cycles — **implemented, awaiting review**: `tests/test_audit_failure_regression.py` | P5.5.8.1 | Production code | 18 tests | No false success, no automatic recovery, archives byte-identical |
| **P5.5.8.4** | Bounded concurrency and rotation soak — **implemented, awaiting review**: `tests/test_audit_concurrency_soak.py` | P5.5.8.3 | Multi-process or distributed claims | 5 tests: 20 × 50 appends, 12 rotations, month boundary | Ordered unique sequences, intact links, chained manifest, byte-identical archives |
| **P5.5.8.5** | Documentation reconciliation: exit codes, concurrency model, status language — **implemented, awaiting review** | P5.5.8.4 | Production behaviour | Source-versus-document comparison, `git diff --check` | No stale contract statements remain |
| **P5.5.8.6** | Acceptance evidence pack — **prepared, awaiting review**: `docs/P5_5_AUDIT_ACCEPTANCE_EVIDENCE.md` | P5.5.8.5 | Acceptance itself | Traceability, test evidence, limitations, owner checklist | Evidence complete; acceptance is the owner's decision |

Rotation is deliberately **P5.5.7**; P5.5.3 implements only the single active
journal.

---

## 14. Owner decisions (approved before P5.5.2)

These were the residual questions in the P5.5.1 review; the project owner has
resolved all seven. They are binding on P5.5.2 and every later sub-milestone.

1. **Login failures store no username.** `target_type="account"`,
   `target_id=null`. The normalized username is never retained in an audit
   record, including on rate-limited and invalid-credential events.
2. **Restricted mode is the startup policy.** A corrupt or unverifiable audit
   store puts the application in restricted mode: reads, `/health` and the
   existing authentication routes keep working, while audited mutations are
   blocked. Strict refuse-to-start remains an optional mode
   (`AUDIT_REQUIRE_INTEGRITY`), not the default and not part of P5.5.2.
3. **`authz.denied` may record the route template and HTTP method** (never a
   query string, path parameters, request body or header). This is the
   `endpoint` + `method` metadata pair.
4. **Retention is at least 365 days, archive-only initially**, with no
   automatic deletion and no deletion schedule.
5. **A missing declared historical segment always prevents new writes**, even
   when a manifest anchor exists. Anchor-only coverage is a reporting mode for
   the read-only verifier, never a licence to append.
6. **`AUDIT_UNAVAILABLE` and `AUDIT_RESULT_UNCERTAIN` are approved** with the
   fixed messages in §10.1.
7. **An unknown database outcome is recorded as `DATABASE_OUTCOME_UNKNOWN`**
   and its API response must explicitly communicate that the outcome is
   unknown; it must never imply definite failure.

Still deferred to later sub-milestones (not open design questions): the exact
archive-offsite wording and 365-day operator procedure (P5.5.7).

## 15. P5.5.2 implementation notes

Implemented in `src/audit_schema.py` (pure, no I/O) and covered by
`tests/test_audit_schema.py`. This section records the concrete choices made
where the design record states a rule but not its mechanical form.

### 15.1 Module contents

* Closed vocabularies: `AuditAction` (7), `AuditOutcome` (4),
  `AuditReasonCode` (20), `AuditSource` (3), `AuditTargetType` (5) — all
  `str`-backed enums; raw strings are refused by the event constructor and
  converted only by `AuditEvent.from_dict`.
* `AuditEvent`: frozen dataclass with all 19 fields, validating every rule in
  §2 at construction: supported `schema_version` (exactly `1`), positive
  global and segment-local sequences, `sequence >= segment_sequence`,
  `segment_id` matching `YYYY-MM`, canonical lowercase UUIDv4 `audit_id`,
  `correlation_id` and `request_id`, the fixed UTC microsecond timestamp, the
  actor and target nullable pairs, outcome/reason coherence, the metadata
  allowlist and the hash formats.
* `validate_metadata`, `canonical_json_text`, `canonical_json_bytes`,
  `format_timestamp`, `parse_timestamp`, `compute_record_hash`,
  `verify_record_hash`, `verify_chain` and `ChainVerification`.
* Constants: `AUDIT_SCHEMA_VERSION`, `GENESIS_PREVIOUS_HASH` (64 zeroes),
  `MAX_RECORD_BYTES` (8192), `MAX_METADATA_KEYS` (16), `MAX_METADATA_BYTES`
  (1024), `MAX_TARGET_ID_LENGTH` (256), `METADATA_ALLOWED_KEYS`.

### 15.2 Rules clarified for implementation

* **Metadata values are `str`, `int` or `bool` only.** Floats are refused
  outright — finite or not — so NaN/Infinity can never reach the serializer
  through metadata. Nesting, arrays and `None` are refused by the same rule.
* **Per-key metadata rules:** `endpoint` must match
  `/[A-Za-z0-9._~{}/-]*` (no scheme, query, fragment or whitespace, ≤ 256
  characters); `method` must be an uppercase HTTP method; `http_status` must
  be an `int` (never `bool`) in 100–599; `employee_active_after` must be a
  `bool`; `journal_event_id` a non-empty control-character-free string ≤ 256;
  `prior_role`/`new_role` an approved role name. Allowlisted string values are
  capped at 256 characters; the 1 KiB and 16-key bounds are enforced
  independently as defensive limits for future allowlist growth.
* **Outcome/reason coherence** is enforced: `OK` ⇔ `success`;
  `PERMISSION_DENIED` is a denial reason, and the three uncertainty codes
  (`AWAITING_RESULT`, `DATABASE_OUTCOME_UNKNOWN`, `PERSISTENCE_UNCONFIRMED`)
  are recorded with `outcome="uncertain"` by the service layer. The schema
  itself enforces only the `OK`/`success` equivalence.
* **Correlation rules:** `auth.login`, `auth.logout` and `authz.denied` never
  carry `correlation_id`; a mutation record without one must be the intent
  record (`reason_code=AWAITING_RESULT`).
* **`segment_id` is `YYYY-MM-NNN` and is validated for format only, not
  coupled to the record's timestamp month.** The prefix is the segment's
  allocation month; event time is an event fact. Demanding equality would make
  every append fail in the window between a calendar month rollover and the
  operator's rotation (and after crash recovery), which the design does not
  permit.
* **The constructor validates `record_hash` format but does not recompute it.**
  Digest consistency is a verification property (`verify_record_hash`,
  `verify_chain`) so a tampered record can still be read and reported instead
  of making verification fail to load its own evidence. `AuditEvent.create`
  always computes the digest.
* **The 8 KiB record bound and the 1 KiB/16-key metadata bounds are enforced at
  construction** on canonical bytes. Because the current allowlist can only
  reach roughly 2 KiB, the bounds are defensive: tests exercise them by
  lowering the constants/allowlist, and they guard future field growth.
* **Hash input** is the canonical body including `previous_hash` and excluding
  `record_hash`; `compute_record_hash` accepts a body that omits
  `record_hash` entirely, which is the form the writer will hash.

### 15.3 Chain verification contract

`verify_chain(records, *, expected_previous_hash=GENESIS_PREVIOUS_HASH,
 expected_next_sequence=1)` accepts `AuditEvent` values or parsed mappings and
checks, per record: schema validity, predecessor link, global sequence,
segment-local sequence (1 at each segment start, then +1), new and ascending
segment ids (no reopening), and the recomputed digest. It returns a
`ChainVerification` summary (`record_count`, first/last global sequence, last
`record_hash`, segment ids). An empty input is valid and returns the zero
summary — an empty journal is a legitimate state, not an error.

The two keyword parameters are the P5.5.7 extension seam for anchor
verification; their defaults describe a full chain from genesis. Nothing is
written, repaired or mutated: mappings are parsed into new immutable values.

### 15.4 Typed errors

All inherit `AuditError` (a `ValueError`) and carry optional `position` /
`sequence` attributes only: `AuditSchemaError`, `AuditTimestampError`,
`AuditMetadataError`, `AuditHashFormatError`, `AuditCanonicalizationError`,
`AuditHashMismatchError`, `AuditChainError`,
`AuditPreviousHashMismatchError`, `AuditSequenceError`, `AuditSegmentError`.
Messages name the field, rule, position or sequence — never a record value,
metadata content, identifier or digest.

### 15.5 Verification

172 focused tests in `tests/test_audit_schema.py` cover schema, vocabulary,
canonicalization, hashing (including a fixed known-answer digest), chain
verification, same-month multi-segment chains, segment-identity rules and the
tamper matrix. Nothing in P5.5.2 writes a file, so
filesystem durability, concurrency and crash behaviour remain unimplemented
and untested (P5.5.3).

## 16. Segment identity — approved `YYYY-MM-NNN` correction (applied in P5.5.2)

This section records the P5.5.2 segment-identity review and the owner-approved
correction, which **is applied** in `src/audit_schema.py` and its tests. It had
to be resolved before P5.5.3 because the writer's startup verification and the
rotation crash-recovery rules depend on it.

### 16.1 Finding: the month-only schema could not represent two rotations in one month

Before the correction, `src/audit_schema.py` accepted only
`^\d{4}-(0[1-9]|1[0-2])$` for `segment_id` (§2), and `verify_chain` (a)
rejected any segment id that appeared earlier in the chain — "segment ids must
not repeat; a sealed segment cannot be reopened" — and (b) required each new
segment id to be lexicographically greater than its predecessor. Together these
made a second segment in the same calendar month both unrepresentable and
unverifiable:

1. An operator seals `2026-11` and creates the next active segment. The only
   schema-valid identifier for November is `2026-11`, so the new segment
   repeats the sealed id.
2. On the first append to the new segment, `verify_chain` sees a repeated id and
   raises `AuditSegmentError`. Under P5.5.3 that is not a warning: the writer
   verifies the whole available chain at startup and refuses to become `ready`,
   so **all audited mutations return `503 AUDIT_UNAVAILABLE`** (restricted
   mode) until an operator intervenes. A legitimate, documented operator action
   (incident response, pre-maintenance seal, size pressure) thus causes an
   audit-availability outage and a false integrity alarm.
3. The rotation crash table (§9.4) has the same problem at two stages: "after
   rename, before manifest entry" (register an existing archive) and "after
   manifest entry, before new active file" (create a replacement segment). Both
   create or register a segment whose id must be distinct from every sealed
   segment — which a month-only id cannot express when the crash and the
   rotation fall in the same month.
4. Re-running a failed rotation is meant to be safe; with month-only ids a
   retry after a partial seal cannot allocate a fresh, distinct id.

This is a genuine correctness defect in the schema's segment model, not a style
issue: it makes an approved operational capability (operator-controlled
rotation, "monthly target cadence") impossible to perform more than once per
month and turns the second attempt into a fail-closed outage.

### 16.2 Why the month-only rule seemed sufficient, and what it actually proves

`YYYY-MM` was chosen so a human can see which month a segment covers, and the
lexical comparison was a cheap sanity check. But "monthly" is a **cadence
target**, not a uniqueness guarantee, and rotation timing is operator-controlled
rather than clock-driven. Lexical month ordering also proves nothing about
actual rotation order: it is implied today only because the identifier *is* the
month. The chain already proves order cryptographically and numerically — the
predecessor `record_hash` link, the global `sequence` continuation and the
segment-local restart at 1 — so the label check adds no integrity, only the
false-negative above.

There is no data to migrate: no journal, segment or manifest exists yet
(P5.5.3 is unimplemented). Correcting the format now is free; after the writer
ships it would require coordinated archive/manifest handling.

### 16.3 Approved identifier: `YYYY-MM-NNN`

`segment_id = <allocation month YYYY-MM>-<3-digit ordinal NNN>` (e.g.
`2026-11-001`, `2026-11-002`, `2026-12-001`):

* `YYYY-MM` is the UTC month in which the segment was **allocated** (its first
  active-file creation), not a claim about every record's timestamp (§16.5).
* `NNN` is the allocation ordinal within that month, `001`–`999`, starting at
  `001`. Any number of rotations in a month is representable; the format has
  room for 999 and the bound is validated (no `000`, no overflow).
* **Uniqueness is global** across all segments, current and archived, and is
  recorded in the manifest (`segment_sealed` is unique per `segment_id`, §9.2).
* Allocation is deterministic and operator-independent of the clock date:
  * normal rotation: next ordinal for the allocation month, where the month is
    the current UTC month at rotation time;
  * empty active file after a crash: the id is derived from the sealed
    predecessor — same allocation month as the sealed segment, ordinal + 1 — so
    repeated restarts compute the same id and two rotations in one month stay
    distinct even if the first append happens later;
  * registering an archive produced by an interrupted rotation: the id is read
    from the archive's own first record (all records in a segment share it), not
    re-allocated, and the seal entry is appended with that id;
  * after `999`, the rotation tool refuses and requires an operator decision —
    it never silently reuses or renames.
* Rationale for keeping a month prefix while making it an allocation label: it
  preserves operator readability and rough sortability, it is deterministic
  (unlike a random suffix, which makes a retried rotation able to produce two
  ids for one intended seal), and it needs no new dependency (unlike a ULID).
  Ordering is never taken from the string.

Alternatives considered:

| Option | Failure case |
|---|---|
| Keep `YYYY-MM` | The defect above: second rotation per month impossible; fail-closed outage |
| Opaque UUIDv4 | Unique, but no operator-readable link to when the segment was opened and no deterministic retry/recovery; ordering rests entirely on links/manifest |
| `YYYY-MM-<random 8 hex>` | Unique without bookkeeping, but a retried rotation can allocate a second id for the same intended seal, and ids do not sort or reveal missing allocations |
| `YYYY-MM-NNN` (recommended) | Requires the rotation tool to read the manifest (already required to append seals) and caps a month at 999 segments (hit only by pathological rotation; explicit refusal) |

This design is approved and applied. An opaque identifier was considered and
rejected for the operator-readability and deterministic-retry reasons above;
if one were ever adopted, §16.4–§16.9 would still apply, with only the format
rule and allocation derivation changing.

### 16.4 Verification and ordering after the change

* **Remove** the lexicographic `segment_id` ordering rule from `verify_chain`.
* **Keep** the "an id never repeats" rule: an id identifies exactly one
  segment, so a re-appearance means a spliced or duplicated chain. This is
  independent of the label format and remains a real integrity check.
* **Keep** predecessor-link continuity, global sequence `+1`, segment-local
  restart at 1, and the requirement that the first record of a segment has
  `segment_sequence == 1`.
* **Order proof** is therefore: hash linkage (cryptographic), global sequence
  (numeric), manifest seal order and anchors (P5.5.7). A verifier note may report
  the allocation months for human context, but never as a pass/fail condition.
* The future manifest cross-check (P5.5.7) becomes the authority for seal order
  and for continuity across archived/missing segments; the event chain
  must not depend on how labels sort.

### 16.5 Timestamp-to-segment policy

**Event timestamps must not be required to match the segment's calendar
period.** The schema validates timestamp form and precision only; the writer
and verifier must not reject a record because `timestamp[:7] != segment_id[:7]`.

Reasons: rotation is operator-controlled and may lag or lead the calendar; the
active segment legitimately receives records after a UTC month rollover until
the operator rotates; crash recovery may resume an older segment after the
month changes; and a clock seam or restore can move event time independently of
segment allocation. Month equality would convert each of these benign states
into a fail-closed mutation outage or a false integrity failure.

What is required instead:

* `timestamp` is the authoritative event time (fixed UTC microsecond form);
  retention and reporting use it, never `segment_id`.
* The writer requires non-decreasing timestamps within the active segment
  (clock discipline; backwards time is an operational anomaly, not silently
  reordered history).
* The manifest seal entry may record first/last timestamps for operators; that
  is descriptive metadata, not an integrity gate.
* A verifier may print the allocation month and the observed timestamp range as
  information, and must not fail a run on a mismatch.

### 16.6 Implementation impact (applied)

The change is confined to P5.5.2's pure layer:

* `src/audit_schema.py`: `_SEGMENT_PATTERN` is
  `^([0-9]{4})-(0[1-9]|1[0-2])-([0-9]{3})$` with `001`–`999` (`000` rejected
  explicitly); the error message names the format; the
  `record.segment_id <= previous.segment_id` branch was removed from
  `verify_chain` (the repeated-id branch remains). No other field, hash,
  canonicalization or metadata rule changed; `segment_id` is hashed as before.
* `docs/AUDIT_JOURNAL_DESIGN.md` §2/§4: replace the `YYYY-MM` rule and the
  lexical-order sentence; §9.3/§9.4: state the allocation rule for new and
  recovered segments.
* No writer, manifest, CLI or route change is part of this: P5.5.3 consumes the
  corrected format later.

### 16.7 P5.5.4 enforcement matrix (action / outcome / reason)

The schema deliberately enforces only structural coherence (`OK` ⇔ `success`,
standalone events never correlate, a mutation record without correlation is the
intent). The per-action matrix below is **P5.5.4's responsibility**; it must
refuse any combination not listed, before writing, so an impossible event can
never be constructed by a route.

| Action | Intent | Allowed result (outcome / reason) | Explicitly forbidden |
|---|---|---|---|
| `employee.create` | `uncertain` / `AWAITING_RESULT` | `success`/`OK`; `error`/`EMPLOYEE_EXISTS`, `EMPLOYEE_INVALID`, `VALIDATION_FAILED`, `DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`; `uncertain`/`DATABASE_OUTCOME_UNKNOWN` | `denied`, `PERMISSION_DENIED`, `EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INACTIVE`, attendance-only and auth-only codes |
| `employee.update` | same | `success`/`OK`; `error`/`EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INVALID`, `VALIDATION_FAILED`, `DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`; `uncertain`/`DATABASE_OUTCOME_UNKNOWN` | `denied`, `EMPLOYEE_EXISTS`, `EMPLOYEE_INACTIVE`, attendance-only and auth-only codes |
| `employee.deactivate` | same | `success`/`OK`; `error`/`EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INACTIVE`, `VALIDATION_FAILED`, `DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`; `uncertain`/`DATABASE_OUTCOME_UNKNOWN` | `denied`, `EMPLOYEE_EXISTS`, `EMPLOYEE_INVALID`, attendance-only and auth-only codes |
| `attendance.checkin` | same | `success`/`OK`; `error`/`EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INACTIVE`, `OPEN_SESSION_EXISTS`, `CHECKIN_COOLDOWN`, `VALIDATION_FAILED`, `DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`; `uncertain`/`DATABASE_OUTCOME_UNKNOWN`, `PERSISTENCE_UNCONFIRMED` | `denied`; `PERSISTENCE_UNCONFIRMED` with any other outcome; `EMPLOYEE_EXISTS`, `EMPLOYEE_INVALID`, auth-only codes |
| `attendance.checkout` | same | `success`/`OK`; `error`/`EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INACTIVE`, `NO_OPEN_SESSION`, `CHECKOUT_COOLDOWN`, `VALIDATION_FAILED`, `DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`; `uncertain`/`DATABASE_OUTCOME_UNKNOWN`, `PERSISTENCE_UNCONFIRMED` | `denied`; `PERSISTENCE_UNCONFIRMED` with any other outcome; `EMPLOYEE_EXISTS`, `EMPLOYEE_INVALID`, auth-only codes |
| `auth.login` | none | `success`/`OK`; `denied`/`INVALID_CREDENTIALS`, `ACCOUNT_INACTIVE`, `RATE_LIMITED`; `error`/`DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`; `uncertain`/`DATABASE_OUTCOME_UNKNOWN` (session-persistence ambiguity) | `AWAITING_RESULT`, any `correlation_id`, `PERMISSION_DENIED`, employee/attendance codes, `SESSION_*` |
| `auth.logout` | none | `success`/`OK` (idempotent 204); `error`/`SESSION_INVALID`, `DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`; `uncertain`/`DATABASE_OUTCOME_UNKNOWN` | `AWAITING_RESULT`, any `correlation_id`, `denied`/`PERMISSION_DENIED`, employee/attendance/login codes |
| `authz.denied` | none | `denied`/`PERMISSION_DENIED` only | every other reason; every other outcome; any `correlation_id`; a null actor |

Cross-cutting rules P5.5.4 must also enforce:

* `outcome=denied` only for `auth.login` and `authz.denied`; mutation refusals
  are `error`, never `denied` (a mutation is not attempted when RBAC denies it —
  that is an `authz.denied` event).
* `AWAITING_RESULT` only as the intent of the five mutation actions, always with
  `outcome=uncertain` and no `correlation_id`.
* `DATABASE_OUTCOME_UNKNOWN` always `uncertain` (decision 7); never `success`,
  `denied` or `error`.
* `PERSISTENCE_UNCONFIRMED` only for `attendance.checkin` and
  `attendance.checkout`, and always `uncertain`.
* `OK` only with `success` (also schema-enforced); `PERMISSION_DENIED` only for
  `authz.denied`; `EMPLOYEE_*` only for the three employee actions and attendance
  actions; `OPEN_SESSION_EXISTS`/`CHECKIN_COOLDOWN` only check-in;
  `NO_OPEN_SESSION`/`CHECKOUT_COOLDOWN` only checkout;
  `INVALID_CREDENTIALS`/`ACCOUNT_INACTIVE`/`RATE_LIMITED` only login;
  `SESSION_ABSENT`/`SESSION_INVALID` only logout.
* `JOURNAL_CORRUPT` is **not emitted** by P5.5.4/P5.5.5: a corrupt journal is a
  fail-closed state reported through logs and restricted mode, not an event
  written into the journal it describes. It stays reserved for a possible
  `source=system` event in a future, separately approved design.
* `actor_user_id`/`actor_role` are set for every authenticated event;
  `authz.denied` always has an actor; null actors occur only for pre-session
  `auth.login`/`auth.logout`.
* A logout request with no session cookie produces **no** audit event (204
  unchanged, nothing happened); a cookie that resolves to no valid session is
  `auth.logout`/`error`/`SESSION_INVALID` (best-effort).
* Target types: `employee` + id for the three employee actions and attendance
  actions; check-in/check-out may add `journal_event_id` metadata when known;
  `account` + user id
  on successful login, `account` + `null` on every login failure (decision 1);
  `account` + user id for an authenticated logout, `null`/`null` for a
  pre-session logout; `null`/`null` plus `endpoint`/`method`/`http_status=403`
  metadata for `authz.denied` (decision 3).
* Result records always carry `correlation_id` = the intent's `audit_id`;
  a result is never written without its intent.

### 16.8 Tests after the correction

The suite is now 172 tests (159 before): fixtures use `YYYY-MM-NNN`, and the
old ascending-lexical test was replaced. Updated: `make_event`/`build_chain`
fixtures (`2026-11` → `2026-11-001`), `test_invalid_segment_id_is_rejected`
(10 invalid forms including month-only, `0000`, `1000`, `00a`),
`test_empty_chain_is_valid_and_explicit`, `test_valid_single_record_chain` and
`test_valid_chain_spanning_two_segments`. The known-answer digest was
recomputed for the new fixture segment id.

Tests added:

1. `test_two_segments_allocated_in_the_same_month` — `2026-11-001` then
   `2026-11-002` verifies; boundary links to the predecessor hash and
   `segment_sequence` restarts at 1.
2. `test_same_month_segment_boundary_links_to_predecessor_hash`.
3. `test_repeated_segment_id_is_rejected_even_when_hashes_and_sequences_are_valid`.
4. `test_zero_ordinal_is_rejected`, `test_four_digit_ordinal_is_rejected`,
   `test_maximum_ordinal_is_accepted` (`999`, `2026-01-001`).
5. `test_month_only_segment_id_is_rejected`.
6. `test_non_lexically_ordered_segment_labels_are_accepted` (order from links
   and sequences, not the string).
7. `test_timestamp_month_may_differ_from_segment_allocation_month`.
8. `test_segment_local_sequence_restarts_at_one_at_a_new_segment`.

Manifest/rotation-side tests remain P5.5.7, not this layer.

## 17. P5.5.3 writer implementation notes

**Status: implemented in `src/audit_writer.py`, covered by
`tests/test_audit_writer.py` (66 tests), awaiting independent review.** No
manifest, archive, rotation, verifier CLI, HTTP integration or restricted-mode
wiring exists; P5.5.4 was not started.

### 17.1 Public API and responsibilities

* `AuditJournalWriter(journal_path=None, *, clock=utc_now)` — construction
  performs initialization/verification and returns a `READY` writer, or raises
  a typed error and returns nothing. The default path is
  `PROJECT_ROOT/data/audit/audit.jsonl`; tests inject a temporary path.
* `append(*, action, outcome, reason_code, source, actor_user_id=None,
  actor_role=None, target_type=None, target_id=None, correlation_id=None,
  request_id=None, metadata=None, timestamp=None, audit_id=None) ->
  AuditEvent` — the writer owns `sequence`, `segment_id`, `segment_sequence`
  and `previous_hash`; the caller supplies the event's meaning. `timestamp`
  defaults to the injected clock and `audit_id` to a fresh UUIDv4.
* Read-only properties: `state`, `is_ready`, `journal_path`,
  `last_sequence`, `last_record_hash`, `active_segment_id`.
* `WriterState`: `NOT_INITIALIZED`, `READY`, `POISONED`, `UNAVAILABLE`. A
  construction failure is reported by the raised typed error
  (`UNAVAILABLE`/`CORRUPT`/`INTEGRITY`/`CONTENDED`) and never yields a writer;
  an instance that becomes ambiguous is `POISONED` and terminal.
* Typed errors (all `AuditJournalError`): `AuditJournalUnavailableError`,
  `AuditJournalCorruptError` (`line`), `AuditJournalIntegrityError`
  (`position`, `sequence`), `AuditJournalPoisonedError`,
  `AuditJournalContendedError`. Messages are fixed and sanitized: no path, no
  OS error text, no record contents, identifiers or digests.

### 17.2 Initialization (as implemented)

* A **missing** journal is created (empty) only when the audit directory holds
  no `manifest.jsonl` and no non-empty `archive/`. Historical evidence without
  an active journal raises `AuditJournalIntegrityError`; a new genesis chain is
  never started over existing history.
* A **present** journal is always verified (§17.3). If a manifest or archived
  segments are present, the writer refuses (`AuditJournalIntegrityError`)
  because P5.5.3 cannot verify them — fail closed rather than claim a
  verification it did not perform. This is an explicit interim limitation;
  P5.5.7 adds manifest/archive verification.
* `data/audit/` itself is created when absent. A directory path that is a file,
  a journal path that is a directory, or a permission/creation failure raise
  `AuditJournalUnavailableError`.
* The journal file is created at construction; the design's manifest creation
  is P5.5.7 and is not performed here.
* No truncation, replacement or repair ever occurs.

### 17.3 Startup verification

Under the OS journal lock the writer reads the active journal, then:

1. rejects a non-empty file without a final newline as a torn tail
   (`AuditJournalCorruptError`, line = fragment line);
2. decodes UTF-8 and rejects malformed JSON, empty lines and schema-invalid
   records (`AuditJournalCorruptError` with the 1-based line);
3. verifies the complete chain with `verify_chain`: genesis, predecessor links,
   global and segment-local sequences, unique `YYYY-MM-NNN` segment ids and
   every record digest (`AuditJournalIntegrityError` with position/sequence);
4. rejects duplicate `audit_id` values and non-monotonic timestamps
   (historical invariant, `AuditJournalIntegrityError`);
5. establishes the next global sequence, previous hash, active segment id,
   next segment-local position, last timestamp, the known `audit_id` set, and
   the expected file size/inode for stale-writer detection.

An empty existing journal is a valid empty chain (schema §15.3): the next
append is the genesis record in a segment allocated as
`<current UTC month>-001`. A zero-length file that was truncated loses its
history indistinguishably from a fresh journal; that is the documented
tamper-evidence limit, not a repair path.

### 17.4 Append and durability

Steps, all under the process lock: require `READY`; resolve and validate the
timestamp (fixed UTC form, non-decreasing within the active segment); resolve
the event/segment/sequence/previous hash and reject a duplicate `audit_id`;
build and validate the `AuditEvent`; serialize with
`canonical_json_bytes(event.as_body()) + b"\n"`; open the journal for append;
take the OS lock; confirm the file size and inode still match verification;
`write` → `flush` → `os.fsync`; re-check the size; only then advance in-memory
sequence/hash/segment/timestamp/id state and release the lock.

A successful return is the durability boundary. A short write, a write/flush/
`fsync` exception, or a size change during the append poisons the instance and
raises `AuditJournalUnavailableError` or `AuditJournalContendedError`; there is
no retry, truncation, rollback or compensating write.

### 17.5 Locking model

* One module-level `threading.Lock` serializes append steps for every instance
  in the process (matching the design's single process-local lock).
* A non-blocking OS advisory lock is taken on byte 0 of the journal for the
  duration of each append, and briefly while reading during startup verification
  (`msvcrt.locking` on Windows, `fcntl.flock` on POSIX). Contention raises
  `AuditJournalContendedError` and never blocks or retries.
* This is **not** multi-process support: a second process is detected rather
  than coordinated. A second writer instance that appends after another has
  changed the file is poisoned by the size/inode check, so two writers can
  never both append the same sequence. Recovery is a restart with full
  verification.
* Locks are released in `finally` on success and on every failure path; if the
  handle closes or the process exits, the OS releases the lock.

### 17.6 Poisoning and recovery

Poisoning triggers: short write, write/flush/`fsync` exception, a failed size
confirmation after `fsync`, a file-size change since verification, or a journal
replacement (inode change). A poisoned writer refuses every later append with
`AuditJournalPoisonedError` before touching the file and is never cleared
automatically.

Recovery: stop the writing process, inspect with the read-only verifier
(P5.5.6), resolve the tail by operator procedure (P5.5.7 runbook), then start a
fresh writer, which performs full verification again. If the ambiguous append
actually became durable, the fresh writer sees the record; if it is torn, the
fresh writer refuses. Neither case is silently "fixed".

### 17.7 Failure semantics

| Failure | Error | Writer state | Journal |
|---|---|---|---|
| Cannot open for append (no write attempted) | `Unavailable` | `READY` | unchanged |
| Lock contention | `Contended` | `READY` | unchanged |
| File size/inode changed since verification | `Contended` | `POISONED` | untouched |
| Write/flush/`fsync` exception after writing may have begun | `Unavailable` | `POISONED` | may contain a partial/full line; never repaired |
| Short write | `Unavailable` | `POISONED` | partial line; never repaired |
| Invalid input (schema, timestamp order, duplicate id) | `AuditSchemaError`/`AuditTimestampError` | `READY` | unchanged |
| Append on a poisoned writer | `Poisoned` | `POISONED` | unchanged |
| Startup defect | `Corrupt`/`Integrity`/`Unavailable`/`Contended` | no writer | unchanged |

### 17.8 Identity, segment and timestamp rules

* The writer never rotates: it continues the verified segment
  (`segment_sequence + 1`) even after a calendar-month change; only a fresh or
  empty journal allocates `<allocation month>-001`.
* No timestamp-to-segment month comparison is performed.
* Timestamps must be non-decreasing within the active segment (equal allowed);
  a backwards timestamp is rejected before any write.
* A caller-supplied `audit_id` must not already exist in the verified journal;
  duplicates are rejected before any write. The set is held in memory for the
  life of the writer (single segment; no rotation in P5.5.3).

### 17.9 Verification

`tests/test_audit_writer.py`: 66 passing tests covering initialization
(empty/missing/existing, artifact refusal, permission and path failures, empty
file), startup verification (valid single/multi/cross-segment chains, bad JSON,
schema, digests, links, sequences, segment ids, torn tail, duplicate ids,
timestamp regression), append (first/subsequent, canonical line, one newline
per record, sequence/link/segment progression, reload), failure and poisoning
(injected open/write/short-write/flush/fsync failures, no retry, no rollback,
permanent poisoning, re-verification), locking (contention, release after
success and failure) and concurrency (8 threads x 5 appends, two writers, no
duplicate sequences). Tests use temporary directories and never the real
`data/audit` path.

Not tested here: crash-at-power-loss durability, real multi-process
coordination, filesystem-full behaviour on a real full disk, and directory
`fsync` (not claimed). Manifest/archive verification is P5.5.7.

### 17.10 Deferred

Manifest creation and verification, segment sealing, archives, operator
rotation, retention deletion, the read-only verifier CLI, intent/result and
best-effort event integration, the action/reason/outcome matrix, HTTP error
mapping, restricted-mode wiring and every frontend/user-administration item.

### 17.11 Review corrections (round 1)

Three corrections were applied to the P5.5.3 implementation; the public API and
all previously approved behaviour are unchanged.

1. **Every ambiguous persistence exception poisons.** A short write, any
   `OSError` from write/flush/`fsync`, and now **any unexpected non-OS
   exception** from those steps (plus a failed post-`fsync` confirmation)
   permanently poison the writer. Messages stay fixed and sanitized, so
   injected or OS text never reaches the caller. Pre-write failures (open,
   lock, pre-write stat) remain sanitized and do **not** poison, because no
   byte could have changed; the writer stays usable.
2. **Path identity is verified.** Before writing and again after `fsync` the
   writer re-stats the journal path and requires it to name the opened handle's
   file (device/inode and size where the platform exposes them). A replacement,
   disappearance or concurrent growth is refused and poisons the instance; the
   in-memory sequence/hash/segment/timestamp state is not advanced. On
   platforms where `st_ino` is 0 the check falls back to size equality and no
   stronger identity is claimed; this is not a cryptographic or
   filesystem-level guarantee, and the Windows sharing mode may itself block
   replacement while the append handle is open.
3. **Tests** grew to 66 (nine new): partial write then `RuntimeError`, flush
   `RuntimeError`, `fsync` `RuntimeError`, post-`fsync` confirmation
   `RuntimeError`, replacement before append, path replacement after `fsync`,
   pre-write stat failure (`OSError` and `RuntimeError`, no poisoning), no state
   advancement after an ambiguous failure, no later writes from a poisoned
   instance, and lock release on the new paths.

Cross-process locking remains **not** claimed: the OS lock is advisory and
non-blocking, a second process is detected through size/identity/path checks
rather than coordinated, and the tests exercise two in-process writers and
threads, not a separate OS process.

---

## 18. P5.5.4 audit service implementation notes

**Status: implemented in `src/audit_service.py`, covered by
`tests/test_audit_service.py` (40 tests), awaiting independent review.** No HTTP
route, request parsing, database access, business mutation, manifest/rotation,
verifier CLI, restricted-mode wiring or frontend change exists; P5.5.5 was not
started.

### 18.1 Role, boundary and public interface

The service is the only component that turns an application decision into a
record. Every write goes through `AuditJournalWriter.append`, so schema
validation, chain state, `fsync`, locking and poisoning cannot be bypassed, and
the service never touches the JSONL file.

* `AuditService(writer, *, clock=utc_now, audit_id_factory=...)` — the writer is
  injected (never a path); the clock and UUIDv4 factory are seams for tests.
* `AuditActor(user_id, role)` — the two fields the schema accepts.
  `AuditActor.from_principal(principal)` projects only `user_id` and `role`; the
  username and every credential-bearing object are never read.
* `AuditContext(actor, request_id)` — built with `AuditService.context(...)`,
  which validates the request ID as a UUIDv4. Request IDs are server-generated;
  the service accepts no client-supplied value.
* `begin_mutation(action, target_id, context, metadata=None, source=api)` →
  `MutationIntent` (immutable: event, action, target, actor, source; `audit_id`
  property for correlation).
* `record_result(intent, outcome, reason_code, metadata=None)`;
  `record_applied(intent)`; `record_not_applied(intent, reason_code)`;
  `record_unknown(intent, reason_code=DATABASE_OUTCOME_UNKNOWN)`.
* `record_login(...)`, `record_logout(...)`, `record_denied(endpoint, method,
  context, ...)` for the three standalone events.
* `record_best_effort(emit, *, action, request_id=None)` — the wrapper for
  login/logout/denial emission.
* Typed errors: `AuditServiceError` → `AuditPolicyError` (invalid combination,
  before any write), `AuditUnavailableError` (`AUDIT_UNAVAILABLE`),
  `AuditResultUncertainError` (`AUDIT_RESULT_UNCERTAIN`).

### 18.2 Action / outcome / reason policy

§16.7 is implemented exactly, as four independent tables plus cross-cutting
rules, and validated **before** the append: mutation results per action, login
results, logout results, and the single `authz.denied` pair. An intent is only
`uncertain`/`AWAITING_RESULT` with no correlation. `denied` exists only for
`auth.login` and `authz.denied`; `JOURNAL_CORRUPT` is never emitted;
`PERSISTENCE_UNCONFIRMED` is attendance-only (check-in/check-out) and always
`uncertain`;
`DATABASE_OUTCOME_UNKNOWN` is always `uncertain`; `PERMISSION_DENIED` only for
`authz.denied`. Unknown actions, outcomes or reason codes, and the wrong Python
types, are refused rather than coerced.

### 18.3 Actor and target rules

* Mutation records always carry an actor and `employee` + target id.
* `auth.login` success requires the authenticated actor and records `account` +
  the actor's user id. Every login failure is pre-session: the actor must be
  absent and the target is `account` with `target_id=null` (decision 1), so no
  username is retained.
* `auth.logout` success requires the actor and records `account` + user id;
  `SESSION_INVALID` is pre-session (null actor, null target); database/unknown
  failures accept either an authenticated or a pre-session context.
* `authz.denied` requires an actor, keeps the target null and builds its own
  metadata (`endpoint` route template, `method`, `http_status=403`).

### 18.4 Metadata

Callers may supply only keys from the approved allowlist, with `str`/`int`/
`bool` values; unknown keys (including `password`, `session_token`, `cookie`,
`username`, `face_embedding`, `request_body`) are refused with
`AuditPolicyError` before writing. Count, per-key and serialized-size bounds are
re-enforced by `audit_schema`. `authz.denied` metadata is not caller-supplied,
and endpoints containing `?` or `#`, non-uppercase methods and non-`/`-prefixed
templates are refused. The service cannot verify that a route passed a template
rather than a concrete path; that remains a P5.5.5 route obligation.

### 18.5 Intent / result and uncertainty semantics

* `begin_mutation` writes the intent durably before returning. If it raises
  `AuditUnavailableError`, the caller must not execute the mutation.
* `MutationIntent` is single-use and accepted only by the service instance that
  issued it, so a result cannot be written without its intent, and a second
  result for the same intent is refused. A result always carries
  `correlation_id = intent.audit_id`, the intent's action, actor, target, source
  and request ID.
* Applied → `success`/`OK`; not applied → `error` + the matching reason; unknown
  → `uncertain`/`DATABASE_OUTCOME_UNKNOWN` (or `PERSISTENCE_UNCONFIRMED` for
  attendance check-in/check-out). The three states are never conflated, and an
  unknown result is
  never reported as success or failure.
* Result-write failure after an applied or unknown mutation raises
  `AuditResultUncertainError` (`AUDIT_RESULT_UNCERTAIN`): the mutation may have
  applied, no result exists, nothing is retried and no compensating write is
  made. A result-write failure after a **confirmed-not-applied** mutation is
  logged (sanitized warning) and returns `None`, so the caller's original
  business error stands (design §10 step 6).

### 18.6 Error semantics and logging

`AuditUnavailableError` and `AuditResultUncertainError` carry the exact approved
fixed messages and the stable codes `AUDIT_UNAVAILABLE` /
`AUDIT_RESULT_UNCERTAIN`; HTTP status mapping is P5.5.5. Messages never contain
a path, OS text, record contents, identifiers or writer exception text — the
writer error class is kept only as a `writer_error` attribute for log
classification. `record_best_effort` swallows writer failures after one
`WARNING` line containing the action, request ID and writer error class, never
event contents or metadata values, and never changes the caller's response.

### 18.7 Verification and limitations

`tests/test_audit_service.py`: 40 offline tests in temporary directories —
actor/request-ID projection and validation; intent construction and rejection
of standalone actions, missing actors and invalid targets; every
`(outcome, reason)` pair for all five mutation actions plus login and logout
(320 + 80 + 80 combinations) against the approved tables; applied,
not-applied and unknown results; correlation and one-result-per-intent; metadata
allowlist, types and bounds; login-failure username omission; denied metadata;
login/logout target rules; writer-unavailable, poisoned and ambiguous-write
mapping; sanitized messages and logs; and a final `verify_chain` over the
journal.

Limitations: the issued-intent registry is process-local in-memory (a restart
loses it, matching the single-writer model); result-write failures reserve the
intent's result slot so an ambiguous append can never be retried; the service
does not map HTTP responses, generate request IDs from a request object, or
integrate with routes (P5.5.5); metadata `endpoint` templates are trusted from
the caller; no PostgreSQL, browser, camera or production validation is claimed.

---

## 19. P5.5.5 route integration and restricted-mode notes

**Status: implemented in `src/api_audit.py`, `src/api.py`, `src/api_login.py`,
`src/api_logout.py` and `src/authz.py`; covered by `tests/test_api_audit.py`
(40 tests); awaiting independent review.** No manifest, archive, rotation,
retention tooling, verifier CLI, audit read API, user administration,
database-table change or frontend work is included. P5.5.6 was not started.

### 19.1 Application-scoped subsystem

* `AuditSubsystem` owns exactly one lazily-built `AuditJournalWriter` and one
  `AuditService` per application instance; no route sees the writer or the
  journal path, and no route writes the JSONL file.
* Production composition: `create_app(settings)` with no offline service seams
  (exactly `run_server` → `build_server_config`) installs
  `AuditSubsystem(builder=production_audit_builder(settings))`, whose writer
  uses `<settings.data_dir>/audit/audit.jsonl`. `create_app` may also be given
  an explicit `audit_subsystem`/`audit_builder` (the P5.5.5 tests do this).
* Offline endpoint tests that inject their own employee/attendance/login/
  session/principal services and no subsystem keep their historical
  composition (`app.state.audit_subsystem` is `None`); they are test
  compositions, not a production "audit off" switch.
* Initialization is lazy (the API performs no filesystem work at import or app
  construction). The first audited operation — a mandatory mutation, a login,
  a logout or a denial — performs the writer's full verification. On any
  `AuditJournalError` (unavailable, corrupt, integrity, contended) the
  subsystem becomes permanently `restricted` for that process: one sanitized
  `CRITICAL` log records the error class, no append is attempted, and nothing
  is created, repaired, truncated or replaced.

### 19.2 Restricted-mode behaviour

* The five audited mutations answer the exact `503` envelope
  `AUDIT_UNAVAILABLE` ("The operation was not attempted because it could not be
  audited.") **before** the business service, repository or attendance journal
  is touched.
* `GET /health` stays anonymous and returns only `{"status": "ok"}`; reads,
  login, logout and `/auth/me` keep their existing behaviour. Login/logout/
  denial audit failures are best-effort and never change a response.
* The subsystem state is server-internal and never reported as application
  liveness or audit readiness.

### 19.3 Request IDs and context

The existing `RequestIDMiddleware` remains the only source: a server-generated
UUIDv4 stored in `request.state`, echoed as `X-Request-ID`; a client-supplied
header is ignored. Routes build `AuditContext` via `AuditService.context(...)`
with the already-validated `AuthenticatedPrincipal`, so the actor is `user_id` +
`role` only — no username, password, cookie or token reaches an event.

### 19.4 Mandatory mutation ordering

`POST /employees`, `PATCH /employees/{id}`, `POST /employees/{id}/deactivate`,
`POST /attendance/{id}/check-in` and `POST /attendance/{id}/checkout` follow:
authenticate/RBAC → target sanity → `begin_mutation` (durable intent) → existing
business call → classified result.

* Success → `record_applied` (`success`/`OK`), response unchanged.
* Confirmed not applied → `record_not_applied` with the matching reason:
  validation (`EMPLOYEE_INVALID`/`VALIDATION_FAILED`), business refusal
  (`EMPLOYEE_EXISTS`, `EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INACTIVE`,
  `OPEN_SESSION_EXISTS`, `CHECKIN_COOLDOWN`, `NO_OPEN_SESSION`,
  `CHECKOUT_COOLDOWN`), `DatabaseUnavailableError`
  (`DATABASE_UNAVAILABLE`: the connection could not be opened) or a corrupt
  attendance journal (`DATABASE_UNAVAILABLE`); attendance input rejection is
  `VALIDATION_FAILED`; attendance persistence uncertainty is
  `PERSISTENCE_UNCONFIRMED`.
* Unknown → `record_unknown` with `DATABASE_OUTCOME_UNKNOWN` (or
  `PERSISTENCE_UNCONFIRMED` for attendance check-in/checkout); a driver exception
  is never assumed
  to mean rollback. A database-shaped unknown answers `503 DATABASE_UNAVAILABLE`
  with "The operation's outcome could not be confirmed; it may or may not have
  been applied."; a non-database programming error is recorded as unknown and
  re-raised to the existing 500 handler.
* Intent failure → `AuditUnavailableError`, no business call, 503
  `AUDIT_UNAVAILABLE`. The same refusal applies when the target exceeds the
  journal's 256-character schema limit. An empty target is different: no
  mutation can be applied with it and the business layer rejects it, so no
  intent is written and the existing validation path (422) answers. Result
  failure after applied/unknown → `AuditResultUncertainError`, 503
  `AUDIT_RESULT_UNCERTAIN`, no retry and no compensating write. Result failure
  after confirmed-not-applied is logged and swallowed by the service, so the
  original business error stands.
* A non-database programming error is recorded as `uncertain` with the actual
  final `http_status=500` before it is re-raised; only a database-shaped
  unknown uses `http_status=503`.
* Result metadata is limited to the route template (`endpoint`), uppercase
  `method`, `http_status` and, for checkout success, `journal_event_id`.

### 19.5 Best-effort authentication and authorization events

* Login: success records the authenticated actor and `account` + user id;
  failure records a null actor with `account` + `target_id=null` (no username),
  `denied`/`INVALID_CREDENTIALS`, `denied`/`RATE_LIMITED`,
  `error`/`DATABASE_UNAVAILABLE` or `error`/`INTERNAL_ERROR`. Unknown account,
  wrong password and inactive account are deliberately indistinguishable in the
  existing API, so all three are audited as `INVALID_CREDENTIALS`
  (`ACCOUNT_INACTIVE` is therefore never emitted by this integration).
* Logout: no cookie → no event; a live session → `success`/`OK` with the actor
  and account target; a token that resolves to no valid session →
  `error`/`SESSION_INVALID` with a null actor and null target; database/internal
  failures keep their existing 503/500 and are audited best-effort. The
  principal lookup used for the event never changes the logout response.
* Authorization denial: emitted once from the centralized `PermissionDenied`
  handler using the matched FastAPI route template (`request.scope["route"]`),
  the uppercase method and `http_status=403`; without a matched template the
  event is skipped rather than recording the raw path. Successful authorization
  emits nothing.

### 19.6 HTTP mapping and sanitization

`AuditUnavailableError` → `503` `AUDIT_UNAVAILABLE` and
`AuditResultUncertainError` → `503` `AUDIT_RESULT_UNCERTAIN`, both with the exact
approved messages, registered as central exception handlers in
`src/api.py`. They reuse the existing `{"error": {"code", "message"}}`
envelope and never expose a path, OS text, stack trace, record, hash or
identifier. Existing 400/401/403/404/409/422/429/500/503 business mappings are
unchanged.

### 19.7 Verification and limitations

`tests/test_api_audit.py`: 40 offline tests over temporary directories and
injected services — request-ID generation/ignoring, intent-before-business
ordering, correlated success/error/uncertain results, applied/not-applied result
failures, checkout mappings, restricted mode for every mutation, reads/health
availability, corrupt-journal refusal without repair, login/logout/denial
events and their failure isolation, exact audit envelopes, and a scan proving
no username, password, token or biometric material reaches the journal.

Limitations: audit initialization is lazy (there is no startup hook in this
application), so restricted mode is first observed on the first audited
operation and logged then; the `audit_subsystem` is process-local like the
writer; login `ACCOUNT_INACTIVE` cannot be distinguished from invalid
credentials without changing the security contract, so it is not emitted; the
denial event depends on a matched route template; no PostgreSQL, browser,
camera, deployment or production validation is claimed.
