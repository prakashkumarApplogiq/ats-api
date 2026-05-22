from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.features.hr.models import OffboardingRecord, OnboardingRecord
from app.features.settings.service import SettingsService


class HRService:
    def __init__(self, db: Session):
        self.db = db

    def _normalize_checklist(self, items: list[dict] | None) -> list[dict]:
        out: list[dict] = []
        for idx, item in enumerate(items or []):
            label = str(item.get("label") or "").strip()
            if not label:
                continue
            key = str(item.get("key") or f"item_{idx + 1}").strip() or f"item_{idx + 1}"
            out.append({"key": key, "label": label, "completed": bool(item.get("completed"))})
        return out

    def _apply_template(self, record_state: list[dict] | None, template: list[str]) -> list[dict]:
        existing = {str(x.get("key")): bool(x.get("completed")) for x in (record_state or []) if x.get("key")}
        normalized: list[dict] = []
        for idx, label in enumerate(template):
            text = str(label).strip()
            if not text:
                continue
            key = f"item_{idx + 1}"
            normalized.append({"key": key, "label": text, "completed": existing.get(key, False)})
        return normalized

    def _progress_from_checklist(self, checklist_state: list[dict]) -> int:
        if not checklist_state:
            return 0
        done = sum(1 for x in checklist_state if bool(x.get("completed")))
        return int(round((done / len(checklist_state)) * 100))

    def _templates(self) -> tuple[list[str], list[str]]:
        cfg = SettingsService(self.db).get_config()
        return cfg.onboarding_checklist_template, cfg.offboarding_checklist_template

    def list_onboarding(self):
        onb_template, _ = self._templates()
        items = (
            self.db.query(OnboardingRecord)
            .filter(OnboardingRecord.is_deleted.is_(False))
            .order_by(OnboardingRecord.created_at.desc())
            .all()
        )
        for item in items:
            item.checklist_state = self._apply_template(item.checklist_state, onb_template)
            item.progress_percent = self._progress_from_checklist(item.checklist_state)
        return items, len(items)

    def get_onboarding(self, record_id: str):
        onb_template, _ = self._templates()
        row = (
            self.db.query(OnboardingRecord)
            .filter(OnboardingRecord.id == record_id, OnboardingRecord.is_deleted.is_(False))
            .first()
        )
        if not row:
            return None
        row.checklist_state = self._apply_template(row.checklist_state, onb_template)
        row.progress_percent = self._progress_from_checklist(row.checklist_state)
        return row

    def create_onboarding(self, data: dict):
        onb_template, _ = self._templates()
        record = OnboardingRecord(**data)
        record.checklist_state = self._apply_template(None, onb_template)
        record.progress_percent = self._progress_from_checklist(record.checklist_state)
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def update_onboarding(self, record_id: str, data: dict):
        record = self.get_onboarding(record_id)
        if not record:
            return None
        for key, val in data.items():
            if val is not None:
                setattr(record, key, val)
        if "checklist_state" not in data:
            record.progress_percent = self._progress_from_checklist(record.checklist_state or [])
        record.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record

    def delete_onboarding(self, record_id: str):
        record = self.get_onboarding(record_id)
        if not record:
            return False
        record.is_deleted = True
        self.db.commit()
        return True

    def list_offboarding(self):
        _, off_template = self._templates()
        items = (
            self.db.query(OffboardingRecord)
            .filter(OffboardingRecord.is_deleted.is_(False))
            .order_by(OffboardingRecord.created_at.desc())
            .all()
        )
        for item in items:
            item.checklist_state = self._apply_template(item.checklist_state, off_template)
            item.progress_percent = self._progress_from_checklist(item.checklist_state)
        return items, len(items)

    def get_offboarding(self, record_id: str):
        _, off_template = self._templates()
        row = (
            self.db.query(OffboardingRecord)
            .filter(OffboardingRecord.id == record_id, OffboardingRecord.is_deleted.is_(False))
            .first()
        )
        if not row:
            return None
        row.checklist_state = self._apply_template(row.checklist_state, off_template)
        row.progress_percent = self._progress_from_checklist(row.checklist_state)
        return row

    def create_offboarding(self, data: dict):
        _, off_template = self._templates()
        record = OffboardingRecord(**data)
        record.checklist_state = self._apply_template(None, off_template)
        record.progress_percent = self._progress_from_checklist(record.checklist_state)
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def update_offboarding(self, record_id: str, data: dict):
        record = self.get_offboarding(record_id)
        if not record:
            return None
        for key, val in data.items():
            if val is not None:
                setattr(record, key, val)
        if "checklist_state" not in data:
            record.progress_percent = self._progress_from_checklist(record.checklist_state or [])
        record.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record

    def delete_offboarding(self, record_id: str):
        record = self.get_offboarding(record_id)
        if not record:
            return False
        record.is_deleted = True
        self.db.commit()
        return True

    def update_onboarding_checklist(self, record_id: str, checklist_state: list[dict]):
        record = self.get_onboarding(record_id)
        if not record:
            return None
        record.checklist_state = self._normalize_checklist(checklist_state)
        record.progress_percent = self._progress_from_checklist(record.checklist_state)
        record.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record

    def update_offboarding_checklist(self, record_id: str, checklist_state: list[dict]):
        record = self.get_offboarding(record_id)
        if not record:
            return None
        record.checklist_state = self._normalize_checklist(checklist_state)
        record.progress_percent = self._progress_from_checklist(record.checklist_state)
        record.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record

