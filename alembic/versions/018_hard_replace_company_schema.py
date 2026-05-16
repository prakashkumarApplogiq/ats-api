"""hard replace company schema with sample data

Revision ID: 018_hard_replace_company_schema
Revises: 017_company_jobs_industry_upgrade
Create Date: 2026-04-27
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import sqlalchemy as sa
from alembic import op


revision = "018_hard_replace_company_schema"
down_revision = "017_company_jobs_industry_upgrade"
branch_labels = None
depends_on = None


def _utcnow():
    return datetime.now(timezone.utc)


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())

    for table in [
        "tbl_company_activity",
        "tbl_company_notes",
        "tbl_company_agreements",
        "tbl_company_documents",
        "tbl_company_contacts",
        "tbl_jobs",
        "tbl_companies",
    ]:
        if table in existing:
            op.drop_table(table)

    op.create_table(
        "tbl_companies",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_company_name", sa.String(length=200), nullable=True),
        sa.Column("fld_display_name", sa.String(length=200), nullable=True),
        sa.Column("fld_company_code", sa.String(length=50), nullable=True),
        sa.Column("fld_email", sa.String(length=150), nullable=True),
        sa.Column("fld_phone", sa.String(length=20), nullable=True),
        sa.Column("fld_website", sa.Text(), nullable=True),
        sa.Column("fld_industry", sa.String(length=100), nullable=True),
        sa.Column("fld_company_size", sa.String(length=50), nullable=True),
        sa.Column("fld_founded_year", sa.Integer(), nullable=True),
        sa.Column("fld_address_line1", sa.Text(), nullable=True),
        sa.Column("fld_address_line2", sa.Text(), nullable=True),
        sa.Column("fld_city", sa.String(length=100), nullable=True),
        sa.Column("fld_state", sa.String(length=100), nullable=True),
        sa.Column("fld_country", sa.String(length=100), nullable=True),
        sa.Column("fld_pincode", sa.String(length=20), nullable=True),
        sa.Column("fld_account_manager_id", sa.Uuid(), nullable=True),
        sa.Column("fld_sales_owner_id", sa.Uuid(), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_source", sa.String(length=100), nullable=True),
        sa.Column("fld_description", sa.Text(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_companies_fld_company_code", "tbl_companies", ["fld_company_code"], unique=True)

    op.create_table(
        "tbl_company_contacts",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_company_id", sa.Uuid(), sa.ForeignKey("tbl_companies.fld_id"), nullable=False),
        sa.Column("fld_first_name", sa.String(length=100), nullable=True),
        sa.Column("fld_last_name", sa.String(length=100), nullable=True),
        sa.Column("fld_email", sa.String(length=150), nullable=True),
        sa.Column("fld_phone", sa.String(length=20), nullable=True),
        sa.Column("fld_designation", sa.String(length=150), nullable=True),
        sa.Column("fld_department", sa.String(length=100), nullable=True),
        sa.Column("fld_is_primary", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_linkedin_url", sa.Text(), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_company_contacts_company", "tbl_company_contacts", ["fld_company_id"], unique=False)

    op.create_table(
        "tbl_company_documents",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_company_id", sa.Uuid(), sa.ForeignKey("tbl_companies.fld_id"), nullable=False),
        sa.Column("fld_document_type", sa.String(length=50), nullable=True),
        sa.Column("fld_file_url", sa.Text(), nullable=True),
        sa.Column("fld_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_company_documents_company", "tbl_company_documents", ["fld_company_id"], unique=False)

    op.create_table(
        "tbl_jobs",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_company_id", sa.Uuid(), sa.ForeignKey("tbl_companies.fld_id"), nullable=True),
        sa.Column("fld_job_title", sa.String(length=200), nullable=True),
        sa.Column("fld_job_code", sa.String(length=50), nullable=True),
        sa.Column("fld_job_description", sa.Text(), nullable=True),
        sa.Column("fld_required_skills", sa.Text(), nullable=True),
        sa.Column("fld_experience_min", sa.Float(), nullable=True),
        sa.Column("fld_experience_max", sa.Float(), nullable=True),
        sa.Column("fld_ctc_min", sa.Numeric(10, 2), nullable=True),
        sa.Column("fld_ctc_max", sa.Numeric(10, 2), nullable=True),
        sa.Column("fld_location", sa.String(length=150), nullable=True),
        sa.Column("fld_employment_type", sa.String(length=50), nullable=True),
        sa.Column("fld_no_of_positions", sa.Integer(), nullable=True),
        sa.Column("fld_priority", sa.String(length=50), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_open_date", sa.Date(), nullable=True),
        sa.Column("fld_close_date", sa.Date(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_jobs_company", "tbl_jobs", ["fld_company_id"], unique=False)

    op.create_table(
        "tbl_company_agreements",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_company_id", sa.Uuid(), sa.ForeignKey("tbl_companies.fld_id"), nullable=False),
        sa.Column("fld_agreement_type", sa.String(length=50), nullable=True),
        sa.Column("fld_start_date", sa.Date(), nullable=True),
        sa.Column("fld_end_date", sa.Date(), nullable=True),
        sa.Column("fld_billing_type", sa.String(length=50), nullable=True),
        sa.Column("fld_rate", sa.Numeric(10, 2), nullable=True),
        sa.Column("fld_document_url", sa.Text(), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_company_agreements_company", "tbl_company_agreements", ["fld_company_id"], unique=False)

    op.create_table(
        "tbl_company_notes",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_company_id", sa.Uuid(), sa.ForeignKey("tbl_companies.fld_id"), nullable=False),
        sa.Column("fld_note", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_company_notes_company", "tbl_company_notes", ["fld_company_id"], unique=False)

    op.create_table(
        "tbl_company_activity",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_company_id", sa.Uuid(), sa.ForeignKey("tbl_companies.fld_id"), nullable=False),
        sa.Column("fld_action", sa.String(length=100), nullable=True),
        sa.Column("fld_description", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_company_activity_company", "tbl_company_activity", ["fld_company_id"], unique=False)

    now = _utcnow()
    industries = ["Technology", "IT Services", "Healthcare", "Finance", "Education", "Retail", "Construction", "Staffing"]
    cities = ["Bengaluru", "Mumbai", "Pune", "Chennai", "Hyderabad", "Delhi", "Noida", "Kolkata"]
    sizes = ["small", "mid", "enterprise"]
    sources = ["referral", "website", "cold call"]
    statuses = ["active", "inactive", "prospect"]

    companies_table = sa.table(
        "tbl_companies",
        sa.column("fld_id", sa.Uuid()),
        sa.column("fld_company_name", sa.String()),
        sa.column("fld_display_name", sa.String()),
        sa.column("fld_company_code", sa.String()),
        sa.column("fld_email", sa.String()),
        sa.column("fld_phone", sa.String()),
        sa.column("fld_website", sa.Text()),
        sa.column("fld_industry", sa.String()),
        sa.column("fld_company_size", sa.String()),
        sa.column("fld_founded_year", sa.Integer()),
        sa.column("fld_address_line1", sa.Text()),
        sa.column("fld_address_line2", sa.Text()),
        sa.column("fld_city", sa.String()),
        sa.column("fld_state", sa.String()),
        sa.column("fld_country", sa.String()),
        sa.column("fld_pincode", sa.String()),
        sa.column("fld_account_manager_id", sa.Uuid()),
        sa.column("fld_sales_owner_id", sa.Uuid()),
        sa.column("fld_status", sa.String()),
        sa.column("fld_source", sa.String()),
        sa.column("fld_description", sa.Text()),
        sa.column("fld_is_deleted", sa.Boolean()),
        sa.column("fld_created_at", sa.DateTime(timezone=True)),
        sa.column("fld_updated_at", sa.DateTime(timezone=True)),
    )

    company_ids: list[uuid.UUID] = []
    company_rows = []
    for i in range(1, 26):
        cid = uuid.uuid4()
        company_ids.append(cid)
        city = cities[i % len(cities)]
        industry = industries[i % len(industries)]
        company_rows.append(
            {
                "fld_id": cid,
                "fld_company_name": f"{city} {industry} Solutions {i}",
                "fld_display_name": f"{city} {industry} {i}",
                "fld_company_code": f"CMP{i:04d}",
                "fld_email": f"contact{i}@example.in",
                "fld_phone": f"+91{9000000000 + i:010d}",
                "fld_website": f"https://company{i}.example.in",
                "fld_industry": industry,
                "fld_company_size": sizes[i % len(sizes)],
                "fld_founded_year": 2000 + (i % 20),
                "fld_address_line1": f"Block {i}, Tech Park",
                "fld_address_line2": "Business District",
                "fld_city": city,
                "fld_state": "State",
                "fld_country": "India",
                "fld_pincode": f"{560000 + i}",
                "fld_account_manager_id": None,
                "fld_sales_owner_id": None,
                "fld_status": statuses[i % len(statuses)],
                "fld_source": sources[i % len(sources)],
                "fld_description": "Sample seeded company for ATS workflow validation.",
                "fld_is_deleted": False,
                "fld_created_at": now - timedelta(days=i),
                "fld_updated_at": now - timedelta(days=i),
            }
        )
    op.bulk_insert(companies_table, company_rows)

    def bulk_child(table_name: str, rows: list[dict]):
        if not rows:
            return
        cols = {k: sa.column(k) for k in rows[0].keys()}
        table = sa.table(table_name, *cols.values())
        op.bulk_insert(table, rows)

    contacts = []
    documents = []
    jobs = []
    agreements = []
    notes = []
    activity = []
    for idx, cid in enumerate(company_ids, start=1):
        for cidx in range(1, 4):
            contacts.append(
                {
                    "fld_id": uuid.uuid4(),
                    "fld_company_id": cid,
                    "fld_first_name": f"Contact{idx}{cidx}",
                    "fld_last_name": "User",
                    "fld_email": f"contact{idx}{cidx}@example.in",
                    "fld_phone": f"+91{9100000000 + idx * 10 + cidx:010d}",
                    "fld_designation": "HR Manager" if cidx == 1 else "Hiring Manager",
                    "fld_department": "HR",
                    "fld_is_primary": cidx == 1,
                    "fld_linkedin_url": f"https://linkedin.com/in/contact{idx}{cidx}",
                    "fld_status": "active",
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=idx),
                    "fld_updated_at": now - timedelta(days=idx),
                }
            )
        documents.extend(
            [
                {
                    "fld_id": uuid.uuid4(),
                    "fld_company_id": cid,
                    "fld_document_type": "NDA",
                    "fld_file_url": f"/uploads/company-docs/{cid}/nda.pdf",
                    "fld_version": 1,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=idx),
                    "fld_updated_at": now - timedelta(days=idx),
                },
                {
                    "fld_id": uuid.uuid4(),
                    "fld_company_id": cid,
                    "fld_document_type": "Contract",
                    "fld_file_url": f"/uploads/company-docs/{cid}/contract.pdf",
                    "fld_version": 1,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=idx - 1),
                    "fld_updated_at": now - timedelta(days=idx - 1),
                },
            ]
        )
        for jidx in range(1, 4):
            jobs.append(
                {
                    "fld_id": uuid.uuid4(),
                    "fld_company_id": cid,
                    "fld_job_title": f"Software Engineer {jidx}",
                    "fld_job_code": f"JOB{idx:03d}{jidx}",
                    "fld_job_description": "Develop and support enterprise applications.",
                    "fld_required_skills": "Python, FastAPI, SQL, React",
                    "fld_experience_min": 2.0 + jidx,
                    "fld_experience_max": 5.0 + jidx,
                    "fld_ctc_min": 600000 + jidx * 100000,
                    "fld_ctc_max": 1400000 + jidx * 150000,
                    "fld_location": cities[(idx + jidx) % len(cities)],
                    "fld_employment_type": "full-time" if jidx % 2 else "contract",
                    "fld_no_of_positions": 2 + jidx,
                    "fld_priority": "high" if jidx == 1 else "medium",
                    "fld_status": "open" if jidx != 3 else "on-hold",
                    "fld_open_date": date.today() - timedelta(days=idx),
                    "fld_close_date": date.today() + timedelta(days=30 + idx),
                    "fld_created_by": None,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=idx),
                    "fld_updated_at": now - timedelta(days=idx),
                }
            )
        agreements.append(
            {
                "fld_id": uuid.uuid4(),
                "fld_company_id": cid,
                "fld_agreement_type": "MSA",
                "fld_start_date": date.today() - timedelta(days=365),
                "fld_end_date": date.today() + timedelta(days=365),
                "fld_billing_type": "hourly",
                "fld_rate": 85.0 + (idx % 10),
                "fld_document_url": f"/uploads/company-docs/{cid}/msa.pdf",
                "fld_status": "active",
                "fld_is_deleted": False,
                "fld_created_at": now - timedelta(days=idx),
                "fld_updated_at": now - timedelta(days=idx),
            }
        )
        notes.append(
            {
                "fld_id": uuid.uuid4(),
                "fld_company_id": cid,
                "fld_note": "Client prefers weekly status reports and quick turnaround.",
                "fld_created_by": None,
                "fld_is_deleted": False,
                "fld_created_at": now - timedelta(days=idx),
                "fld_updated_at": now - timedelta(days=idx),
            }
        )
        activity.extend(
            [
                {
                    "fld_id": uuid.uuid4(),
                    "fld_company_id": cid,
                    "fld_action": "call",
                    "fld_description": "Initial discovery call completed.",
                    "fld_created_by": None,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=idx),
                    "fld_updated_at": now - timedelta(days=idx),
                },
                {
                    "fld_id": uuid.uuid4(),
                    "fld_company_id": cid,
                    "fld_action": "email",
                    "fld_description": "Shared requirement clarification email.",
                    "fld_created_by": None,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=idx - 1),
                    "fld_updated_at": now - timedelta(days=idx - 1),
                },
            ]
        )

    bulk_child("tbl_company_contacts", contacts)
    bulk_child("tbl_company_documents", documents)
    bulk_child("tbl_jobs", jobs)
    bulk_child("tbl_company_agreements", agreements)
    bulk_child("tbl_company_notes", notes)
    bulk_child("tbl_company_activity", activity)


def downgrade() -> None:
    for table in [
        "tbl_company_activity",
        "tbl_company_notes",
        "tbl_company_agreements",
        "tbl_jobs",
        "tbl_company_documents",
        "tbl_company_contacts",
        "tbl_companies",
    ]:
        op.drop_table(table)
