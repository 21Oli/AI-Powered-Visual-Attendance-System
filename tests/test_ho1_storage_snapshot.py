"""H-O1 focused tests: validated metadata snapshot in the recognition path.

Synthetic data only. No real biometrics, no camera, no DB.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from src.config import AppSettings, RecognitionConfig
from src.embedding_storage import (
    CorruptEmbeddingRecordError,
    EmbeddingRecordFormatError,
    EmbeddingStorageService,
    EmbeddedRecordMetadata,
)
from src.enrollment import MANIFEST_FILENAME
from src.face_recognition import (
    ManifestIntegrityError,
    RecognitionStatus,
    FaceRecognitionService,
)

from tests.test_face_recognition import build, store, unit, make_crop


@pytest.fixture()
def settings(tmp_path: Path) -> AppSettings:
    return AppSettings(data_dir=tmp_path / "data", log_dir=tmp_path / "logs")


def _count_read_metadata(monkeypatch):
    """Wrap _read_metadata to count calls; return the counter dict."""
    counter = {"n": 0}
    original = EmbeddingStorageService._read_metadata

    def wrapped(self, metadata_file):
        counter["n"] += 1
        return original(self, metadata_file)

    monkeypatch.setattr(EmbeddingStorageService, "_read_metadata", wrapped)
    return counter


def test_snapshot_matches_list_employee_ids(settings: AppSettings) -> None:
    store(settings, "A", unit(8, 0))
    store(settings, "B", unit(8, 1))
    storage = EmbeddingStorageService(settings=settings)
    assert {m.employee_id for m in storage._metadata_snapshot()} == set(
        storage.list_employee_ids()
    )


def test_sidecar_parsed_once_per_candidate(settings: AppSettings, monkeypatch) -> None:
    # Three enrolled employees; all eligible. With H-O1 the sidecar must be
    # parsed exactly once per candidate (snapshot pass), not twice (listing +
    # load).
    for eid, idx in (("A", 0), ("B", 1), ("C", 2)):
        store(settings, eid, unit(8, idx))
    counter = _count_read_metadata(monkeypatch)
    result = build(settings, unit(8, 0)).recognize(make_crop())
    assert result.status is RecognitionStatus.MATCHED
    assert counter["n"] == 3, (
        f"expected one sidecar parse per candidate, got {counter['n']}"
    )


def test_array_not_read_for_ineligible_employee(settings: AppSettings) -> None:
    # An inactive employee whose npz is corrupt must NOT cause recognition to
    # raise: eligibility is evaluated before any array is read (F-P749-01).
    store(settings, "INACTIVE", unit(8, 0))
    # Corrupt the npz after enrollment.
    npz = settings.data_dir / "embeddings" / "INACTIVE.npz"
    npz.write_bytes(b"not a valid npz")
    # Active eligible employee present so recognition has a candidate.
    store(settings, "ACTIVE", unit(8, 0))

    def lookup(ids):
        return {eid: (eid != "INACTIVE") for eid in ids}

    result = build(
        settings, unit(8, 0), active_status_lookup=lookup
    ).recognize(make_crop())
    assert result.employee_id == "ACTIVE"


def test_corrupt_sidecar_is_skipped_not_fatal(settings: AppSettings) -> None:
    store(settings, "GOOD", unit(8, 0))
    store(settings, "BAD", unit(8, 1))
    # Corrupt the sidecar of BAD.
    meta = settings.data_dir / "embeddings" / "BAD.meta.json"
    meta.write_text("{not json", encoding="utf-8")
    result = build(settings, unit(8, 0)).recognize(make_crop())
    assert result.employee_id == "GOOD"


def test_empty_storage_returns_no_candidates(settings: AppSettings) -> None:
    result = build(settings, unit(8, 0)).recognize(make_crop())
    assert result.status is not RecognitionStatus.MATCHED
    assert result.employee_id is None


def test_snapshot_path_matches_explicit_subset(
    settings: AppSettings,
) -> None:
    store(settings, "A", unit(8, 0))
    store(settings, "B", unit(8, 1))
    service = build(settings, unit(8, 0))
    r1 = service.recognize(make_crop())
    r2 = service.recognize(make_crop(), candidate_employee_ids=["A", "B"])
    assert r1.status == r2.status
    assert r1.employee_id == r2.employee_id
    assert r1.best_score == pytest.approx(r2.best_score)


def test_manifest_integrity_still_raises(settings: AppSettings) -> None:
    store(settings, "E", unit(8, 0))
    manifest = settings.employees_dir / "E" / MANIFEST_FILENAME
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    payload["employee"]["employee_id"] = "SOMEONE_ELSE"
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    service = build(settings, unit(8, 0))
    with pytest.raises(ManifestIntegrityError):
        service.recognize(make_crop())


def test_load_from_metadata_validates_dimension(
    settings: AppSettings,
) -> None:
    store(settings, "E", unit(8, 0))
    storage = EmbeddingStorageService(settings=settings)
    meta = storage._metadata_snapshot()[0]
    # Tamper expected dimension contract.
    storage2 = EmbeddingStorageService(settings=settings, expected_dimension=999)
    with pytest.raises(EmbeddingRecordFormatError):
        storage2._load_from_metadata(meta)


def test_no_cross_call_cache(settings: AppSettings) -> None:
    store(settings, "E", unit(8, 0))
    storage = EmbeddingStorageService(settings=settings)
    s1 = storage._metadata_snapshot()
    # Mutate storage on disk between calls.
    (settings.data_dir / "embeddings" / "E.meta.json").unlink()
    s2 = storage._metadata_snapshot()
    assert len(s1) == 1
    assert len(s2) == 0


def test_corrupt_record_on_eligible_raises(settings: AppSettings) -> None:
    store(settings, "E", unit(8, 0))
    npz = settings.data_dir / "embeddings" / "E.npz"
    npz.write_bytes(b"not a valid npz")
    service = build(settings, unit(8, 0))
    with pytest.raises(CorruptEmbeddingRecordError):
        service.recognize(make_crop())


def test_metadata_snapshot_type(settings: AppSettings) -> None:
    store(settings, "E", unit(8, 0))
    storage = EmbeddingStorageService(settings=settings)
    snap = storage._metadata_snapshot()
    assert isinstance(snap, tuple)
    assert all(isinstance(m, EmbeddedRecordMetadata) for m in snap)
    # StoredEmbedding identity preserved through load.
    rec = storage._load_from_metadata(snap[0])
    assert rec.employee_id == "E"
    assert rec.vector.shape == (8,)
