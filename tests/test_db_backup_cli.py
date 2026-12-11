"""Offline synthetic-only tests for the P8.6 Task 06A backup CLI foundation.

Covers stage A1a at level L1 (``tools/db_backup.py``): argument parsing,
destination validation, output sanitization, the manifest object, the
exit-code table and the fail-closed CLI entry point.

Exclusive use of synthetic values: no database, no subprocess, no credential
source, no `.env`, no real artifact. Every filesystem write happens in a
``pytest`` temporary directory that the individual test owns.
"""

from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

import pytest

_TOOL_PATH = (
    pathlib.Path(__file__).resolve().parent.parent / "tools" / "db_backup.py"
)


def _load_cli_module():
    spec = importlib.util.spec_from_file_location("db_backup", _TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    # dataclasses resolves string annotations through sys.modules, so the
    # module must be registered before its body runs.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


cli = _load_cli_module()

_SHA_A = "a" * 64
_SHA_B = "b" * 64
_SYNTHETIC_SECRET = "Synthetic-Pa55phrase-9fa2"


def _invocation(argv: list[str], tmp_path: pathlib.Path):
    return cli.parse_invocation(
        argv,
        project_root=tmp_path,
        data_dir=tmp_path / "data",
    )


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


def _code_only() -> str:
    """Module source without its docstring (prose may name a forbidden tool)."""
    return _TOOL_PATH.read_text(encoding="utf-8").split('"""', 2)[-1]


def _valid_manifest(**overrides):
    values = {
        "server_version": "18.6",
        "client_version": "18.6",
        "created_at": "2026-12-10T09:30:00Z",
        "schema_version": 2,
        "database": "attendance_synthetic",
        "host": "127.0.0.1",
        "port": 55432,
        "format": cli.FORMAT_CUSTOM,
        "artifacts": (
            cli.ManifestArtifact(
                name="attendance.dump", size_bytes=4096, sha256=_SHA_A
            ),
        ),
        "label": "synthetic",
    }
    values.update(overrides)
    return cli.BackupManifest(**values)


# ---------------------------------------------------------------------------
# Argument parsing (§7.1)
# ---------------------------------------------------------------------------


class TestArgumentParsing:
    def test_valid_arguments(self, tmp_path) -> None:
        destination = tmp_path / "backups" / "one"
        destination.parent.mkdir()
        invocation = _invocation(["--destination", str(destination)], tmp_path)
        assert invocation.destination == destination
        assert invocation.label is None
        assert invocation.dry_run is False
        assert invocation.json_output is False

    def test_optional_flags(self, tmp_path) -> None:
        destination = tmp_path / "two"
        invocation = _invocation(
            [
                "--destination",
                str(destination),
                "--label",
                "nightly synthetic",
                "--dry-run",
                "--json",
            ],
            tmp_path,
        )
        assert invocation.label == "nightly synthetic"
        assert invocation.dry_run is True
        assert invocation.json_output is True

    def test_missing_destination_is_a_usage_error(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError):
            _invocation(["--label", "x"], tmp_path)

    def test_empty_destination_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.DestinationError):
            _invocation(["--destination", "   "], tmp_path)

    def test_unknown_option_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError):
            _invocation(["--destination", str(tmp_path / "x"), "--quiet"], tmp_path)

    def test_abbreviated_option_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError):
            _invocation(["--dest", str(tmp_path / "x")], tmp_path)

    def test_extra_positional_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError):
            _invocation(
                ["--destination", str(tmp_path / "x"), "stray"], tmp_path
            )

    @pytest.mark.parametrize("option", ["--overwrite", "--force"])
    def test_overwrite_and_force_are_refused(self, tmp_path, option) -> None:
        with pytest.raises(cli.UsageError, match="immutable"):
            _invocation(
                ["--destination", str(tmp_path / "x"), option], tmp_path
            )

    def test_overwrite_with_value_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError, match="not supported"):
            _invocation(
                ["--destination", str(tmp_path / "x"), "--force=yes"], tmp_path
            )

    @pytest.mark.parametrize(
        "option",
        ["--target-dsn", "--dsn", "--database-url", "--user", "--password"],
    )
    def test_credential_arguments_are_refused(self, tmp_path, option) -> None:
        with pytest.raises(cli.UsageError, match="not supported"):
            _invocation(
                [
                    "--destination",
                    str(tmp_path / "x"),
                    f"{option}=postgresql://u:secret@127.0.0.1:55432/db",
                ],
                tmp_path,
            )

    def test_authorization_level_argument_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError, match="authorization-level"):
            _invocation(
                ["--destination", str(tmp_path / "x"), "--authorization-level", "L4"],
                tmp_path,
            )

    def test_allow_non_empty_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError, match="not supported"):
            _invocation(
                ["--destination", str(tmp_path / "x"), "--allow-non-empty"],
                tmp_path,
            )

    def test_multiline_label_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.UsageError, match="single line"):
            _invocation(
                ["--destination", str(tmp_path / "x"), "--label", "a\nb"],
                tmp_path,
            )


