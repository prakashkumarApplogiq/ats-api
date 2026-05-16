from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.features.companies.models import (
    Company,
    CompanyActivity,
    CompanyAgreement,
    CompanyContact,
    CompanyDocument,
    CompanyNote,
)
from app.features.settings.models import SystemSetting
from app.features.companies.schemas import (
    CompanyActivityCreate,
    CompanyAgreementCreate,
    CompanyContactCreate,
    CompanyCreate,
    CompanyDocumentCreate,
    CompanyNoteCreate,
    CompanyUpdate,
)


class CompanyService:
    def __init__(self, db: Session):
        self.db = db

    def seed_if_empty(self) -> None:
        return

    def list(
        self,
        search: str | None,
        city: str | None,
        industry: str | None,
        status: str | None,
        sort_by: str | None,
        sort_order: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Company], int]:
        stmt = self.db.query(Company).filter(Company.fld_is_deleted.is_(False))
        if search:
            like = f"%{search.lower()}%"
            stmt = stmt.filter(
                func.lower(func.coalesce(Company.fld_company_name, "")).like(like)
                | func.lower(func.coalesce(Company.fld_display_name, "")).like(like)
                | func.lower(func.coalesce(Company.fld_company_code, "")).like(like)
            )
        if city:
            stmt = stmt.filter(func.lower(func.coalesce(Company.fld_city, "")).like(f"%{city.lower()}%"))
        if industry:
            stmt = stmt.filter(func.lower(func.coalesce(Company.fld_industry, "")) == industry.lower())
        if status:
            stmt = stmt.filter(func.lower(func.coalesce(Company.fld_status, "")) == status.lower())
        total = stmt.count()
        sort_map = {
            "fld_company_code": Company.fld_company_code,
            "fld_company_name": Company.fld_company_name,
            "fld_created_at": Company.fld_created_at,
        }
        column = sort_map.get((sort_by or "").strip(), Company.fld_created_at)
        desc = (sort_order or "desc").lower() != "asc"
        order_expr = column.desc() if desc else column.asc()
        items = stmt.order_by(order_expr, Company.fld_created_at.desc()).offset(offset).limit(limit).all()
        return items, total

    def get(self, company_id):
        return (
            self.db.query(Company)
            .filter(Company.fld_id == company_id, Company.fld_is_deleted.is_(False))
            .first()
        )

    def create(self, body: CompanyCreate) -> Company:
        now = datetime.now(timezone.utc)
        data = body.model_dump()
        data["fld_company_code"] = self._next_company_code()
        company = Company(**data)
        company.fld_created_at = now
        company.fld_updated_at = now
        company.fld_is_deleted = False
        self.db.add(company)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Company code already exists")
        self.db.refresh(company)
        return company

    def update(self, company: Company, body: CompanyUpdate) -> Company:
        data = body.model_dump(exclude_unset=True)
        if "fld_company_code" in data:
            data.pop("fld_company_code", None)
        for k, v in data.items():
            setattr(company, k, v)
        company.fld_updated_at = datetime.now(timezone.utc)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ValueError("Company code already exists")
        self.db.refresh(company)
        return company

    def delete(self, company: Company) -> None:
        company.fld_is_deleted = True
        company.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    def _next_company_code(self) -> str:
        prefix = self._get_setting("company_id_prefix", "CL").upper().strip() or "CL"
        try:
            digits = int(self._get_setting("company_id_digits", "3"))
        except ValueError:
            digits = 3
        seq = self.db.query(Company).count() + 1
        while True:
            candidate = f"{prefix}{seq:0{digits}d}"
            exists = self.db.query(Company).filter(Company.fld_company_code == candidate).first()
            if not exists:
                return candidate
            seq += 1

    def _get_setting(self, key: str, default: str) -> str:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
        return (row.fld_value or default) if row else default

    def list_contacts(self, company_id) -> list[CompanyContact]:
        return (
            self.db.query(CompanyContact)
            .filter(CompanyContact.fld_company_id == company_id, CompanyContact.fld_is_deleted.is_(False))
            .order_by(CompanyContact.fld_created_at.desc())
            .all()
        )

    def add_contact(self, company_id, body: CompanyContactCreate) -> CompanyContact:
        now = datetime.now(timezone.utc)
        row = CompanyContact(fld_company_id=company_id, **body.model_dump())
        row.fld_created_at = now
        row.fld_updated_at = now
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_contact(self, company_id, contact_id) -> CompanyContact | None:
        return (
            self.db.query(CompanyContact)
            .filter(
                CompanyContact.fld_id == contact_id,
                CompanyContact.fld_company_id == company_id,
                CompanyContact.fld_is_deleted.is_(False),
            )
            .first()
        )

    def update_contact(self, row: CompanyContact, body: CompanyContactCreate) -> CompanyContact:
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_contact(self, row: CompanyContact) -> None:
        row.fld_is_deleted = True
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    def list_documents(self, company_id) -> list[CompanyDocument]:
        return (
            self.db.query(CompanyDocument)
            .filter(CompanyDocument.fld_company_id == company_id, CompanyDocument.fld_is_deleted.is_(False))
            .order_by(CompanyDocument.fld_created_at.desc())
            .all()
        )

    def add_document(self, company_id, body: CompanyDocumentCreate) -> CompanyDocument:
        now = datetime.now(timezone.utc)
        row = CompanyDocument(fld_company_id=company_id, **body.model_dump())
        row.fld_created_at = now
        row.fld_updated_at = now
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def add_document_upload(
        self,
        company_id,
        *,
        filename: str,
        file_bytes: bytes,
        document_type: str | None,
        version: int | None,
    ) -> CompanyDocument:
        uploads_root = Path(os.getenv("ATS_STORAGE_PATH") or (Path.cwd() / "uploads"))
        docs_dir = uploads_root / "company-documents"
        docs_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        safe_name = filename.replace("\\", "_").replace("/", "_")
        storage_path = docs_dir / f"{company_id}_{ts}_{safe_name}"
        storage_path.write_bytes(file_bytes)
        body = CompanyDocumentCreate(
            fld_document_type=(document_type or "").strip() or "Other",
            fld_file_url=str(storage_path),
            fld_version=version or 1,
        )
        return self.add_document(company_id, body)

    def get_document(self, company_id, document_id) -> CompanyDocument | None:
        return (
            self.db.query(CompanyDocument)
            .filter(
                CompanyDocument.fld_id == document_id,
                CompanyDocument.fld_company_id == company_id,
                CompanyDocument.fld_is_deleted.is_(False),
            )
            .first()
        )

    def update_document(self, row: CompanyDocument, body: CompanyDocumentCreate) -> CompanyDocument:
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(row)
        return row

    def update_document_upload(
        self,
        row: CompanyDocument,
        *,
        filename: str | None,
        file_bytes: bytes | None,
        document_type: str | None,
        version: int | None,
    ) -> CompanyDocument:
        if filename and file_bytes is not None:
            uploads_root = Path(os.getenv("ATS_STORAGE_PATH") or (Path.cwd() / "uploads"))
            docs_dir = uploads_root / "company-documents"
            docs_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            safe_name = filename.replace("\\", "_").replace("/", "_")
            storage_path = docs_dir / f"{row.fld_company_id}_{ts}_{safe_name}"
            storage_path.write_bytes(file_bytes)
            row.fld_file_url = str(storage_path)
        if document_type is not None:
            row.fld_document_type = (document_type or "").strip() or row.fld_document_type
        if version is not None:
            row.fld_version = version
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_document(self, row: CompanyDocument) -> None:
        row.fld_is_deleted = True
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    def list_agreements(self, company_id) -> list[CompanyAgreement]:
        return (
            self.db.query(CompanyAgreement)
            .filter(CompanyAgreement.fld_company_id == company_id, CompanyAgreement.fld_is_deleted.is_(False))
            .order_by(CompanyAgreement.fld_created_at.desc())
            .all()
        )

    def add_agreement(self, company_id, body: CompanyAgreementCreate) -> CompanyAgreement:
        now = datetime.now(timezone.utc)
        row = CompanyAgreement(fld_company_id=company_id, **body.model_dump())
        row.fld_created_at = now
        row.fld_updated_at = now
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_agreement(self, company_id, agreement_id) -> CompanyAgreement | None:
        return (
            self.db.query(CompanyAgreement)
            .filter(
                CompanyAgreement.fld_id == agreement_id,
                CompanyAgreement.fld_company_id == company_id,
                CompanyAgreement.fld_is_deleted.is_(False),
            )
            .first()
        )

    def update_agreement(self, row: CompanyAgreement, body: CompanyAgreementCreate) -> CompanyAgreement:
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_agreement(self, row: CompanyAgreement) -> None:
        row.fld_is_deleted = True
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    def list_notes(self, company_id) -> list[CompanyNote]:
        return (
            self.db.query(CompanyNote)
            .filter(CompanyNote.fld_company_id == company_id, CompanyNote.fld_is_deleted.is_(False))
            .order_by(CompanyNote.fld_created_at.desc())
            .all()
        )

    def add_note(self, company_id, body: CompanyNoteCreate) -> CompanyNote:
        now = datetime.now(timezone.utc)
        row = CompanyNote(fld_company_id=company_id, **body.model_dump())
        row.fld_created_at = now
        row.fld_updated_at = now
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_note(self, company_id, note_id) -> CompanyNote | None:
        return (
            self.db.query(CompanyNote)
            .filter(
                CompanyNote.fld_id == note_id,
                CompanyNote.fld_company_id == company_id,
                CompanyNote.fld_is_deleted.is_(False),
            )
            .first()
        )

    def update_note(self, row: CompanyNote, body: CompanyNoteCreate) -> CompanyNote:
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_note(self, row: CompanyNote) -> None:
        row.fld_is_deleted = True
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    def list_activity(self, company_id) -> list[CompanyActivity]:
        return (
            self.db.query(CompanyActivity)
            .filter(CompanyActivity.fld_company_id == company_id, CompanyActivity.fld_is_deleted.is_(False))
            .order_by(CompanyActivity.fld_created_at.desc())
            .all()
        )

    def add_activity(self, company_id, body: CompanyActivityCreate) -> CompanyActivity:
        now = datetime.now(timezone.utc)
        row = CompanyActivity(fld_company_id=company_id, **body.model_dump())
        row.fld_created_at = now
        row.fld_updated_at = now
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_activity(self, company_id, activity_id) -> CompanyActivity | None:
        return (
            self.db.query(CompanyActivity)
            .filter(
                CompanyActivity.fld_id == activity_id,
                CompanyActivity.fld_company_id == company_id,
                CompanyActivity.fld_is_deleted.is_(False),
            )
            .first()
        )

    def update_activity(self, row: CompanyActivity, body: CompanyActivityCreate) -> CompanyActivity:
        for k, v in body.model_dump(exclude_unset=True).items():
            setattr(row, k, v)
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_activity(self, row: CompanyActivity) -> None:
        row.fld_is_deleted = True
        row.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

