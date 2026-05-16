from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CompanyBase(BaseModel):
    fld_company_name: str | None = Field(default=None, max_length=200)
    fld_display_name: str | None = Field(default=None, max_length=200)
    fld_email: str | None = Field(default=None, max_length=150)
    fld_phone: str | None = Field(default=None, max_length=20)
    fld_website: str | None = None
    fld_industry: str | None = Field(default=None, max_length=100)
    fld_company_size: str | None = Field(default=None, max_length=50)
    fld_founded_year: int | None = None
    fld_address_line1: str | None = None
    fld_address_line2: str | None = None
    fld_city: str | None = Field(default=None, max_length=100)
    fld_state: str | None = Field(default=None, max_length=100)
    fld_country: str | None = Field(default=None, max_length=100)
    fld_pincode: str | None = Field(default=None, max_length=20)
    fld_account_manager_id: UUID | None = None
    fld_sales_owner_id: UUID | None = None
    fld_status: str | None = Field(default=None, max_length=50)
    fld_source: str | None = Field(default=None, max_length=100)
    fld_description: str | None = None


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(CompanyBase):
    pass


class CompanyOut(CompanyBase):
    model_config = {"from_attributes": True}

    fld_id: UUID
    fld_company_code: str | None = None
    fld_created_at: datetime
    fld_updated_at: datetime


class CompanyList(BaseModel):
    model_config = {"from_attributes": True}

    data: list[CompanyOut]
    total: int


class CompanyContactBase(BaseModel):
    fld_first_name: str | None = None
    fld_last_name: str | None = None
    fld_email: str | None = None
    fld_phone: str | None = None
    fld_designation: str | None = None
    fld_department: str | None = None
    fld_is_primary: bool = False
    fld_linkedin_url: str | None = None
    fld_status: str | None = None


class CompanyContactCreate(CompanyContactBase):
    pass


class CompanyContactOut(CompanyContactBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_company_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class CompanyDocumentBase(BaseModel):
    fld_document_type: str | None = None
    fld_file_url: str | None = None
    fld_version: int = 1


class CompanyDocumentCreate(CompanyDocumentBase):
    pass


class CompanyDocumentOut(CompanyDocumentBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_company_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class CompanyAgreementBase(BaseModel):
    fld_agreement_type: str | None = None
    fld_start_date: date | None = None
    fld_end_date: date | None = None
    fld_billing_type: str | None = None
    fld_rate: float | None = None
    fld_document_url: str | None = None
    fld_status: str | None = None


class CompanyAgreementCreate(CompanyAgreementBase):
    pass


class CompanyAgreementOut(CompanyAgreementBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_company_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class CompanyNoteBase(BaseModel):
    fld_note: str | None = None
    fld_created_by: UUID | None = None


class CompanyNoteCreate(CompanyNoteBase):
    pass


class CompanyNoteOut(CompanyNoteBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_company_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime


class CompanyActivityBase(BaseModel):
    fld_action: str | None = None
    fld_description: str | None = None
    fld_created_by: UUID | None = None


class CompanyActivityCreate(CompanyActivityBase):
    pass


class CompanyActivityOut(CompanyActivityBase):
    model_config = {"from_attributes": True}
    fld_id: UUID
    fld_company_id: UUID
    fld_created_at: datetime
    fld_updated_at: datetime