# ---------------------------------------------------------------------------
# Destination validation (§7.2, §5.11, §9)
# ---------------------------------------------------------------------------


class TestDestination:
    def test_nonexistent_destination_is_accepted(self, tmp_path) -> None:
        destination = tmp_path / "new-backup"
        assert (
            cli.validate_destination(
                str(destination), project_root=tmp_path, data_dir=tmp_path / "data"
            )
            == destination
        )
        assert not destination.exists()

    def test_relative_path_anchors_to_project_root(self, tmp_path) -> None:
        (tmp_path / "backups").mkdir()
        validated = cli.validate_destination(
            "backups/one", project_root=tmp_path, data_dir=tmp_path / "data"
        )
        assert validated == tmp_path / "backups" / "one"

    def test_existing_empty_directory_is_refused(self, tmp_path) -> None:
        destination = tmp_path / "empty"
        destination.mkdir()
        with pytest.raises(cli.DestinationError, match="already exists"):
            cli.validate_destination(
                str(destination), project_root=tmp_path, data_dir=tmp_path / "data"
            )
        assert destination.is_dir()

    def test_existing_non_empty_directory_is_refused_and_unchanged(
        self, tmp_path
    ) -> None:
        destination = tmp_path / "completed"
        destination.mkdir()
        keeper = destination / "manifest.json"
        keeper.write_text('{"synthetic": true}\n', encoding="utf-8")
        with pytest.raises(cli.DestinationError, match="already exists"):
            cli.validate_destination(
                str(destination), project_root=tmp_path, data_dir=tmp_path / "data"
            )
        assert keeper.read_text(encoding="utf-8") == '{"synthetic": true}\n'
        assert sorted(p.name for p in destination.iterdir()) == ["manifest.json"]

    def test_existing_file_is_refused(self, tmp_path) -> None:
        destination = tmp_path / "file.dump"
        destination.write_text("synthetic", encoding="utf-8")
        with pytest.raises(cli.DestinationError, match="already exists"):
            cli.validate_destination(
                str(destination), project_root=tmp_path, data_dir=tmp_path / "data"
            )
        assert destination.read_text(encoding="utf-8") == "synthetic"

    def test_project_root_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.DestinationError, match="project root"):
            cli.validate_destination(
                str(tmp_path), project_root=tmp_path, data_dir=tmp_path / "data"
            )

    def test_data_directory_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.DestinationError, match="data directory"):
            cli.validate_destination(
                str(tmp_path / "data"),
                project_root=tmp_path,
                data_dir=tmp_path / "data",
            )

    def test_parent_traversal_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.DestinationError, match="'\\.\\.'"):
            cli.validate_destination(
                "../escape", project_root=tmp_path, data_dir=tmp_path / "data"
            )

    def test_missing_parent_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.DestinationError, match="parent"):
            cli.validate_destination(
                str(tmp_path / "missing" / "child"),
                project_root=tmp_path,
                data_dir=tmp_path / "data",
            )

    def test_parent_that_is_a_file_is_refused(self, tmp_path) -> None:
        parent = tmp_path / "not-a-directory"
        parent.write_text("synthetic", encoding="utf-8")
        with pytest.raises(cli.DestinationError, match="not a directory"):
            cli.validate_destination(
                str(parent / "child"),
                project_root=tmp_path,
                data_dir=tmp_path / "data",
            )

    def test_staging_name_is_refused(self, tmp_path) -> None:
        with pytest.raises(cli.DestinationError, match="staging"):
            cli.validate_destination(
                str(tmp_path / ".incomplete-abc123"),
                project_root=tmp_path,
                data_dir=tmp_path / "data",
            )

    def test_symlinked_destination_is_refused(self, tmp_path) -> None:
        real = tmp_path / "real"
        real.mkdir()
        link = tmp_path / "link"
        try:
            link.symlink_to(real, target_is_directory=True)
        except (OSError, NotImplementedError):
            pytest.skip("symbolic links are not available for this account")
        with pytest.raises(cli.DestinationError, match="symbolic link"):
            cli.validate_destination(
                str(link / "child"),
                project_root=tmp_path,
                data_dir=tmp_path / "data",
            )

    def test_validation_creates_nothing(self, tmp_path) -> None:
        before = sorted(p.name for p in tmp_path.iterdir())
        cli.validate_destination(
            str(tmp_path / "future"), project_root=tmp_path, data_dir=tmp_path / "data"
        )
        assert sorted(p.name for p in tmp_path.iterdir()) == before


