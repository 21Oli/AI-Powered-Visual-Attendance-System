"""PostgreSQL backup CLI foundation (P8.6 Task 06A — stage A1a, level L1).

Scope of this file: **offline synthetic-only development.** It contains the
argument parser, the destination-path validation, the sanitized-output
helpers, the manifest object, the exit-code table and the CLI entry point of
the future ``pg_dump``-based backup tool. It contains **no** backup execution:
no database connection, no subprocess, no credential source, no artifact.

The design contract is
``docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md``:

* §7.1 arguments — ``--destination`` (required), ``--label``, ``--dry-run``,
  ``--json``. No argument accepts a DSN, a user or a password, and there is no
  ``--overwrite``, ``--force`` or authorization-level input.
* §7.2 destination validation — the destination must not exist, its parent
  must exist, and it must not be the project root, the data directory, or a
  path that escapes through ``..`` or a symbolic link.
* §5.11 immutability — an existing path is refused whatever it holds and
  nothing inside it is touched.
* §7.2/§7.3 manifest — the metadata record, with the encryption record written
  only from an owner-selected policy. Neither option is selected today, so the
  record is absent and no encryption claim is made. The record is written with
  exclusive creation: an existing file, directory or symbolic link is refused,
  and no existing path is followed or replaced.
* §11 exit-code contract — one meaning per code, stable across both tools.
* §5.12.2 L1 boundaries — no connection, no subprocess, no real credential and
  no retained artifact.

The tool does not read the owner-acceptance ledger and has no
authorization-level input (§5.12.3). The authorization of stage A1a at level
L1 is a process control outside the tool.

This module is ``NOT TESTED`` against a real ``pg_dump``. Passing offline
tests are not evidence that the future backup mechanism works.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Final, Mapping, Sequence

__all__ = [
    "EXIT_CODES",
    "EXIT_MEANINGS",
    "BackupInvocation",
    "BackupManifest",
    "DestinationError",
    "ManifestArtifact",
    "ManifestValidationError",
    "UsageError",
    "build_parser",
    "build_manifest",
    "load_manifest",
    "main",
    "parse_invocation",
    "redact_text",
    "sanitize_exception",
    "save_manifest",
    "validate_destination",
]

PROG: Final[str] = "db_backup"

#: Stage and level this file implements. Recorded output only; the tool does
#: not verify the owner record and has no input that could declare it.
STAGE: Final[str] = "A1a"
LEVEL: Final[str] = "L1"

# ---------------------------------------------------------------------------
# Exit-code contract (§11)
# ---------------------------------------------------------------------------

EXIT_SUCCESS: Final[int] = 0
"""Success. At L1 this means a validation-only run passed."""

EXIT_UNEXPECTED_ERROR: Final[int] = 1
"""Unexpected internal error."""

EXIT_INVALID_ARGUMENTS: Final[int] = 2
"""Invalid arguments / configuration refusal (§11)."""

EXIT_CONTENTION: Final[int] = 3
"""Contention: an advisory lock is held or another backend is connected."""

EXIT_UNAVAILABLE: Final[int] = 4
"""Database unavailable: connection or authentication failure."""

EXIT_OPERATION_FAILED: Final[int] = 5
"""Backup or restore operation failure, including an encryption failure."""

EXIT_INTEGRITY_FAILED: Final[int] = 6
"""Integrity or manifest failure."""

EXIT_VERSION_INCOMPATIBLE: Final[int] = 7
"""Version incompatibility."""

EXIT_POST_RESTORE_FAILED: Final[int] = 8
"""Post-restore validation failure."""

EXIT_UNCONFIRMED: Final[int] = 9
"""Unconfirmed outcome: interrupted, cleanup failed, ambiguous publication."""

#: The documented meanings, one entry per code. The text matches §11 and is
#: deliberately short; it is a contract, not a description.
EXIT_CODES: Final[Mapping[int, str]] = {
    EXIT_SUCCESS: "Success",
    EXIT_UNEXPECTED_ERROR: "Unexpected internal error",
    EXIT_INVALID_ARGUMENTS: "Invalid arguments or configuration refusal",
    EXIT_CONTENTION: "Contention",
    EXIT_UNAVAILABLE: "Database unavailable",
    EXIT_OPERATION_FAILED: "Backup or restore operation failure",
    EXIT_INTEGRITY_FAILED: "Integrity or manifest failure",
    EXIT_VERSION_INCOMPATIBLE: "Version incompatibility",
    EXIT_POST_RESTORE_FAILED: "Post-restore validation failure",
    EXIT_UNCONFIRMED: "Unconfirmed outcome",
}

#: Long form of each meaning, kept for operator messages and tests.
EXIT_MEANINGS: Final[Mapping[int, str]] = {
    EXIT_SUCCESS: "success",
    EXIT_UNEXPECTED_ERROR: "unexpected internal error",
    EXIT_INVALID_ARGUMENTS: "invalid arguments or configuration refusal",
    EXIT_CONTENTION: "contention: a lock or another backend is present",
    EXIT_UNAVAILABLE: "database unavailable: connection or authentication failure",
    EXIT_OPERATION_FAILED: "backup or restore operation failure",
    EXIT_INTEGRITY_FAILED: "integrity or manifest failure",
    EXIT_VERSION_INCOMPATIBLE: "version incompatibility",
    EXIT_POST_RESTORE_FAILED: "post-restore validation failure",
    EXIT_UNCONFIRMED: "unconfirmed outcome",
}


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class UsageError(ValueError):
    """Invalid arguments or an invalid input value (exit code 2).

    The message is sanitized by construction: no argument value that could
    carry a secret is echoed back.
    """


class DestinationError(ValueError):
    """A refused backup destination (exit code 2, §5.11, §7.2)."""


class ManifestValidationError(ValueError):
    """A malformed manifest value (exit code 6 when a backup is read).

    Raised while the object is built, so a malformed manifest cannot exist.
    """


# ---------------------------------------------------------------------------
# Sanitized output (§7.2, §9)
# ---------------------------------------------------------------------------

_URI_USERINFO: Final[re.Pattern[str]] = re.compile(
    r"(?P<scheme>[A-Za-z][A-Za-z0-9+.\-]*://)(?P<userinfo>[^/@\s]+)@"
)

_SECRET_PAIR: Final[re.Pattern[str]] = re.compile(
    r"(?i)\b(?P<key>sslpassword|password)\s*=\s*"
    r"(?P<value>'[^'\n]*'|\"[^\"\n]*\"|[^;\s]+)"
)

_PLACEHOLDER: Final[str] = "***"


def redact_text(text: str) -> str:
    """Return ``text`` with the credential shapes this tool recognizes masked.

    Exactly three shapes are handled:

    * the user-information part of a URI-style DSN
      (``postgresql://user:secret@host``) — it becomes ``***``;
    * a ``password=`` keyword pair whose value is single-quoted,
      double-quoted (so the value may hold spaces) or unquoted (it ends at
      whitespace or ``;``);
    * an ``sslpassword=`` keyword pair, in the same three value forms.

    Those two labels are the libpq conninfo fields the design names (§7.2).
    This helper is a display guard, not a secret scanner: an unlabelled token,
    an API key, a value carried by an environment variable such as
    ``PGPASSWORD``, or any other credential shape is **not** detected and no
    such claim is made. The function is pure, it never returns the masked
    value it replaced, and it raises :class:`UsageError` only for a non-string
    input.
    """
    if not isinstance(text, str):
        raise UsageError("text to redact must be a string")
    without_userinfo = _URI_USERINFO.sub(
        lambda match: f"{match.group('scheme')}{_PLACEHOLDER}@", text
    )
    return _SECRET_PAIR.sub(
        lambda match: f"{match.group('key')}={_PLACEHOLDER}",
        without_userinfo,
    )


def sanitize_exception(
    exc: BaseException, *, secrets: Sequence[str] = ()
) -> str:
    """Return a message that carries no supplied secret and no DSN secret.

    ``secrets`` holds synthetic values the caller knows are sensitive. Each
    one is removed before the generic redaction runs, so a secret that does not
    look like a DSN is still hidden. The exception type name is kept, because
    it is useful for diagnosis and carries no value.
    """
    message = str(exc)
    for secret in secrets:
        if secret:
            message = message.replace(secret, _PLACEHOLDER)
    return f"{type(exc).__name__}: {redact_text(message)}"


# ---------------------------------------------------------------------------
# Arguments (§7.1)
# ---------------------------------------------------------------------------

#: Options that must never exist. The design forbids them, and the parser
#: refuses them with a named message instead of a generic "unrecognized".
_FORBIDDEN_OPTIONS: Final[Mapping[str, str]] = {
    "--overwrite": "a completed backup is immutable (§5.11)",
    "--force": "a completed backup is immutable (§5.11)",
    "--target-dsn": "no argument accepts a DSN (§7.1)",
    "--dsn": "no argument accepts a DSN (§7.1)",
    "--database-url": "no argument accepts a DSN (§7.1)",
    "--user": "no argument accepts a user or a password (§7.1)",
    "--password": "no argument accepts a user or a password (§7.1)",
    "--authorization-level": "the tool has no authorization-level input (§5.12.3)",
    "--allow-non-empty": "the destination must not exist (§5.11)",
}


class _ArgumentParser(argparse.ArgumentParser):
    """Parser whose errors become :class:`UsageError` (exit code 2).

    Only :meth:`error` is overridden, so ``--help`` keeps its ordinary
    ``SystemExit(0)`` behaviour.
    """

    def error(self, message: str) -> None:
        raise UsageError(message)


def build_parser() -> argparse.ArgumentParser:
    """Return the L1 argument parser. It performs no I/O."""
    parser = _ArgumentParser(
        prog=PROG,
        allow_abbrev=False,
        description=(
            "PostgreSQL backup CLI foundation (stage A1a, level L1). "
            "Validates arguments and the destination only. It performs no "
            "backup, opens no connection, starts no subprocess and writes no "
            "artifact."
        ),
        epilog=(
            "No argument accepts a DSN, a user or a password. There is no "
            "--overwrite and no --force: a completed backup is immutable. "
            "The destination must not exist."
        ),
    )
    parser.add_argument(
        "--destination",
        metavar="DIR",
        required=True,
        help=(
            "Backup destination directory. It must not exist; its parent "
            "must exist. It is created only by a later, authorized stage."
        ),
    )
    parser.add_argument(
        "--label",
        metavar="TEXT",
        default=None,
        help="Optional label recorded in the manifest.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Validate the arguments, the destination and the manifest "
            "construction without dumping. This is the only behaviour "
            "available at level L1."
        ),
    )
    parser.add_argument(
        "--json",
        dest="json_output",
        action="store_true",
        help="Emit a machine-readable summary.",
    )
    return parser


@dataclass(frozen=True)
class BackupInvocation:
    """A validated command line. No filesystem change has occurred."""

    destination: Path
    label: str | None = None
    dry_run: bool = False
    json_output: bool = False


def _reject_forbidden(argv: Sequence[str]) -> None:
    """Refuse a forbidden option before argparse sees it (§7.1, §5.11)."""
    for token in argv:
        if not isinstance(token, str) or not token.startswith("-"):
            continue
        name = token.split("=", 1)[0]
        reason = _FORBIDDEN_OPTIONS.get(name)
        if reason is not None:
            raise UsageError(f"option {name} is not supported: {reason}")


def parse_invocation(
    argv: Sequence[str],
    *,
    project_root: Path,
    data_dir: Path,
) -> BackupInvocation:
    """Parse ``argv`` and validate it. Pure apart from read-only path checks.

    Raises:
        UsageError: for a malformed, unknown or forbidden argument.
        DestinationError: for a refused destination (§7.2, §5.11).
    """
    _reject_forbidden(argv)
    namespace = build_parser().parse_args(list(argv))
    destination = validate_destination(
        namespace.destination,
        project_root=project_root,
        data_dir=data_dir,
    )
    label = namespace.label
    if label is not None:
        label = label.strip()
        if not label:
            raise UsageError("--label must not be empty when it is given")
        if "\n" in label or "\r" in label:
            raise UsageError("--label must be a single line")
    return BackupInvocation(
        destination=destination,
        label=label,
        dry_run=bool(namespace.dry_run),
        json_output=bool(namespace.json_output),
    )


# ---------------------------------------------------------------------------
# Destination validation (§7.2, §5.11, §9)
# ---------------------------------------------------------------------------


def _refuse_symlink_components(path: Path) -> None:
    """Refuse a path that contains a symbolic link (§9: no path traversal)."""
    for part in (path, *path.parents):
        try:
            if part.is_symlink():
                raise DestinationError(
                    "destination path contains a symbolic link; a symlink is "
                    "not accepted (§9)"
                )
        except OSError as exc:  # pragma: no cover - platform dependent
            raise DestinationError(
                f"destination path could not be inspected ({type(exc).__name__})"
            ) from None


def validate_destination(
    raw: str | os.PathLike[str],
    *,
    project_root: Path,
    data_dir: Path,
) -> Path:
    """Return the validated destination path, or raise :class:`DestinationError`.

    The function is offline and read-only. It never creates, deletes or
    modifies a path. Rules, in order:

    1. the value is a non-empty string without a NUL;
    2. it is absolute or project-relative, and it holds no ``..`` segment;
    3. it is not the project root and not the data directory;
    4. no component is a symbolic link;
    5. its name does not start with ``.incomplete-`` (the staging name);
    6. its parent exists and is a directory;
    7. the destination itself does not exist, whatever it would hold.

    Rule 7 is the immutability rule: an existing destination is refused, not
    reused or merged (§5.11 items 2 and 3).
    """
    if isinstance(raw, os.PathLike):
        raw = os.fspath(raw)
    if not isinstance(raw, str):
        raise DestinationError("destination must be a string path")
    value = raw.strip()
    if not value:
        raise DestinationError("destination must not be empty")
    if "\x00" in value:
        raise DestinationError("destination must not contain a NUL character")

    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = project_root / candidate
    candidate = Path(os.path.normpath(candidate))

    if ".." in Path(value).parts:
        raise DestinationError(
            "destination must not contain a '..' segment (§9)"
        )

    if candidate == Path(os.path.normpath(project_root)):
        raise DestinationError("destination must not be the project root")
    if candidate == Path(os.path.normpath(data_dir)):
        raise DestinationError("destination must not be the data directory")

    _refuse_symlink_components(candidate)

    if candidate.name.startswith(".incomplete-"):
        raise DestinationError(
            "destination must not use the staging directory name "
            "'.incomplete-…' (§5.11 item 5)"
        )

    parent = candidate.parent
    if not parent.exists():
        raise DestinationError("destination parent directory does not exist")
    if not parent.is_dir():
        raise DestinationError("destination parent is not a directory")

    if os.path.lexists(candidate):
        raise DestinationError(
            "destination already exists; an existing path is refused and is "
            "left untouched (§5.11)"
        )
    return candidate


# ---------------------------------------------------------------------------
# Manifest (§7.2, §7.3, §5.6)
# ---------------------------------------------------------------------------

MANIFEST_FILENAME: Final[str] = "manifest.json"

FORMAT_CUSTOM: Final[str] = "custom"
FORMAT_DIRECTORY: Final[str] = "directory"
_FORMATS: Final[frozenset[str]] = frozenset({FORMAT_CUSTOM, FORMAT_DIRECTORY})

_TIMESTAMP_SHAPE: Final[re.Pattern[str]] = re.compile(
    r"\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z"
)

_SHA256_SHAPE: Final[re.Pattern[str]] = re.compile(r"\A[0-9a-f]{64}\Z")

_ENCRYPTION_POLICIES: Final[frozenset[str]] = frozenset({"A", "B"})


def is_utc_timestamp(value: object) -> bool:
    """Return ``True`` for a ``YYYY-MM-DDTHH:MM:SSZ`` UTC timestamp."""
    if not isinstance(value, str) or not _TIMESTAMP_SHAPE.match(value):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True


@dataclass(frozen=True)
class ManifestArtifact:
    """One retained artifact: name, byte size and SHA-256 (§7.2, §7.4)."""

    name: str
    size_bytes: int
    sha256: str

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ManifestValidationError("artifact name must be a non-empty string")
        if "/" in self.name or "\\" in self.name or self.name in {".", ".."}:
            raise ManifestValidationError(
                "artifact name must be a file name, not a path"
            )
        if isinstance(self.size_bytes, bool) or not isinstance(self.size_bytes, int):
            raise ManifestValidationError("artifact size must be an integer")
        if self.size_bytes <= 0:
            raise ManifestValidationError("artifact size must be greater than zero")
        if not isinstance(self.sha256, str) or not _SHA256_SHAPE.match(self.sha256):
            raise ManifestValidationError(
                "artifact sha256 must be 64 lower-case hexadecimal characters"
            )

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
        }

    @classmethod
    def from_dict(cls, payload: object) -> ManifestArtifact:
        if not isinstance(payload, dict):
            raise ManifestValidationError("artifact must be a JSON object")
        unknown = set(payload) - {"name", "size_bytes", "sha256"}
        if unknown:
            raise ManifestValidationError(
                f"artifact has unknown fields: {sorted(unknown)}"
            )
        for key in ("name", "size_bytes", "sha256"):
            if key not in payload:
                raise ManifestValidationError(f"artifact is missing {key!r}")
        return cls(
            name=payload["name"],
            size_bytes=payload["size_bytes"],
            sha256=payload["sha256"],
        )


@dataclass(frozen=True)
class BackupManifest:
    """The metadata manifest of a published backup (§7.2, §7.3, §5.6).

    The encryption record is four separate optional facts. While the owner has
    selected neither policy, all four are ``None`` and the serialized manifest
    holds none of them: ``encrypted: false`` is not a default (§7.3).
    """

    server_version: str
    client_version: str
    created_at: str
    schema_version: int
    database: str
    host: str
    port: int
    format: str
    artifacts: tuple[ManifestArtifact, ...]
    label: str | None = None
    encryption_policy: str | None = None
    encrypted: bool | None = None
    encryption_mechanism: str | None = None
    encryption_verified: bool | None = None

    def __post_init__(self) -> None:
        for name in (
            "server_version",
            "client_version",
            "database",
            "host",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ManifestValidationError(
                    f"{name} must be a non-empty string"
                )
        if any(char in self.host for char in ("/", "@", "\n", "\r")):
            raise ManifestValidationError(
                "host must be a plain host name without credentials"
            )
        if not is_utc_timestamp(self.created_at):
            raise ManifestValidationError(
                "created_at must be a UTC timestamp of the form "
                "YYYY-MM-DDTHH:MM:SSZ"
            )
        if isinstance(self.schema_version, bool) or not isinstance(
            self.schema_version, int
        ):
            raise ManifestValidationError("schema_version must be an integer")
        if self.schema_version <= 0:
            raise ManifestValidationError("schema_version must be greater than zero")
        if isinstance(self.port, bool) or not isinstance(self.port, int):
            raise ManifestValidationError("port must be an integer")
        if not 1 <= self.port <= 65535:
            raise ManifestValidationError("port must be between 1 and 65535")
        if not isinstance(self.format, str):
            raise ManifestValidationError(
                f"format must be a string, one of {sorted(_FORMATS)}"
            )
        if self.format not in _FORMATS:
            raise ManifestValidationError(
                f"format must be one of {sorted(_FORMATS)}"
            )
        if not isinstance(self.artifacts, tuple) or not self.artifacts:
            raise ManifestValidationError("artifacts must be a non-empty tuple")
        if not all(isinstance(item, ManifestArtifact) for item in self.artifacts):
            raise ManifestValidationError("artifacts must hold ManifestArtifact values")
        if len({item.name for item in self.artifacts}) != len(self.artifacts):
            raise ManifestValidationError("artifact names must be unique")
        if self.label is not None and (
            not isinstance(self.label, str) or not self.label.strip()
        ):
            raise ManifestValidationError("label must be a non-empty string")
        self._validate_encryption_record()

    def _validate_encryption_record(self) -> None:
        """Keep the four encryption facts separate and coherent (§7.3)."""
        policy = self.encryption_policy
        if policy is None:
            if (
                self.encrypted is not None
                or self.encryption_mechanism is not None
                or self.encryption_verified is not None
            ):
                raise ManifestValidationError(
                    "no encryption record may be written while the policy is "
                    "unresolved (§7.3)"
                )
            return
        if not isinstance(policy, str):
            raise ManifestValidationError(
                "encryption_policy must be a string, 'A' or 'B'"
            )
        if policy not in _ENCRYPTION_POLICIES:
            raise ManifestValidationError("encryption_policy must be 'A' or 'B'")
        if not isinstance(self.encrypted, bool):
            raise ManifestValidationError(
                "encrypted must be true or false when a policy is recorded"
            )
        if policy == "A":
            if self.encrypted is not True:
                raise ManifestValidationError(
                    "an Option A artifact must record encrypted: true"
                )
            if not isinstance(self.encryption_mechanism, str) or not (
                self.encryption_mechanism.strip()
            ):
                raise ManifestValidationError(
                    "Option A must record the approved mechanism identifier"
                )
            if self.encryption_verified is not True:
                raise ManifestValidationError(
                    "an Option A artifact must record encryption_verified: true"
                )
            return
        # Option B: unencrypted, no mechanism and no verification.
        if self.encrypted is not False:
            raise ManifestValidationError(
                "an Option B artifact must record encrypted: false"
            )
        if self.encryption_mechanism is not None:
            raise ManifestValidationError(
                "Option B records no encryption mechanism"
            )
        if self.encryption_verified is not None:
            raise ManifestValidationError(
                "Option B records no encryption verification"
            )

    def to_dict(self) -> dict:
        """Return the serializable form, with an absent encryption record."""
        payload: dict = {
            "server_version": self.server_version,
            "client_version": self.client_version,
            "created_at": self.created_at,
            "schema_version": self.schema_version,
            "database": self.database,
            "host": self.host,
            "port": self.port,
            "format": self.format,
            "artifacts": [artifact.to_dict() for artifact in self.artifacts],
        }
        if self.label is not None:
            payload["label"] = self.label
        if self.encryption_policy is not None:
            payload["encryption_policy"] = self.encryption_policy
            payload["encrypted"] = self.encrypted
            if self.encryption_mechanism is not None:
                payload["encryption_mechanism"] = self.encryption_mechanism
            if self.encryption_verified is not None:
                payload["encryption_verified"] = self.encryption_verified
        return payload

    def to_json(self) -> str:
        """Deterministic JSON text: sorted keys, two-space indent, newline."""
        return json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"

    @classmethod
    def from_dict(cls, payload: object) -> BackupManifest:
        if not isinstance(payload, dict):
            raise ManifestValidationError("manifest must be a JSON object")
        allowed = {
            "server_version",
            "client_version",
            "created_at",
            "schema_version",
            "database",
            "host",
            "port",
            "format",
            "artifacts",
            "label",
            "encryption_policy",
            "encrypted",
            "encryption_mechanism",
            "encryption_verified",
        }
        unknown = set(payload) - allowed
        if unknown:
            raise ManifestValidationError(
                f"manifest has unknown fields: {sorted(unknown)}"
            )
        for key in (
            "server_version",
            "client_version",
            "created_at",
            "schema_version",
            "database",
            "host",
            "port",
            "format",
            "artifacts",
        ):
            if key not in payload:
                raise ManifestValidationError(f"manifest is missing {key!r}")
        raw_artifacts = payload["artifacts"]
        if not isinstance(raw_artifacts, list):
            raise ManifestValidationError("artifacts must be a JSON array")
        return cls(
            server_version=payload["server_version"],
            client_version=payload["client_version"],
            created_at=payload["created_at"],
            schema_version=payload["schema_version"],
            database=payload["database"],
            host=payload["host"],
            port=payload["port"],
            format=payload["format"],
            artifacts=tuple(
                ManifestArtifact.from_dict(item) for item in raw_artifacts
            ),
            label=payload.get("label"),
            encryption_policy=payload.get("encryption_policy"),
            encrypted=payload.get("encrypted"),
            encryption_mechanism=payload.get("encryption_mechanism"),
            encryption_verified=payload.get("encryption_verified"),
        )


def build_manifest(
    *,
    server_version: str,
    client_version: str,
    created_at: str,
    schema_version: int,
    database: str,
    host: str,
    port: int,
    format: str,
    artifacts: Sequence[ManifestArtifact],
    label: str | None = None,
) -> BackupManifest:
    """Build a validated manifest from values the caller supplies.

    The encryption record is never set here: no policy is selected, so the
    manifest must not describe an artifact as encrypted or unencrypted (§7.3).
    """
    return BackupManifest(
        server_version=server_version,
        client_version=client_version,
        created_at=created_at,
        schema_version=schema_version,
        database=database,
        host=host,
        port=port,
        format=format,
        artifacts=tuple(artifacts),
        label=label,
    )


def _exclusive_open(target: Path, flags: int) -> int:
    """Create ``target`` and return its descriptor, or raise.

    The call is separated from :func:`save_manifest` so a test can interpose a
    path that appears between the preliminary checks and the creation.
    """
    return os.open(target, flags, 0o600)


def save_manifest(manifest: BackupManifest, path: Path) -> Path:
    """Write ``manifest`` as JSON to ``path``; refuse an existing path.

    Creation is exclusive, so an existing regular file, an existing directory
    and an existing symbolic link (a dangling one included) are all refused
    without being followed, truncated or replaced. A path that appears after
    the preliminary checks is refused by the exclusive creation itself rather
    than opened. The JSON text is produced before the file is created, so a
    serialization error leaves no file behind.

    The exclusive creation is a race-free creation of this file on the tested
    platforms. It is not a general filesystem security guarantee: a link
    created inside a parent directory this account does not control is outside
    what this function can prove.

    A write, flush or `fsync` failure does **not** delete the path. Deleting by
    pathname would remove whatever object that name refers to at that moment,
    and another process may have replaced this file in the meantime. No
    portable, race-free "delete only this file" operation exists with the
    filesystem calls used here, so the incomplete file is left in place and the
    raised error says that a partial manifest may remain. Protecting another
    process's file takes priority over automatic removal.

    Available for a later stage and for tests that use a temporary directory
    they own. The L1 CLI never calls it, so no real manifest is created.
    """
    target = Path(path)
    if os.path.islink(target):
        raise DestinationError(
            "manifest path is a symbolic link; a link is not followed and "
            "nothing was written"
        )
    if os.path.isdir(target):
        raise DestinationError(
            "manifest path is an existing directory; it is not replaced"
        )
    if os.path.lexists(target):
        raise DestinationError("manifest path already exists; it is not replaced")

    data = manifest.to_json().encode("utf-8")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    try:
        descriptor = _exclusive_open(target, flags)
    except FileExistsError:
        raise DestinationError(
            "manifest path appeared after it was checked; it is not replaced "
            "and nothing was written"
        ) from None
    except OSError as exc:
        raise DestinationError(
            f"manifest path could not be created exclusively "
            f"({type(exc).__name__}); nothing was written"
        ) from None

    try:
        handle = os.fdopen(descriptor, "wb")
    except OSError as exc:  # pragma: no cover - a closed-descriptor failure
        try:
            os.close(descriptor)
        except OSError:  # pragma: no cover - already closed
            pass
        raise DestinationError(
            f"manifest could not be prepared for writing "
            f"({type(exc).__name__}); an empty or partial manifest file may "
            "remain and is not removed"
        ) from None

    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        raise DestinationError(
            f"manifest could not be written ({type(exc).__name__}); a partial "
            "manifest may remain and is not removed, because deleting by "
            "pathname could delete a different file that another process "
            "placed there"
        ) from None
    return target


def load_manifest(path: Path) -> BackupManifest:
    """Read and validate a manifest from ``path``. Read-only."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ManifestValidationError(
            f"manifest could not be read ({type(exc).__name__})"
        ) from None
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        raise ManifestValidationError("manifest is not valid JSON") from None
    return BackupManifest.from_dict(payload)


