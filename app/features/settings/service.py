from __future__ import annotations

from datetime import datetime, timezone
import json

from sqlalchemy.orm import Session

from app.features.settings.models import GlobalPipelineStage, SystemSetting
from app.features.settings.schemas import (
    PipelineStageCreate,
    PipelineStageUpdate,
    SettingsConfig,
)

_DEFAULT_STAGES = [
    ("Sourced",    1, True,  "violet"),
    ("Screened",   2, True,  "blue"),
    ("InProgress", 3, False, "sky"),
    ("Hold",       4, False, "amber"),
    ("Offered",    5, False, "fuchsia"),
    ("Onboarded",  6, True,  "emerald"),
    ("Dropout",    7, False, "rose"),
]

_DEFAULT_SETTINGS = {
    "company_id_prefix": ("CL", "Prefix used when auto-generating a Company ID"),
    "company_id_digits": ("3", "Zero-padded digit count for the numeric part of a Company ID"),
    "job_id_prefix": ("JB", "Prefix used when auto-generating a Job ID"),
    "job_id_digits": ("4", "Zero-padded digit count for the numeric part of a Job ID"),
    "candidate_id_prefix": ("CA", "Prefix used when auto-generating a Candidate ID"),
    "candidate_id_digits": ("4", "Zero-padded digit count for the numeric part of a Candidate ID"),
    "requisition_id_prefix": ("RQ", "Prefix used when auto-generating a Requisition ID"),
    "requisition_id_digits": ("4", "Zero-padded digit count for the numeric part of a Requisition ID"),
    "onboarding_checklist_template": (
        json.dumps(
            [
                "Offer letter signed",
                "ID proof received",
                "Address proof received",
                "IT equipment provisioned",
                "Email account created",
                "System access configured",
                "Buddy assigned",
                "Onboarding orientation scheduled",
                "Bank details collected",
                "NDA signed",
            ]
        ),
        "Global onboarding checklist template",
    ),
    "offboarding_checklist_template": (
        json.dumps(
            [
                "Resignation letter received",
                "Exit interview completed",
                "Knowledge transfer initiated",
                "Laptop returned",
                "Access cards returned",
                "Email access revoked",
                "VPN access revoked",
                "ATS access revoked",
                "Final settlement processed",
                "Experience letter issued",
            ]
        ),
        "Global offboarding checklist template",
    ),
}