# ---------------------------------------------------------------------------
# Sanitized output (§7.2, §9)
# ---------------------------------------------------------------------------


class TestSanitization:
    def test_uri_password_is_redacted(self) -> None:
        text = cli.redact_text(
            "postgresql://attendance:SuperSecret123@127.0.0.1:5432/attendance"
        )
        assert "SuperSecret123" not in text
        assert "attendance:SuperSecret123" not in text
        assert "postgresql://***@127.0.0.1:5432/attendance" in text

    def test_keyword_password_is_redacted(self) -> None:
        text = cli.redact_text(
            "host=127.0.0.1 dbname=attendance password=SuperSecret123 sslpassword=x"
        )
        assert "SuperSecret123" not in text
        assert "password=***" in text
        assert "sslpassword=***" in text

    def test_quoted_password_with_spaces_is_redacted(self) -> None:
        secret = "Synthetic pa55 phrase 9fa2"
        for text in (
            f"host=127.0.0.1 password='{secret}' dbname=attendance",
            f'host=127.0.0.1 password="{secret}" dbname=attendance',
        ):
            result = cli.redact_text(text)
            assert secret not in result
            assert "password=***" in result
            assert "dbname=attendance" in result

    def test_quoted_password_with_punctuation_is_redacted(self) -> None:
        result = cli.redact_text("password='a;b=c d'; host=127.0.0.1")
        assert "a;b=c d" not in result
        assert result == "password=***; host=127.0.0.1"

    @pytest.mark.parametrize("key", ["password", "sslpassword", "PASSWORD"])
    def test_supported_labels_are_redacted(self, key: str) -> None:
        text = f"{key} = Synthetic-Pa55phrase-9fa2 host=127.0.0.1"
        result = cli.redact_text(text)
        assert "Synthetic-Pa55phrase-9fa2" not in result
        assert f"{key}=***" in result
        assert "host=127.0.0.1" in result

    def test_uri_without_userinfo_is_unchanged(self) -> None:
        text = "postgresql://127.0.0.1:55432/attendance"
        assert cli.redact_text(text) == text

    def test_non_secret_text_is_unchanged(self) -> None:
        text = "destination: backups/one, label: nightly, port 55432"
        assert cli.redact_text(text) == text
        assert (
            cli.redact_text("a word that says passwordless is not a pair")
            == "a word that says passwordless is not a pair"
        )

    def test_unlabelled_token_is_not_redacted_a_documented_limitation(self) -> None:
        # The helper is not a secret scanner; this test states the limit.
        text = "PGPASSWORD=Synthetic-Pa55phrase-9fa2"
        assert cli.redact_text(text) == text

    def test_exception_message_hides_supplied_secret(self) -> None:
        error = ValueError(f"could not use {_SYNTHETIC_SECRET}")
        message = cli.sanitize_exception(
            error, secrets=[_SYNTHETIC_SECRET]
        )
        assert _SYNTHETIC_SECRET not in message
        assert "ValueError" in message

    def test_cli_output_holds_no_secret(self, tmp_path) -> None:
        destination = tmp_path / "sanitized"
        code, out, err = _run(
            [
                "--destination",
                str(destination),
                "--label",
                f"postgresql://u:{_SYNTHETIC_SECRET}@127.0.0.1/db",
                "--dry-run",
            ]
        )
        assert code == 0
        assert _SYNTHETIC_SECRET not in out
        assert _SYNTHETIC_SECRET not in err
        assert "postgresql://***@" in out

    def test_refusal_message_holds_no_secret(self, tmp_path) -> None:
        code, _out, err = _run(
            ["--destination", f"postgresql://u:{_SYNTHETIC_SECRET}@host/db"]
        )
        assert code == cli.EXIT_INVALID_ARGUMENTS
        assert _SYNTHETIC_SECRET not in err


# ---------------------------------------------------------------------------
# Manifest (§7.2, §7.3, §5.6)
# ---------------------------------------------------------------------------


