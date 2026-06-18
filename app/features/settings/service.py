from __future__ import annotations

from datetime import datetime, timezone
import json
import smtplib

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
    ("In Progress", 3, False, "sky"),
    ("Hold",       4, False, "amber"),
    ("Offered",    5, False, "fuchsia"),
    ("Onboarded",  6, True,  "emerald"),
    ("Drop",       7, False, "rose"),
]

_DEFAULT_SETTINGS = {
    "organization_name": ("HireQ", "Organization display name"),
    "website": ("https://hireq.com", "Website URL"),
    "industry": ("Technology", "Industry sector"),
    "company_size": ("51-200", "Company size range"),
    "address": ("42 Prestige Tech Park, Bengaluru, India 560103", "Office address"),
    "timezone": ("Asia/Kolkata", "Default timezone"),
    "date_format": ("DD/MM/YYYY", "Default date display format"),
    "working_days": ("Monday - Friday", "Working days"),
    "rows_per_page": ("10", "Default table page size"),
    "brand_color": ("#e07b2a", "Brand Color"),
    "logo_url": ("", "Logo URL"),
    "session_timeout_minutes": ("30", "Session timeout in minutes"),
    "default_theme": ("system", "Default theme mode"),
    "smtp_host": ("", "SMTP host"),
    "smtp_port": ("587", "SMTP port"),
    "smtp_sender_name": ("", "SMTP sender name"),
    "smtp_sender_email": ("", "SMTP sender email"),
    "smtp_app_password": ("", "SMTP app password"),
    "smtp_tls_enabled": ("true", "Enable SMTP TLS"),
    "integrations": (
        json.dumps(
            [
                {
                    "id": "calendar",
                    "name": "Calendar",
                    "description": "Interview scheduling calendar connection",
                    "status": "disconnected",
                    "action": "Configure",
                },
                {
                    "id": "email",
                    "name": "Email",
                    "description": "Email delivery provider connection",
                    "status": "disconnected",
                    "action": "Configure",
                },
                {
                    "id": "job_boards",
                    "name": "Job Boards",
                    "description": "External job board publishing connection",
                    "status": "disconnected",
                    "action": "Configure",
                },
            ]
        ),
        "Integration configuration",
    ),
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
    "team_management": (
        "[]",
        "Team management configuration",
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

        self.ensure_default_pipeline_stages()

        self.db.commit()

    def ensure_default_pipeline_stages(self) -> None:
        existing_rows = self.db.query(GlobalPipelineStage).order_by(
            GlobalPipelineStage.fld_stage_order.asc(),
            GlobalPipelineStage.fld_created_at.asc(),
        ).all()
        rows_by_name: dict[str, list[GlobalPipelineStage]] = {}
        for row in existing_rows:
            normalized = self._normalize_stage_name(row.fld_stage_name)
            if normalized != row.fld_stage_name:
                row.fld_stage_name = normalized
            rows_by_name.setdefault(normalized, []).append(row)

        for name, order, mandatory, color in _DEFAULT_STAGES:
            rows = rows_by_name.get(name, [])
            if not rows:
                self.db.add(
                    GlobalPipelineStage(
                        fld_stage_name=name,
                        fld_stage_order=order,
                        fld_is_mandatory=mandatory,
                        fld_color=color,
                    )
                )
                continue

            keeper = rows[0]
            keeper.fld_stage_order = order
            keeper.fld_is_mandatory = mandatory
            keeper.fld_color = color
            for duplicate in rows[1:]:
                self.db.delete(duplicate)

    @staticmethod
    def _normalize_stage_name(name: str | None) -> str:
        raw = (name or "").strip()
        aliases = {
            "inprogress": "In Progress",
            "in progress": "In Progress",
            "dropout": "Drop",
            "drop": "Drop",
        }
        return aliases.get(raw.lower(), raw)

    # ── Key-value settings ────────────────────────────────────────────────────

    def get_value(self, key: str, default: str | None = None) -> str | None:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
        return row.fld_value if row else default

    def get_config(self) -> SettingsConfig:
        self.seed_if_empty()
        organization_name = self.get_value("organization_name", "HireQ") or "HireQ"
        website = self.get_value("website", "https://hireq.com") or "https://hireq.com"
        industry = self.get_value("industry", "Technology") or "Technology"
        company_size = self.get_value("company_size", "51-200") or "51-200"
        address = self.get_value("address", "42 Prestige Tech Park, Bengaluru, India 560103") or "42 Prestige Tech Park, Bengaluru, India 560103"
        timezone_value = self.get_value("timezone", "Asia/Kolkata") or "Asia/Kolkata"
        date_format = self.get_value("date_format", "DD/MM/YYYY") or "DD/MM/YYYY"
        working_days = self.get_value("working_days", "Monday - Friday") or "Monday - Friday"
        rows_per_page = self._int_value("rows_per_page", 10)
        brand_color = self.get_value("brand_color", "#e07b2a") or "#e07b2a"
        logo_url = self.get_value("logo_url", "") or ""
        session_timeout_minutes = self._int_value("session_timeout_minutes", 30)
        default_theme = self.get_value("default_theme", "system") or "system"
        if default_theme not in {"light", "dark", "system"}:
            default_theme = "system"
        smtp_host = self.get_value("smtp_host", "") or ""
        smtp_port = self._int_value("smtp_port", 587)
        smtp_sender_name = self.get_value("smtp_sender_name", "") or ""
        smtp_sender_email = self.get_value("smtp_sender_email", "") or ""
        smtp_app_password = self.get_value("smtp_app_password", "") or ""
        smtp_tls_enabled = self._bool_value("smtp_tls_enabled", True)
        integrations = self._json_list("integrations")
        company_prefix = self.get_value("company_id_prefix", "CL") or "CL"
        prefix = self.get_value("job_id_prefix", "JB") or "JB"
        candidate_prefix = self.get_value("candidate_id_prefix", "CA") or "CA"
        requisition_prefix = self.get_value("requisition_id_prefix", "RQ") or "RQ"
        company_digits = self._int_value("company_id_digits", 3)
        digits = self._int_value("job_id_digits", 4)
        candidate_digits = self._int_value("candidate_id_digits", 4)
        requisition_digits = self._int_value("requisition_id_digits", 4)
        onb_template_raw = self.get_value("onboarding_checklist_template", "[]") or "[]"
        off_template_raw = self.get_value("offboarding_checklist_template", "[]") or "[]"
        team_management_raw = self.get_value("team_management", "[]") or "[]"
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
        try:
            team_management = json.loads(team_management_raw)
            if not isinstance(team_management, list):
                team_management = []
        except Exception:
            team_management = []
        return SettingsConfig(
            organization_name=organization_name,
            website=website,
            industry=industry,
            company_size=company_size,
            address=address,
            timezone=timezone_value,
            date_format=date_format,
            working_days=working_days,
            rows_per_page=rows_per_page,
            brand_color=brand_color,
            logo_url=logo_url,
            session_timeout_minutes=session_timeout_minutes,
            default_theme=default_theme,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_sender_name=smtp_sender_name,
            smtp_sender_email=smtp_sender_email,
            smtp_app_password="********" if smtp_app_password else "",
            smtp_tls_enabled=smtp_tls_enabled,
            integrations=[x for x in integrations if isinstance(x, dict)],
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
            team_management=[x for x in team_management if isinstance(x, dict)],
        )

    def put_config(self, config: SettingsConfig) -> SettingsConfig:
        self._upsert("organization_name", str(config.organization_name))
        self._upsert("website", str(config.website))
        self._upsert("industry", str(config.industry))
        self._upsert("company_size", str(config.company_size))
        self._upsert("address", str(config.address))
        self._upsert("timezone", str(config.timezone))
        self._upsert("date_format", str(config.date_format))
        self._upsert("working_days", str(config.working_days))
        self._upsert("rows_per_page", str(config.rows_per_page))
        self._upsert("brand_color", str(config.brand_color))
        self._upsert("logo_url", str(config.logo_url))
        self._upsert("session_timeout_minutes", str(config.session_timeout_minutes))
        self._upsert("default_theme", str(config.default_theme))
        self._upsert("smtp_host", str(config.smtp_host))
        self._upsert("smtp_port", str(config.smtp_port))
        self._upsert("smtp_sender_name", str(config.smtp_sender_name))
        self._upsert("smtp_sender_email", str(config.smtp_sender_email))
        if config.smtp_app_password and config.smtp_app_password != "********":
            self._upsert("smtp_app_password", str(config.smtp_app_password))
        elif not self.get_value("smtp_app_password", ""):
            self._upsert("smtp_app_password", "")
        self._upsert("smtp_tls_enabled", "true" if config.smtp_tls_enabled else "false")
        self._upsert("integrations", json.dumps(config.integrations))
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
        self._upsert("team_management", json.dumps(config.team_management))
        self.db.commit()
        return self.get_config()

    def test_smtp_connection(self) -> tuple[bool, str]:
        self.seed_if_empty()
        host = self.get_value("smtp_host", "") or ""
        port = self._int_value("smtp_port", 587)
        sender_email = self.get_value("smtp_sender_email", "") or ""
        app_password = self.get_value("smtp_app_password", "") or ""
        tls_enabled = self._bool_value("smtp_tls_enabled", True)
        if not host or not sender_email or not app_password:
            return False, "SMTP host, sender email, and app password are required."
        try:
            with smtplib.SMTP(host, port, timeout=12) as client:
                client.ehlo()
                if tls_enabled:
                    client.starttls()
                    client.ehlo()
                client.login(sender_email, app_password)
            return True, "SMTP connection authenticated successfully."
        except Exception as exc:
            return False, f"SMTP connection failed: {exc}"

    def _int_value(self, key: str, default: int) -> int:
        raw = self.get_value(key, str(default)) or str(default)
        try:
            return int(raw)
        except ValueError:
            return default

    def _bool_value(self, key: str, default: bool) -> bool:
        raw = (self.get_value(key, "true" if default else "false") or "").strip().lower()
        if raw in {"1", "true", "yes", "on"}:
            return True
        if raw in {"0", "false", "no", "off"}:
            return False
        return default

    def _json_list(self, key: str) -> list:
        raw = self.get_value(key, "[]") or "[]"
        try:
            value = json.loads(raw)
            return value if isinstance(value, list) else []
        except Exception:
            return []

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
        stage_name = self._normalize_stage_name(body.fld_stage_name)
        existing = self.db.query(GlobalPipelineStage).filter(GlobalPipelineStage.fld_stage_name == stage_name).first()
        if existing:
            raise ValueError(f"Pipeline stage already exists: {stage_name}")
        stage = GlobalPipelineStage(
            fld_stage_name=stage_name,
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
        if "fld_stage_name" in data and data["fld_stage_name"] is not None:
            stage_name = self._normalize_stage_name(data["fld_stage_name"])
            duplicate = (
                self.db.query(GlobalPipelineStage)
                .filter(
                    GlobalPipelineStage.fld_stage_name == stage_name,
                    GlobalPipelineStage.fld_id != stage.fld_id,
                )
                .first()
            )
            if duplicate:
                raise ValueError(f"Pipeline stage already exists: {stage_name}")
            data["fld_stage_name"] = stage_name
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
        "job_created": True,
        "requisition_submitted": True,
        "requisition_approved": True,
        "candidate_progress": True,
        "team_assigned": True,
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
