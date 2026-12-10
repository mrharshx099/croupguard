"""Unit tests for backend/scripts/delete_farms.py."""

from __future__ import annotations

from typing import Any
import pytest

from scripts.delete_farms import delete_named_farms, summarize_farms


class _FakeSnap:
    def __init__(self, doc_id: str, data: dict[str, Any] | None, ref: _FakeDocRef) -> None:
        self.id = doc_id
        self._data = data
        self.reference = ref

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return dict(self._data) if self._data is not None else None


class _FakeCollection:
    def __init__(self, store: dict[str, dict[str, Any]], sub_stores: dict[str, dict[str, dict[str, dict[str, Any]]]] | None = None) -> None:
        self._store = store
        self._sub_stores = sub_stores if sub_stores is not None else {}

    def document(self, doc_id: str) -> _FakeDocRef:
        return _FakeDocRef(doc_id, self._store, self._sub_stores)

    def stream(self) -> list[_FakeSnap]:
        return [
            _FakeSnap(doc_id, data, self.document(doc_id))
            for doc_id, data in list(self._store.items())
        ]


class _FakeDocRef:
    def __init__(
        self,
        doc_id: str,
        store: dict[str, dict[str, Any]],
        sub_stores: dict[str, dict[str, dict[str, dict[str, Any]]]],
    ) -> None:
        self.id = doc_id
        self._store = store
        self._sub_stores = sub_stores

    def get(self) -> _FakeSnap:
        return _FakeSnap(self.id, self._store.get(self.id), self)

    def update(self, fields: dict[str, Any]) -> None:
        if self.id in self._store:
            self._store[self.id].update(fields)

    def delete(self) -> None:
        self._store.pop(self.id, None)

    def collection(self, sub_name: str) -> _FakeCollection:
        doc_subs = self._sub_stores.setdefault(self.id, {})
        sub_store = doc_subs.setdefault(sub_name, {})
        return _FakeCollection(sub_store)


class _FakeDb:
    def __init__(self) -> None:
        self.farms: dict[str, dict[str, Any]] = {
            "f1": {"name": "eefr", "crop": "cotton", "district": "Pune", "sowingDate": "2026-11-09"},
            "f2": {"name": "hddbhd", "crop": "cotton", "district": "Pune", "sowingDate": "2026-11-10"},
            "f3": {"name": "upper farm", "crop": "onion", "district": "Pune", "sowingDate": "2026-11-10", "pairedDeviceId": "esp32-1"},
            "f4": {"name": "my onion farm", "crop": "onion", "district": "Pune", "sowingDate": "2026-11-08"},
        }
        self.farm_subs: dict[str, dict[str, dict[str, dict[str, Any]]]] = {
            "f1": {"assessments": {"a1": {"level": "low"}}},
            "f3": {"readings": {"r1": {"soilMoisturePct": 40.0}}, "leaf_images": {"img1": {"ext": "jpg"}}},
            "f4": {"readings": {"r2": {"soilMoisturePct": 55.0}}, "assessments": {"a2": {"level": "medium"}}},
        }
        self.devices: dict[str, dict[str, Any]] = {
            "esp32-1": {"farmId": "f3", "status": "active"},
        }

    def collection(self, name: str) -> _FakeCollection:
        if name == "farms":
            return _FakeCollection(self.farms, self.farm_subs)
        if name == "devices":
            return _FakeCollection(self.devices)
        raise KeyError(name)


def test_dry_run_never_deletes_and_requires_target() -> None:
    db = _FakeDb()
    assert len(summarize_farms(db)) == 4

    with pytest.raises(ValueError):
        delete_named_farms(db, names=[], farm_ids=[], confirm_delete=True)

    dry = delete_named_farms(db, names=["eefr", "hddbhd"], confirm_delete=False)
    assert dry["dryRun"] is True
    assert dry["matchedCount"] == 2
    assert dry["skippedCount"] == 2
    assert dry["deletedSubcollectionDocs"] == 0
    assert set(db.farms.keys()) == {"f1", "f2", "f3", "f4"}
    assert "a1" in db.farm_subs["f1"]["assessments"]


def test_confirm_delete_removes_only_explicitly_named_or_id_matched_farms() -> None:
    db = _FakeDb()

    res = delete_named_farms(
        db,
        names=["eefr"],
        farm_ids=["f3"],
        confirm_delete=True,
    )
    assert res["dryRun"] is False
    assert res["matchedCount"] == 2
    assert res["skippedCount"] == 2
    assert res["deletedSubcollectionDocs"] == 3  # f1/a1 + f3/r1 + f3/img1
    assert set(db.farms.keys()) == {"f2", "f4"}
    assert db.farm_subs["f1"]["assessments"] == {}
    assert db.farm_subs["f3"]["readings"] == {}
    assert db.farm_subs["f3"]["leaf_images"] == {}
    # Unpaired device record cleanly cleared rather than orphaned
    assert db.devices["esp32-1"]["farmId"] is None
    # Untargeted farms and subcollections stay completely untouched
    assert "r2" in db.farm_subs["f4"]["readings"]
    assert "a2" in db.farm_subs["f4"]["assessments"]