class TestManifest:
    def test_valid_manifest_builds(self) -> None:
        manifest = _valid_manifest()
        assert manifest.server_version == "18.6"
        assert manifest.artifacts[0].sha256 == _SHA_A
        assert manifest.encryption_policy is None

    def test_build_manifest_helper(self) -> None:
        manifest = cli.build_manifest(
            server_version="18.6",
            client_version="18.6",
            created_at="2026-12-10T09:30:00Z",
            schema_version=2,
            database="attendance_synthetic",
            host="127.0.0.1",
            port=55432,
            format=cli.FORMAT_DIRECTORY,
            artifacts=[cli.ManifestArtifact("a.dump", 1, _SHA_A)],
        )
        assert manifest.encryption_policy is None
        assert manifest.label is None

    def test_serialization_round_trip_in_test_directory(self, tmp_path) -> None:
        manifest = _valid_manifest(
            artifacts=(
                cli.ManifestArtifact("attendance.dump", 4096, _SHA_A),
                cli.ManifestArtifact("attendance.dump.2", 2048, _SHA_B),
            )
        )
        path = cli.save_manifest(manifest, tmp_path / "manifest.json")
        assert cli.load_manifest(path) == manifest
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert payload["format"] == "custom"
        assert [item["sha256"] for item in payload["artifacts"]] == [_SHA_A, _SHA_B]

    def test_serialization_is_deterministic(self) -> None:
        manifest = _valid_manifest()
        assert manifest.to_json() == manifest.to_json()
        assert manifest.to_json().endswith("\n")

    def test_no_encryption_record_is_written_by_default(self) -> None:
        payload = _valid_manifest().to_dict()
        for key in (
            "encryption_policy",
            "encrypted",
            "encryption_mechanism",
            "encryption_verified",
        ):
            assert key not in payload

    def test_missing_required_field_is_rejected(self) -> None:
        payload = _valid_manifest().to_dict()
        del payload["database"]
        with pytest.raises(cli.ManifestValidationError, match="missing"):
            cli.BackupManifest.from_dict(payload)

    def test_unknown_field_is_rejected(self) -> None:
        payload = _valid_manifest().to_dict()
        payload["encrypted"] = True  # no policy recorded: a false claim
        with pytest.raises(cli.ManifestValidationError, match="unresolved"):
            cli.BackupManifest.from_dict(payload)

    def test_invalid_field_type_is_rejected(self) -> None:
        with pytest.raises(cli.ManifestValidationError):
            _valid_manifest(schema_version="2")
        with pytest.raises(cli.ManifestValidationError):
            _valid_manifest(port="55432")
        with pytest.raises(cli.ManifestValidationError):
            _valid_manifest(artifacts=["not-an-artifact"])

    def test_invalid_timestamp_is_rejected(self) -> None:
        with pytest.raises(cli.ManifestValidationError, match="created_at"):
            _valid_manifest(created_at="2026-12-10 09:30:00")
        with pytest.raises(cli.ManifestValidationError, match="created_at"):
            _valid_manifest(created_at="2026-12-10T09:30:00+00:00")
        with pytest.raises(cli.ManifestValidationError, match="created_at"):
            _valid_manifest(created_at="2026-02-30T09:30:00Z")

    def test_invalid_integrity_metadata_is_rejected(self) -> None:
        with pytest.raises(cli.ManifestValidationError, match="sha256"):
            cli.ManifestArtifact("a.dump", 10, "NOT-A-HASH")
        with pytest.raises(cli.ManifestValidationError, match="sha256"):
            cli.ManifestArtifact("a.dump", 10, _SHA_A.upper())
        with pytest.raises(cli.ManifestValidationError, match="greater than zero"):
            cli.ManifestArtifact("a.dump", 0, _SHA_A)
        with pytest.raises(cli.ManifestValidationError, match="integer"):
            cli.ManifestArtifact("a.dump", "10", _SHA_A)
        with pytest.raises(cli.ManifestValidationError, match="file name"):
            cli.ManifestArtifact("../escape.dump", 10, _SHA_A)

    def test_empty_artifact_list_is_rejected(self) -> None:
        with pytest.raises(cli.ManifestValidationError, match="non-empty"):
            _valid_manifest(artifacts=())

    def test_duplicate_artifact_names_are_rejected(self) -> None:
        with pytest.raises(cli.ManifestValidationError, match="unique"):
            _valid_manifest(
                artifacts=(
                    cli.ManifestArtifact("a.dump", 1, _SHA_A),
                    cli.ManifestArtifact("a.dump", 2, _SHA_B),
                )
            )

    def test_unsupported_format_is_rejected(self) -> None:
        with pytest.raises(cli.ManifestValidationError, match="format"):
            _valid_manifest(format="plain")

    def test_false_encryption_claims_are_rejected(self) -> None:
        with pytest.raises(cli.ManifestValidationError, match="Option A"):
            _valid_manifest(
                encryption_policy="A",
                encrypted=True,
                encryption_mechanism="synthetic-tool 1.0",
                encryption_verified=False,
            )
        with pytest.raises(cli.ManifestValidationError, match="Option B"):
            _valid_manifest(encryption_policy="B", encrypted=True)
        with pytest.raises(cli.ManifestValidationError, match="'A' or 'B'"):
            _valid_manifest(encryption_policy="C", encrypted=False)

    def test_option_b_record_is_coherent(self) -> None:
        manifest = _valid_manifest(encryption_policy="B", encrypted=False)
        assert manifest.to_dict()["encrypted"] is False

    def test_unsupported_format_of_wrong_type_is_rejected_as_validation(self) -> None:
        for value in (["custom"], {"format": "custom"}, None, 42, True):
            with pytest.raises(cli.ManifestValidationError, match="format"):
                _valid_manifest(format=value)

    def test_encryption_policy_of_wrong_type_is_rejected_as_validation(self) -> None:
        for value in (["A"], {"policy": "A"}, 1, True):
            with pytest.raises(
                cli.ManifestValidationError, match="encryption_policy"
            ):
                _valid_manifest(encryption_policy=value, encrypted=False)

    def test_malformed_types_from_json_raise_validation_not_type_error(self) -> None:
        for field, value in (
            ("format", ["custom"]),
            ("format", None),
            ("encryption_policy", {"selected": "A"}),
            ("encryption_policy", ["B"]),
        ):
            payload = _valid_manifest().to_dict()
            payload[field] = value
            if field == "encryption_policy":
                payload["encrypted"] = False
            with pytest.raises(cli.ManifestValidationError):
                cli.BackupManifest.from_dict(payload)

    def test_encryption_policy_absent_remains_valid(self) -> None:
        manifest = _valid_manifest(encryption_policy=None)
        assert manifest.encryption_policy is None
        assert "encryption_policy" not in manifest.to_dict()

    def test_existing_manifest_file_is_not_replaced(self, tmp_path) -> None:
        path = tmp_path / "manifest.json"
        path.write_text("synthetic", encoding="utf-8")
        with pytest.raises(cli.DestinationError, match="already exists"):
            cli.save_manifest(_valid_manifest(), path)
        assert path.read_text(encoding="utf-8") == "synthetic"

    def test_corrupt_manifest_is_rejected(self, tmp_path) -> None:
        path = tmp_path / "manifest.json"
        path.write_text("{not json", encoding="utf-8")
        with pytest.raises(cli.ManifestValidationError, match="not valid JSON"):
            cli.load_manifest(path)


