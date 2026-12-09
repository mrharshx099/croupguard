"""Database repository interface and Cloud Firestore implementation."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Optional
import uuid

from app.db.firebase_app import get_firestore_client


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class DatabaseRepository(ABC):
    """Abstract persistence contract for farms, readings, rules, alerts, and cache."""

    @abstractmethod
    def upsert_user(
        self,
        uid: str,
        email: Optional[str],
        display_name: Optional[str],
        photo_url: Optional[str],
        language: str,
        fcm_token: Optional[str],
    ) -> dict[str, Any]:
        pass

    @abstractmethod
    def get_user(self, uid: str) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def list_farms_for_owner(self, owner_uid: str) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def list_all_farms(self) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def get_farm(self, farm_id: str) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def create_farm(self, owner_uid: str, payload: dict[str, Any]) -> dict[str, Any]:
        pass

    @abstractmethod
    def update_farm(self, farm_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        pass

    @abstractmethod
    def get_device(self, device_id: str) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def list_devices(self) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def create_device(self, device_id: str, api_key_hash: str) -> dict[str, Any]:
        pass

    @abstractmethod
    def pair_device(self, device_id: str, farm_id: str, owner_uid: str) -> None:
        pass

    @abstractmethod
    def revoke_device(self, device_id: str) -> bool:
        pass

    @abstractmethod
    def update_device_seen(
        self, device_id: str, recorded_at: datetime, ntp_synced: bool = True
    ) -> None:
        pass

    @abstractmethod
    def add_reading(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        pass

    @abstractmethod
    def get_latest_reading(self, farm_id: str) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def list_recent_readings(
        self, farm_id: str, limit: int = 200
    ) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def save_leaf_image_meta(
        self, farm_id: str, image_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        pass

    @abstractmethod
    def get_leaf_image_meta(
        self, farm_id: str, image_id: str
    ) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def save_assessment(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        pass

    @abstractmethod
    def list_assessments(
        self, farm_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def create_alert(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        pass

    @abstractmethod
    def list_alerts(self, farm_id: str) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def mark_alert_read(self, farm_id: str, alert_id: str) -> bool:
        pass

    @abstractmethod
    def list_rules(self, crop: Optional[str] = None) -> list[dict[str, Any]]:
        pass

    @abstractmethod
    def get_rule(self, rule_id: str) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def upsert_rule(self, rule_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        pass

    @abstractmethod
    def get_weather_cache(self, grid_key: str) -> Optional[dict[str, Any]]:
        pass

    @abstractmethod
    def save_weather_cache(self, grid_key: str, payload: dict[str, Any]) -> None:
        pass


class FirestoreRepository(DatabaseRepository):
    """Cloud Firestore persistence implementation."""

    def __init__(self, client: Any | None = None) -> None:
        self._db = client if client is not None else get_firestore_client()

    def upsert_user(
        self,
        uid: str,
        email: Optional[str],
        display_name: Optional[str],
        photo_url: Optional[str],
        language: str,
        fcm_token: Optional[str],
    ) -> dict[str, Any]:
        ref = self._db.collection("users").document(uid)
        snap = ref.get()
        now = utc_now()
        existing = snap.to_dict() if snap.exists else {}
        tokens = list(existing.get("fcmTokens") or [])
        if fcm_token and fcm_token not in tokens:
            tokens.append(fcm_token)

        data = {
            "uid": uid,
            "email": email,
            "displayName": display_name,
            "photoUrl": photo_url,
            "role": existing.get("role", "farmer"),
            "language": language,
            "fcmTokens": tokens,
            "createdAt": existing.get("createdAt", now),
            "updatedAt": now,
        }
        ref.set(data, merge=True)
        return data

    def get_user(self, uid: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("users").document(uid).get()
        if not snap.exists:
            return None
        return {"uid": snap.id, **(snap.to_dict() or {})}

    def list_farms_for_owner(self, owner_uid: str) -> list[dict[str, Any]]:
        docs = self._db.collection("farms").where("ownerUid", "==", owner_uid).stream()
        return [{"farmId": d.id, **(d.to_dict() or {})} for d in docs]

    def list_all_farms(self) -> list[dict[str, Any]]:
        docs = self._db.collection("farms").stream()
        return [{"farmId": d.id, **(d.to_dict() or {})} for d in docs]

    def get_farm(self, farm_id: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("farms").document(farm_id).get()
        if not snap.exists:
            return None
        return {"farmId": snap.id, **(snap.to_dict() or {})}

    def create_farm(self, owner_uid: str, payload: dict[str, Any]) -> dict[str, Any]:
        farm_id = uuid.uuid4().hex[:16]
        now = utc_now()
        doc_data = {
            **payload,
            "ownerUid": owner_uid,
            "pairedDeviceId": None,
            "lastAlertSentAtByDisease": {},
            "active": True,
            "createdAt": now,
            "updatedAt": now,
        }
        self._db.collection("farms").document(farm_id).set(doc_data)
        return {"farmId": farm_id, **doc_data}

    def update_farm(self, farm_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        ref = self._db.collection("farms").document(farm_id)
        ref.update({**updates, "updatedAt": utc_now()})
        snap = ref.get()
        return {"farmId": snap.id, **(snap.to_dict() or {})}

    def get_device(self, device_id: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("devices").document(device_id).get()
        if not snap.exists:
            return None
        return {"deviceId": snap.id, **(snap.to_dict() or {})}

    def list_devices(self) -> list[dict[str, Any]]:
        docs = self._db.collection("devices").stream()
        out = []
        for doc in docs:
            data = dict(doc.to_dict() or {})
            data.pop("apiKeyHash", None)
            out.append({"deviceId": doc.id, **data})
        return out

    def create_device(self, device_id: str, api_key_hash: str) -> dict[str, Any]:
        now = utc_now()
        doc_data = {
            "deviceId": device_id,
            "farmId": None,
            "ownerUid": None,
            "apiKeyHash": api_key_hash,
            "status": "active",
            "firmwareVersion": "1.0.0",
            "ntpSyncedLastSeen": False,
            "lastSeenAt": None,
            "lastReadingAt": None,
            "createdAt": now,
        }
        self._db.collection("devices").document(device_id).set(doc_data)
        safe = dict(doc_data)
        safe.pop("apiKeyHash", None)
        return safe

    def pair_device(self, device_id: str, farm_id: str, owner_uid: str) -> None:
        self._db.collection("devices").document(device_id).update(
            {"farmId": farm_id, "ownerUid": owner_uid}
        )
        self._db.collection("farms").document(farm_id).update(
            {"pairedDeviceId": device_id, "updatedAt": utc_now()}
        )

    def revoke_device(self, device_id: str) -> bool:
        ref = self._db.collection("devices").document(device_id)
        if not ref.get().exists:
            return False
        ref.update({"status": "revoked"})
        return True

    def update_device_seen(
        self, device_id: str, recorded_at: datetime, ntp_synced: bool = True
    ) -> None:
        self._db.collection("devices").document(device_id).update(
            {
                "lastSeenAt": utc_now(),
                "lastReadingAt": recorded_at,
                "ntpSyncedLastSeen": ntp_synced,
            }
        )

    def add_reading(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        reading_id = uuid.uuid4().hex[:16]
        now = utc_now()
        doc_data = {**payload, "receivedAt": now}
        (
            self._db.collection("farms")
            .document(farm_id)
            .collection("readings")
            .document(reading_id)
            .set(doc_data)
        )
        return {"readingId": reading_id, **doc_data}

    def get_latest_reading(self, farm_id: str) -> Optional[dict[str, Any]]:
        docs = (
            self._db.collection("farms")
            .document(farm_id)
            .collection("readings")
            .order_by("recordedAt", direction="DESCENDING")
            .limit(1)
            .stream()
        )
        for doc in docs:
            return {"readingId": doc.id, **(doc.to_dict() or {})}
        return None

    def list_recent_readings(
        self, farm_id: str, limit: int = 200
    ) -> list[dict[str, Any]]:
        docs = (
            self._db.collection("farms")
            .document(farm_id)
            .collection("readings")
            .order_by("recordedAt", direction="DESCENDING")
            .limit(limit)
            .stream()
        )
        return [{"readingId": doc.id, **(doc.to_dict() or {})} for doc in docs]

    def save_leaf_image_meta(
        self, farm_id: str, image_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        doc_data = {**payload, "createdAt": utc_now()}
        (
            self._db.collection("farms")
            .document(farm_id)
            .collection("leaf_images")
            .document(image_id)
            .set(doc_data)
        )
        return {"imageId": image_id, **doc_data}

    def get_leaf_image_meta(
        self, farm_id: str, image_id: str
    ) -> Optional[dict[str, Any]]:
        snap = (
            self._db.collection("farms")
            .document(farm_id)
            .collection("leaf_images")
            .document(image_id)
            .get()
        )
        if not snap.exists:
            return None
        return {"imageId": snap.id, **(snap.to_dict() or {})}

    def save_assessment(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        assessment_id = uuid.uuid4().hex[:16]
        doc_data = {**payload, "createdAt": utc_now()}
        (
            self._db.collection("farms")
            .document(farm_id)
            .collection("assessments")
            .document(assessment_id)
            .set(doc_data)
        )
        return {"assessmentId": assessment_id, **doc_data}

    def list_assessments(
        self, farm_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        docs = (
            self._db.collection("farms")
            .document(farm_id)
            .collection("assessments")
            .order_by("createdAt", direction="DESCENDING")
            .limit(limit)
            .stream()
        )
        return [{"assessmentId": d.id, **(d.to_dict() or {})} for d in docs]

    def create_alert(self, farm_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        alert_id = uuid.uuid4().hex[:16]
        now = utc_now()
        doc_data = {**payload, "sentAt": now, "read": False}
        farm_ref = self._db.collection("farms").document(farm_id)
        farm_ref.collection("alerts").document(alert_id).set(doc_data)
        farm_ref.update({f"lastAlertSentAtByDisease.{payload['diseaseId']}": now})
        return {"alertId": alert_id, **doc_data}

    def list_alerts(self, farm_id: str) -> list[dict[str, Any]]:
        docs = (
            self._db.collection("farms")
            .document(farm_id)
            .collection("alerts")
            .order_by("sentAt", direction="DESCENDING")
            .limit(50)
            .stream()
        )
        return [{"alertId": d.id, **(d.to_dict() or {})} for d in docs]

    def mark_alert_read(self, farm_id: str, alert_id: str) -> bool:
        ref = (
            self._db.collection("farms")
            .document(farm_id)
            .collection("alerts")
            .document(alert_id)
        )
        if not ref.get().exists:
            return False
        ref.update({"read": True})
        return True

    def list_rules(self, crop: Optional[str] = None) -> list[dict[str, Any]]:
        col = self._db.collection("disease_rules")
        query = col.where("crop", "==", crop) if crop else col
        return [{"ruleId": d.id, **(d.to_dict() or {})} for d in query.stream()]

    def get_rule(self, rule_id: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("disease_rules").document(rule_id).get()
        if not snap.exists:
            return None
        return {"ruleId": snap.id, **(snap.to_dict() or {})}

    def upsert_rule(self, rule_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        doc_data = {**payload, "ruleId": rule_id, "updatedAt": utc_now()}
        self._db.collection("disease_rules").document(rule_id).set(doc_data)
        return doc_data

    def get_weather_cache(self, grid_key: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("weather_cache").document(grid_key).get()
        if not snap.exists:
            return None
        return snap.to_dict()

    def save_weather_cache(self, grid_key: str, payload: dict[str, Any]) -> None:
        self._db.collection("weather_cache").document(grid_key).set(payload)