class SettingsService:
    def __init__(self, db: Session):
        self.db = db

    # ── Seed ──────────────────────────────────────────────────────────────────

    def seed_if_empty(self) -> None:
        for key, (value, description) in _DEFAULT_SETTINGS.items():
            existing = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
            if not existing:
                self.db.add(
                    SystemSetting(
                        fld_key=key,
                        fld_value=value,
                        fld_description=description,
                        fld_updated_at=datetime.now(timezone.utc),
                    )
                )

        stage_count = self.db.query(GlobalPipelineStage).count()
        if stage_count == 0:
            for name, order, mandatory, color in _DEFAULT_STAGES:
                self.db.add(
                    GlobalPipelineStage(
                        fld_stage_name=name,
                        fld_stage_order=order,
                        fld_is_mandatory=mandatory,
                        fld_color=color,
                    )
                )

        self.db.commit()

    # ── Key-value settings ────────────────────────────────────────────────────

    def get_value(self, key: str, default: str | None = None) -> str | None:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
        return row.fld_value if row else default

    def get_config(self) -> SettingsConfig:
        self.seed_if_empty()
        company_prefix = self.get_value("company_id_prefix", "CL") or "CL"
        company_digits_str = self.get_value("company_id_digits", "3") or "3"
        prefix = self.get_value("job_id_prefix", "JB") or "JB"
        digits_str = self.get_value("job_id_digits", "4") or "4"
        candidate_prefix = self.get_value("candidate_id_prefix", "CA") or "CA"
        candidate_digits_str = self.get_value("candidate_id_digits", "4") or "4"
        requisition_prefix = self.get_value("requisition_id_prefix", "RQ") or "RQ"
        requisition_digits_str = self.get_value("requisition_id_digits", "4") or "4"
        try:
            company_digits = int(company_digits_str)
        except ValueError:
            company_digits = 3
        try:
            digits = int(digits_str)
        except ValueError:
            digits = 4
        try:
            candidate_digits = int(candidate_digits_str)
        except ValueError:
            candidate_digits = 4
        try:
            requisition_digits = int(requisition_digits_str)
        except ValueError:
            requisition_digits = 4
        onb_template_raw = self.get_value("onboarding_checklist_template", "[]") or "[]"
        off_template_raw = self.get_value("offboarding_checklist_template", "[]") or "[]"
        try:
            onb_template = json.loads(onb_template_raw)
            if not isinstance(onb_template, list):
                onb_template = []
        except Exception:
            onb_template = []
        try:
            off_template = json.loads(off_template_raw)
            if not isinstance(off_template, list):
                off_template = []
        except Exception:
            off_template = []
        return SettingsConfig(
            company_id_prefix=company_prefix,
            company_id_digits=company_digits,
            job_id_prefix=prefix,
            job_id_digits=digits,
            candidate_id_prefix=candidate_prefix,
            candidate_id_digits=candidate_digits,
            requisition_id_prefix=requisition_prefix,
            requisition_id_digits=requisition_digits,
            onboarding_checklist_template=[str(x).strip() for x in onb_template if str(x).strip()],
            offboarding_checklist_template=[str(x).strip() for x in off_template if str(x).strip()],
        )

    def put_config(self, config: SettingsConfig) -> SettingsConfig:
        self._upsert("company_id_prefix", str(config.company_id_prefix))
        self._upsert("company_id_digits", str(config.company_id_digits))
        self._upsert("job_id_prefix", str(config.job_id_prefix))
        self._upsert("job_id_digits", str(config.job_id_digits))
        self._upsert("candidate_id_prefix", str(config.candidate_id_prefix))
        self._upsert("candidate_id_digits", str(config.candidate_id_digits))
        self._upsert("requisition_id_prefix", str(config.requisition_id_prefix))
        self._upsert("requisition_id_digits", str(config.requisition_id_digits))
        self._upsert("onboarding_checklist_template", json.dumps(config.onboarding_checklist_template))
        self._upsert("offboarding_checklist_template", json.dumps(config.offboarding_checklist_template))
        self.db.commit()
        return self.get_config()

    def _upsert(self, key: str, value: str) -> None:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
        if row:
            row.fld_value = value
            row.fld_updated_at = datetime.now(timezone.utc)
        else:
            self.db.add(
                SystemSetting(
                    fld_key=key,
                    fld_value=value,
                    fld_updated_at=datetime.now(timezone.utc),
                )
            )

    # ── Pipeline stages ───────────────────────────────────────────────────────

    def list_stages(self) -> tuple[list[GlobalPipelineStage], int]:
        self.seed_if_empty()
        rows = (
            self.db.query(GlobalPipelineStage)
            .order_by(GlobalPipelineStage.fld_stage_order.asc(), GlobalPipelineStage.fld_stage_name.asc())
            .all()
        )
        return rows, len(rows)

    def create_stage(self, body: PipelineStageCreate) -> GlobalPipelineStage:
        stage = GlobalPipelineStage(
            fld_stage_name=body.fld_stage_name,
            fld_stage_order=body.fld_stage_order,
            fld_is_mandatory=body.fld_is_mandatory,
            fld_color=body.fld_color,
            fld_created_at=datetime.now(timezone.utc),
        )
        self.db.add(stage)
        self.db.commit()
        self.db.refresh(stage)
        return stage

    def get_stage(self, stage_id: str) -> GlobalPipelineStage | None:
        return self.db.query(GlobalPipelineStage).filter(GlobalPipelineStage.fld_id == stage_id).first()

    def update_stage(self, stage: GlobalPipelineStage, body: PipelineStageUpdate) -> GlobalPipelineStage:
        data = body.model_dump(exclude_unset=True)
        for k, v in data.items():
            setattr(stage, k, v)
        self.db.commit()
        self.db.refresh(stage)
        return stage

    def delete_stage(self, stage: GlobalPipelineStage) -> None:
        self.db.delete(stage)
        self.db.commit()

    # ── Notification preferences ──────────────────────────────────────────────

    _NOTIF_KEY = "notification_preferences"
    _DEFAULT_NOTIF = {
        "new_application": True,
        "interview_scheduled": True,
        "offer_sent": True,
        "job_expiring": True,
        "candidate_hired": False,
        "task_assigned": True,
        "task_approved": False,
    }

    def get_notifications(self) -> dict:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == self._NOTIF_KEY).first()
        if row:
            try:
                return json.loads(row.fld_value)
            except Exception:
                return dict(self._DEFAULT_NOTIF)
        return dict(self._DEFAULT_NOTIF)

    def put_notifications(self, prefs: dict) -> dict:
        self._upsert(self._NOTIF_KEY, json.dumps(prefs))
        self.db.commit()
        return self.get_notifications()