# ---------------------------------------------------------------------------
# Exclusive manifest creation (correction A)
# ---------------------------------------------------------------------------


def _symlink_or_skip(link: pathlib.Path, target: pathlib.Path, *, directory=False):
    try:
        link.symlink_to(target, target_is_directory=directory)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(
            "symbolic links are not available for this account, so this case "
            f"did not run ({type(exc).__name__})"
        )


class TestManifestCreation:
    def test_new_manifest_is_created_with_the_serialized_bytes(self, tmp_path) -> None:
        manifest = _valid_manifest()
        path = tmp_path / "manifest.json"
        returned = cli.save_manifest(manifest, path)
        assert returned == path
        assert path.is_file()
        assert path.read_bytes() == manifest.to_json().encode("utf-8")
        assert b"\r\n" not in path.read_bytes()
        assert cli.load_manifest(path) == manifest

    def test_creation_leaves_no_temporary_file(self, tmp_path) -> None:
        cli.save_manifest(_valid_manifest(), tmp_path / "manifest.json")
        assert sorted(p.name for p in tmp_path.iterdir()) == ["manifest.json"]

    def test_existing_regular_file_is_refused_and_unchanged(self, tmp_path) -> None:
        path = tmp_path / "manifest.json"
        path.write_text("synthetic", encoding="utf-8")
        with pytest.raises(cli.DestinationError, match="already exists"):
            cli.save_manifest(_valid_manifest(), path)
        assert path.read_text(encoding="utf-8") == "synthetic"
        assert sorted(p.name for p in tmp_path.iterdir()) == ["manifest.json"]

    def test_existing_empty_file_is_refused_and_stays_empty(self, tmp_path) -> None:
        path = tmp_path / "manifest.json"
        path.write_text("", encoding="utf-8")
        with pytest.raises(cli.DestinationError, match="already exists"):
            cli.save_manifest(_valid_manifest(), path)
        assert path.read_bytes() == b""

    def test_existing_directory_is_refused(self, tmp_path) -> None:
        path = tmp_path / "manifest.json"
        path.mkdir()
        with pytest.raises(cli.DestinationError, match="directory"):
            cli.save_manifest(_valid_manifest(), path)
        assert path.is_dir()
        assert sorted(p.name for p in path.iterdir()) == []

    def test_dangling_symlink_is_refused_without_writing_through_it(
        self, tmp_path
    ) -> None:
        missing = tmp_path / "not-created-by-the-tool.json"
        link = tmp_path / "manifest.json"
        _symlink_or_skip(link, missing)
        with pytest.raises(cli.DestinationError, match="symbolic link"):
            cli.save_manifest(_valid_manifest(), link)
        assert not missing.exists()
        assert link.is_symlink()

    def test_symlink_refusal_branch_without_a_real_link(
        self, tmp_path, monkeypatch
    ) -> None:
        # On a host that cannot create a link, this covers the refusal branch
        # itself; it is not evidence about real link behaviour.
        path = tmp_path / "manifest.json"
        monkeypatch.setattr(cli.os.path, "islink", lambda _target: True)
        with pytest.raises(cli.DestinationError, match="symbolic link"):
            cli.save_manifest(_valid_manifest(), path)
        assert not path.exists()

    def test_symlink_to_an_existing_file_leaves_the_target_unchanged(
        self, tmp_path
    ) -> None:
        target = tmp_path / "keep.json"
        target.write_text("synthetic", encoding="utf-8")
        link = tmp_path / "manifest.json"
        _symlink_or_skip(link, target)
        with pytest.raises(cli.DestinationError, match="symbolic link"):
            cli.save_manifest(_valid_manifest(), link)
        assert target.read_text(encoding="utf-8") == "synthetic"

    def test_path_that_appears_after_the_check_is_refused(
        self, tmp_path, monkeypatch
    ) -> None:
        path = tmp_path / "manifest.json"
        original = cli._exclusive_open
        other_writer = "{\"other\": true}\n"

        def _interpose(target, flags):
            target.write_text(other_writer, encoding="utf-8")
            return original(target, flags)

        monkeypatch.setattr(cli, "_exclusive_open", _interpose)
        with pytest.raises(cli.DestinationError, match="appeared"):
            cli.save_manifest(_valid_manifest(), path)
        assert path.read_text(encoding="utf-8") == other_writer

    def test_exclusive_creation_is_used_not_a_plain_overwrite(
        self, tmp_path, monkeypatch
    ) -> None:
        seen: dict[str, int] = {}
        original = cli._exclusive_open

        def _record(target, flags):
            seen["flags"] = flags
            return original(target, flags)

        monkeypatch.setattr(cli, "_exclusive_open", _record)
        cli.save_manifest(_valid_manifest(), tmp_path / "manifest.json")
        assert seen["flags"] & getattr(cli.os, "O_EXCL", 0)
        assert seen["flags"] & getattr(cli.os, "O_CREAT", 0)


