from __future__ import annotations

from datetime import date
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

    def seed_if_empty(self) -> None:
        if self.db.query(OnboardingRecord).count() == 0:
            demo = [
                ("Wade Warren", "Junior Web Designer", "TechWorld Inc", date(2026, 5, 1), 50, "In Progress", "Sofia Mendez"),
                ("Darlene Robertson", "Data Analyst", "FinServe Partners", date(2026, 5, 1), 25, "Pending", "Sofia Mendez"),
                ("Kristin Watson", "Marketing Specialist", "HealthFirst", date(2026, 4, 22), 100, "Completed", "Sofia Mendez"),
                ("Jerome Bell", "Backend Developer", "GalBo Solutions", date(2026, 5, 5), 35, "In Progress", "Sofia Mendez"),
            ]
            for name, role, company, joining, progress, status, owner in demo:
                self.db.add(
                    OnboardingRecord(
                        candidate_name=name,
                        role=role,
                        company=company,
                        joining_date=joining,
                        progress_percent=progress,
                        status=status,
                        hr_owner=owner,
                        checklist_state=None,
                    )
                )
            self.db.commit()

        if self.db.query(OffboardingRecord).count() == 0:
            demo2 = [
                ("Ronald Richards", "DevOps Engineer", "CloudOps Amsterdam", date(2026, 4, 30), "Resignation", 30, "In Progress", "Yes"),
                ("Guy Hawkins", "Full Stack Developer", "WebDev Studio Amsterdam", date(2026, 3, 31), "Contract End", 100, "Completed", "N/A"),
                ("Esther Howard", "Product Designer", "Tech Corp Amsterdam", date(2026, 5, 10), "Resignation", 14, "Pending", "No"),
            ]
            for name, role, company, exit_date, reason, progress, status, rehire in demo2:
                self.db.add(
                    OffboardingRecord(
                        employee_name=name,
                        role=role,
                        company=company,
                        exit_date=exit_date,
                        reason=reason,
                        progress_percent=progress,
                        status=status,
                        rehire_eligible=rehire,
                        checklist_state=None,
                    )
                )
            self.db.commit()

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

