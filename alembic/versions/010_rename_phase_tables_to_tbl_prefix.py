"""rename phase tables to tbl_*/fld_* format

Renames:
- audit_logs -> tbl_audit_logs
- companies -> tbl_companies
- jobs -> tbl_jobs
- hr_onboarding -> tbl_hr_onboarding
- hr_offboarding -> tbl_hr_offboarding
- requisitions -> tbl_requisitions

Also adds standard columns:
- fld_is_deleted (bool, default false)
- fld_updated_at (timestamptz, default now)

Revision ID: 010_rename_phase_tables_to_tbl_prefix
Revises: 009_add_candidate_source_field
Create Date: 2026-04-26
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "010_rename_phase_tables_to_tbl_prefix"
down_revision = "009_add_candidate_source_field"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    if getattr(conn.dialect, "name", "") != "postgresql":
        # This migration is intended for Postgres only.
        return

    # ----------------
    # companies -> tbl_companies
    # ----------------
    op.execute(sa.text('alter table if exists companies rename to tbl_companies'))
    op.execute(sa.text('alter table if exists tbl_companies rename column id to fld_id'))
    op.execute(sa.text('alter table if exists tbl_companies rename column code to fld_code'))
    op.execute(sa.text('alter table if exists tbl_companies rename column name to fld_name'))
    op.execute(sa.text('alter table if exists tbl_companies rename column email to fld_email'))
    op.execute(sa.text('alter table if exists tbl_companies rename column industry to fld_industry'))
    op.execute(sa.text('alter table if exists tbl_companies rename column location to fld_location'))
    op.execute(sa.text('alter table if exists tbl_companies rename column job_posts to fld_job_posts'))
    op.execute(sa.text('alter table if exists tbl_companies rename column subscription to fld_subscription'))
    op.execute(sa.text('alter table if exists tbl_companies rename column status to fld_status'))
    op.execute(sa.text('alter table if exists tbl_companies rename column created_at to fld_created_at'))

    op.execute(sa.text("alter table if exists tbl_companies add column if not exists fld_is_deleted boolean not null default false"))
    op.execute(sa.text("alter table if exists tbl_companies add column if not exists fld_updated_at timestamptz not null default now()"))
    op.execute(sa.text("update tbl_companies set fld_updated_at = coalesce(fld_updated_at, fld_created_at, now())"))

    # rename indexes (best-effort)
    op.execute(sa.text('alter index if exists ix_companies_code rename to ix_tbl_companies_fld_code'))
    op.execute(sa.text('alter index if exists ix_companies_name rename to ix_tbl_companies_fld_name'))

    # ----------------
    # jobs -> tbl_jobs
    # ----------------
    # Drop FK first (old companies table name)
    op.execute(sa.text("alter table if exists jobs drop constraint if exists jobs_company_id_fkey"))
    op.execute(sa.text('alter table if exists jobs rename to tbl_jobs'))

    op.execute(sa.text('alter table if exists tbl_jobs rename column id to fld_id'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column code to fld_code'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column title to fld_title'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column company_name to fld_company_name'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column location to fld_location'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column job_type to fld_job_type'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column openings_total to fld_openings_total'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column openings_filled to fld_openings_filled'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column priority to fld_priority'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column status to fld_status'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column deadline to fld_deadline'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column company_id to fld_company_id'))
    op.execute(sa.text('alter table if exists tbl_jobs rename column created_at to fld_created_at'))

    op.execute(sa.text("alter table if exists tbl_jobs add column if not exists fld_is_deleted boolean not null default false"))
    op.execute(sa.text("alter table if exists tbl_jobs add column if not exists fld_updated_at timestamptz not null default now()"))
    op.execute(sa.text("update tbl_jobs set fld_updated_at = coalesce(fld_updated_at, fld_created_at, now())"))

    # Re-add FK to tbl_companies
    op.execute(
        sa.text(
            """
            alter table tbl_jobs
            add constraint fk_tbl_jobs_company
            foreign key (fld_company_id) references tbl_companies(fld_id)
            """
        )
    )

    op.execute(sa.text('alter index if exists ix_jobs_code rename to ix_tbl_jobs_fld_code'))
    op.execute(sa.text('alter index if exists ix_jobs_title rename to ix_tbl_jobs_fld_title'))

    # ----------------
    # hr tables
    # ----------------
    op.execute(sa.text('alter table if exists hr_onboarding rename to tbl_hr_onboarding'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column id to fld_id'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column candidate_name to fld_candidate_name'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column role to fld_role'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column company to fld_company'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column joining_date to fld_joining_date'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column progress_percent to fld_progress_percent'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column status to fld_status'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column hr_owner to fld_hr_owner'))
    op.execute(sa.text('alter table if exists tbl_hr_onboarding rename column created_at to fld_created_at'))
    op.execute(sa.text("alter table if exists tbl_hr_onboarding add column if not exists fld_is_deleted boolean not null default false"))
    op.execute(sa.text("alter table if exists tbl_hr_onboarding add column if not exists fld_updated_at timestamptz not null default now()"))
    op.execute(sa.text("update tbl_hr_onboarding set fld_updated_at = coalesce(fld_updated_at, fld_created_at, now())"))

    op.execute(sa.text('alter table if exists hr_offboarding rename to tbl_hr_offboarding'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column id to fld_id'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column employee_name to fld_employee_name'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column role to fld_role'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column company to fld_company'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column exit_date to fld_exit_date'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column reason to fld_reason'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column progress_percent to fld_progress_percent'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column status to fld_status'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column rehire_eligible to fld_rehire_eligible'))
    op.execute(sa.text('alter table if exists tbl_hr_offboarding rename column created_at to fld_created_at'))
    op.execute(sa.text("alter table if exists tbl_hr_offboarding add column if not exists fld_is_deleted boolean not null default false"))
    op.execute(sa.text("alter table if exists tbl_hr_offboarding add column if not exists fld_updated_at timestamptz not null default now()"))
    op.execute(sa.text("update tbl_hr_offboarding set fld_updated_at = coalesce(fld_updated_at, fld_created_at, now())"))

    # ----------------
    # requisitions -> tbl_requisitions
    # ----------------
    op.execute(sa.text('alter table if exists requisitions rename to tbl_requisitions'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column id to fld_id'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column code to fld_code'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column role to fld_role'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column dept to fld_dept'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column company to fld_company'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column recruiter to fld_recruiter'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column status to fld_status'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column priority to fld_priority'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column days_open to fld_days_open'))
    op.execute(sa.text('alter table if exists tbl_requisitions rename column created_at to fld_created_at'))
    op.execute(sa.text("alter table if exists tbl_requisitions add column if not exists fld_is_deleted boolean not null default false"))
    op.execute(sa.text("alter table if exists tbl_requisitions add column if not exists fld_updated_at timestamptz not null default now()"))
    op.execute(sa.text("update tbl_requisitions set fld_updated_at = coalesce(fld_updated_at, fld_created_at, now())"))
    op.execute(sa.text('alter index if exists ix_requisitions_code rename to ix_tbl_requisitions_fld_code'))

    # ----------------
    # audit_logs -> tbl_audit_logs
    # ----------------
    op.execute(sa.text('alter table if exists audit_logs rename to tbl_audit_logs'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column id to fld_id'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column actor_email to fld_actor_email'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column action to fld_action'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column entity to fld_entity'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column entity_id to fld_entity_id'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column before to fld_before'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column after to fld_after'))
    op.execute(sa.text('alter table if exists tbl_audit_logs rename column created_at to fld_created_at'))
    op.execute(sa.text("alter table if exists tbl_audit_logs add column if not exists fld_is_deleted boolean not null default false"))


def downgrade() -> None:
    # Non-trivial; skip downgrade in this repo.
    return