# ---------------------------------------------------------------------------
# Failure cleanup is identity-safe (Task 06A-D)
# ---------------------------------------------------------------------------


def _fail_fsync(_descriptor, *args, **kwargs):
    raise OSError("synthetic fsync failure")


class TestFailureHandlingAvoidsPathnameCleanup:
    def test_write_failure_leaves_the_partial_file_and_says_so(
        self, tmp_path, monkeypatch
    ) -> None:
        path = tmp_path / "manifest.json"
        monkeypatch.setattr(cli.os, "fsync", _fail_fsync)
        with pytest.raises(cli.DestinationError) as excinfo:
            cli.save_manifest(_valid_manifest(), path)
        message = str(excinfo.value)
        assert "OSError" in message
        assert "may remain" in message
        assert "is not removed" in message
        assert "was removed" not in message
        assert str(path) not in message  # sanitized: no filesystem path
        assert path.is_file()  # the incomplete file is kept

    def test_write_failure_does_not_unlink_any_pathname(
        self, tmp_path, monkeypatch
    ) -> None:
        path = tmp_path / "manifest.json"
        seen: list[str] = []

        def _trap(target):
            seen.append(str(target))
            raise AssertionError("a failure path must not delete by pathname")

        monkeypatch.setattr(cli.os, "unlink", _trap)
        monkeypatch.setattr(cli.os, "fsync", _fail_fsync)
        with pytest.raises(cli.DestinationError):
            cli.save_manifest(_valid_manifest(), path)
        assert seen == []
        assert path.is_file()

    def test_a_replacement_file_at_the_path_survives_a_write_failure(
        self, tmp_path, monkeypatch
    ) -> None:
        """The pathname-substitution race on the write/flush/fsync path.

        The interposed creation step plays the other actor: it closes the
        descriptor this call created, removes that file, puts a different file
        at the same pathname, and hands back a write sink that is not the
        manifest name. The write then fails, and the replacement must still be
        there, unchanged. No sleep and no second process are involved.

        The other actor can only act once the file it removes is closed, so the
        descriptor is closed inside the interposed step here; this host refuses
        to remove or rename an open file (``WinError 5``).
        """
        path = tmp_path / "manifest.json"
        replacement = "{\"replacement\": true}\n"
        original = cli._exclusive_open

        def _actor_interpose(target, flags):
            descriptor = original(target, flags)
            os.close(descriptor)
            os.unlink(target)
            target.write_text(replacement, encoding="utf-8")
            sink = tmp_path / "sink.bin"
            sink_fd = os.open(sink, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
            os.unlink(sink)
            return sink_fd

        monkeypatch.setattr(cli, "_exclusive_open", _actor_interpose)
        monkeypatch.setattr(cli.os, "fsync", _fail_fsync)
        with pytest.raises(cli.DestinationError) as excinfo:
            cli.save_manifest(_valid_manifest(), path)
        assert "was removed" not in str(excinfo.value)
        assert path.read_text(encoding="utf-8") == replacement

    def test_a_replacement_file_at_the_path_survives_a_fdopen_failure(
        self, tmp_path, monkeypatch
    ) -> None:
        """The same race on the descriptor-to-stream path.

        Here the created file is closed by the failure step itself, so the
        actor can remove it and put a different file at the same pathname. That
        replacement must still exist, unchanged, after the refusal.
        """
        path = tmp_path / "manifest.json"
        replacement = "{\"replacement\": true}\n"

        def _actor_fdopen(descriptor, _mode):
            os.close(descriptor)
            os.unlink(path)
            path.write_text(replacement, encoding="utf-8")
            raise OSError("synthetic fdopen failure")

        monkeypatch.setattr(cli.os, "fdopen", _actor_fdopen)
        with pytest.raises(cli.DestinationError) as excinfo:
            cli.save_manifest(_valid_manifest(), path)
        message = str(excinfo.value)
        assert "OSError" in message
        assert "is not removed" in message
        assert "was removed" not in message
        assert path.read_text(encoding="utf-8") == replacement

    def test_fdopen_failure_keeps_the_file_and_does_not_delete_it(
        self, tmp_path, monkeypatch
    ) -> None:
        path = tmp_path / "manifest.json"

        def _fail_fdopen(_descriptor, _mode):
            raise OSError("synthetic fdopen failure")

        monkeypatch.setattr(cli.os, "fdopen", _fail_fdopen)
        with pytest.raises(cli.DestinationError) as excinfo:
            cli.save_manifest(_valid_manifest(), path)
        message = str(excinfo.value)
        assert "may remain" in message
        assert "was removed" not in message
        assert path.is_file()
        assert path.read_bytes() == b""

    def test_no_pathname_cleanup_remains_in_the_module(self) -> None:
        code = _code_only()
        assert "_discard_own_partial" not in code
        assert "unlink" not in code
        assert ".remove(" not in code


# ---------------------------------------------------------------------------
# Exit codes (§11)
# ---------------------------------------------------------------------------


class TestExitCodes:
    def test_documented_codes(self) -> None:
        assert set(cli.EXIT_CODES) == set(range(10))
        assert cli.EXIT_SUCCESS == 0
        assert cli.EXIT_UNEXPECTED_ERROR == 1
        assert cli.EXIT_INVALID_ARGUMENTS == 2
        assert cli.EXIT_CONTENTION == 3
        assert cli.EXIT_UNAVAILABLE == 4
        assert cli.EXIT_OPERATION_FAILED == 5
        assert cli.EXIT_INTEGRITY_FAILED == 6
        assert cli.EXIT_VERSION_INCOMPATIBLE == 7
        assert cli.EXIT_POST_RESTORE_FAILED == 8
        assert cli.EXIT_UNCONFIRMED == 9

    @pytest.mark.parametrize(
        ("code", "expected"),
        [
            (0, "Success"),
            (1, "Unexpected internal error"),
            (2, "Invalid arguments or configuration refusal"),
            (3, "Contention"),
            (4, "Database unavailable"),
            (5, "Backup or restore operation failure"),
            (6, "Integrity or manifest failure"),
            (7, "Version incompatibility"),
            (8, "Post-restore validation failure"),
            (9, "Unconfirmed outcome"),
        ],
    )
    def test_each_code_keeps_its_meaning(self, code, expected) -> None:
        assert cli.EXIT_CODES[code] == expected
        assert cli.EXIT_MEANINGS[code]

    def test_no_extra_codes_are_invented(self) -> None:
        assert len(cli.EXIT_CODES) == 10


# ---------------------------------------------------------------------------
# CLI behaviour: fail closed, no connection, no subprocess, no artifact
# ---------------------------------------------------------------------------


class TestCliBehaviour:
    def test_dry_run_returns_zero_and_creates_no_artifact(self, tmp_path) -> None:
        destination = tmp_path / "validated-only"
        code, out, err = _run(
            ["--destination", str(destination), "--dry-run"]
        )
        assert code == cli.EXIT_SUCCESS
        assert "validation only" in out
        assert "no backup was performed" in out
        assert err == ""
        assert not destination.exists()

    def test_dry_run_json_summary(self, tmp_path) -> None:
        destination = tmp_path / "json-only"
        code, out, _err = _run(
            ["--destination", str(destination), "--dry-run", "--json"]
        )
        assert code == 0
        payload = json.loads(out)
        assert payload["backup_performed"] is False
        assert payload["validation"] == "passed"
        assert payload["stage"] == "A1a"
        assert payload["level"] == "L1"
        assert not destination.exists()

    def test_run_without_dry_run_fails_closed(self, tmp_path) -> None:
        destination = tmp_path / "not-run"
        code, out, err = _run(["--destination", str(destination)])
        assert code == cli.EXIT_INVALID_ARGUMENTS
        assert out == ""
        assert "not implemented" in err
        assert "not authorized" in err
        assert "no artifact was created" in err
        assert not destination.exists()

    def test_invalid_arguments_return_two(self, tmp_path) -> None:
        code, out, err = _run(["--destination", str(tmp_path / "x"), "--overwrite"])
        assert code == 2
        assert out == ""
        assert "immutable" in err

    def test_existing_destination_returns_two_and_is_untouched(self, tmp_path) -> None:
        destination = tmp_path / "existing"
        destination.mkdir()
        keeper = destination / "keep.txt"
        keeper.write_text("synthetic", encoding="utf-8")
        code, _out, err = _run(["--destination", str(destination), "--dry-run"])
        assert code == 2
        assert "destination refused" in err
        assert keeper.read_text(encoding="utf-8") == "synthetic"

    def test_help_returns_zero(self, capsys) -> None:
        assert cli.main(["--help"]) == 0
        captured = capsys.readouterr()
        assert "usage:" in captured.out
        assert "--destination" in captured.out
        assert "--label" in captured.out

    def test_module_starts_no_subprocess(self) -> None:
        assert not hasattr(cli, "subprocess")
        code = _code_only()
        assert "import subprocess" not in code
        assert "subprocess." not in code

    def test_module_imports_no_database_driver(self) -> None:
        for token in ("psycopg", "pg_dump", "pg_restore", "psql"):
            assert token not in _code_only()

    def test_module_reads_no_credential_environment_variable(self, monkeypatch) -> None:
        monkeypatch.setenv(
            "ATTENDANCE_DATABASE_URL",
            f"postgresql://u:{_SYNTHETIC_SECRET}@127.0.0.1:55432/db",
        )
        monkeypatch.setenv("ATTENDANCE_TEST_DATABASE_URL", "synthetic-unused")
        source = _TOOL_PATH.read_text(encoding="utf-8")
        assert "ATTENDANCE_DATABASE_URL" not in source
        assert "ATTENDANCE_TEST_DATABASE_URL" not in source
        code, out, err = _run(
            ["--destination", "x", "--dry-run", "--json"]
        )
        assert code == cli.EXIT_SUCCESS
        assert _SYNTHETIC_SECRET not in out and _SYNTHETIC_SECRET not in err

    def test_no_subprocess_call_can_start(self, tmp_path, monkeypatch) -> None:
        def _boom(*args, **kwargs):
            raise AssertionError("a subprocess must not be started at L1")

        monkeypatch.setattr(subprocess, "run", _boom)
        monkeypatch.setattr(subprocess, "Popen", _boom)
        code, _out, _err = _run(
            ["--destination", str(tmp_path / "guarded"), "--dry-run"]
        )
        assert code == 0

    def test_import_has_no_side_effects(self, tmp_path) -> None:
        probe = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys\n"
                    "import importlib.util\n"
                    f"spec = importlib.util.spec_from_file_location('db_backup', r'{_TOOL_PATH}')\n"
                    "module = importlib.util.module_from_spec(spec)\n"
                    "sys.modules[spec.name] = module\n"
                    "spec.loader.exec_module(module)\n"
                    "print('IMPORT_OK', module.STAGE, module.LEVEL)\n"
                ),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert probe.returncode == 0, probe.stderr
        assert "IMPORT_OK A1a L1" in probe.stdout