def sha256_of_bytes(payload: bytes) -> str:
    """Return the lower-case SHA-256 of ``payload`` (§7.2)."""
    return hashlib.sha256(payload).hexdigest()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

_PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]
_DEFAULT_DATA_DIR: Final[Path] = _PROJECT_ROOT / "data"


def _not_implemented_message() -> str:
    """The fail-closed message for a run that would need a real backup."""
    return (
        "controlled backup execution is not implemented and not authorized at "
        f"stage {STAGE} / level {LEVEL}; no database was contacted, no "
        "subprocess was started and no artifact was created. Use --dry-run to "
        "validate arguments and the destination only."
    )


def _emit_summary(invocation: BackupInvocation) -> None:
    """Print the sanitized validation summary (text or JSON)."""
    destination_text = redact_text(str(invocation.destination))
    label_text = (
        redact_text(invocation.label) if invocation.label is not None else None
    )
    if invocation.json_output:
        print(
            json.dumps(
                {
                    "stage": STAGE,
                    "level": LEVEL,
                    "validation": "passed",
                    "backup_performed": False,
                    "destination": destination_text,
                    "label": label_text,
                },
                sort_keys=True,
            )
        )
        return
    print(
        f"{PROG}: stage {STAGE} / level {LEVEL} — validation only; "
        "no backup was performed"
    )
    print(f"{PROG}: destination: {destination_text}")
    print(f"{PROG}: label: {label_text if label_text is not None else '(none)'}")
    print(f"{PROG}: status: validation passed")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return the documented exit code.

    At level L1 there is one implemented behaviour: validate the arguments and
    the destination, then stop. ``--dry-run`` returns 0. A run that would need
    the future backup operation fails closed with exit 2 and a sanitized
    message; that refusal is a stage boundary, not an authorization verdict
    (§5.12.3). ``--help`` returns 0.
    """
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        invocation = parse_invocation(
            arguments,
            project_root=_PROJECT_ROOT,
            data_dir=_DEFAULT_DATA_DIR,
        )
    except UsageError as exc:
        print(f"{PROG}: error: {redact_text(str(exc))}", file=sys.stderr)
        return EXIT_INVALID_ARGUMENTS
    except DestinationError as exc:
        print(
            f"{PROG}: error: destination refused: {redact_text(str(exc))}",
            file=sys.stderr,
        )
        return EXIT_INVALID_ARGUMENTS
    except SystemExit as exc:  # --help only; error() raises UsageError
        code = 0 if exc.code in (None, 0) else EXIT_INVALID_ARGUMENTS
        return int(code)
    except Exception as exc:  # noqa: BLE001 - sanitized, never a traceback
        print(
            f"{PROG}: internal error: {sanitize_exception(exc)}",
            file=sys.stderr,
        )
        return EXIT_UNEXPECTED_ERROR

    if not invocation.dry_run:
        print(f"{PROG}: error: {_not_implemented_message()}", file=sys.stderr)
        return EXIT_INVALID_ARGUMENTS

    _emit_summary(invocation)
    return EXIT_SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
