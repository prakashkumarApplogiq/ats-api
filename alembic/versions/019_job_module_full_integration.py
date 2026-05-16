"""job module full integration tables

Revision ID: 019_job_module_full_integration
Revises: 018_hard_replace_company_schema
Create Date: 2026-04-27
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import sqlalchemy as sa
from alembic import op


revision = "019_job_module_full_integration"
down_revision = "018_hard_replace_company_schema"
branch_labels = None
depends_on = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def upgrade() -> None:
    op.add_column("tbl_jobs", sa.Column("fld_preferred_skills", sa.Text(), nullable=True))
    op.add_column("tbl_jobs", sa.Column("fld_work_mode", sa.String(length=50), nullable=True))
    op.add_column("tbl_jobs", sa.Column("fld_open_positions", sa.Integer(), nullable=True))
    op.add_column("tbl_jobs", sa.Column("fld_account_manager_id", sa.Uuid(), nullable=True))
    op.add_column("tbl_jobs", sa.Column("fld_assigned_recruiter_id", sa.Uuid(), nullable=True))
    op.add_column("tbl_jobs", sa.Column("fld_notes", sa.Text(), nullable=True))
    op.create_index("ix_tbl_jobs_fld_status", "tbl_jobs", ["fld_status"], unique=False)
    op.create_index("ix_tbl_jobs_fld_priority", "tbl_jobs", ["fld_priority"], unique=False)
    op.create_index("ix_tbl_jobs_fld_work_mode", "tbl_jobs", ["fld_work_mode"], unique=False)

    op.create_table(
        "tbl_job_stages",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id"), nullable=False),
        sa.Column("fld_stage_name", sa.String(length=100), nullable=True),
        sa.Column("fld_stage_order", sa.Integer(), nullable=True),
        sa.Column("fld_is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_job_stages_job", "tbl_job_stages", ["fld_job_id"], unique=False)
    op.create_index("ix_tbl_job_stages_order", "tbl_job_stages", ["fld_stage_order"], unique=False)

    op.create_table(
        "tbl_candidate_submissions",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_candidate_id", sa.Uuid(), sa.ForeignKey("tbl_candidates.fld_id"), nullable=True),
        sa.Column("fld_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id"), nullable=False),
        sa.Column("fld_submitted_by", sa.Uuid(), nullable=True),
        sa.Column("fld_submitted_to", sa.String(length=150), nullable=True),
        sa.Column("fld_submission_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fld_status", sa.String(length=50), nullable=True),
        sa.Column("fld_feedback", sa.Text(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_candidate_submissions_job", "tbl_candidate_submissions", ["fld_job_id"], unique=False)
    op.create_index("ix_tbl_candidate_submissions_candidate", "tbl_candidate_submissions", ["fld_candidate_id"], unique=False)
    op.create_index("ix_tbl_candidate_submissions_status", "tbl_candidate_submissions", ["fld_status"], unique=False)

    op.create_table(
        "tbl_job_activity",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id"), nullable=False),
        sa.Column("fld_action", sa.String(length=100), nullable=True),
        sa.Column("fld_description", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_job_activity_job", "tbl_job_activity", ["fld_job_id"], unique=False)

    op.create_table(
        "tbl_job_notes",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id"), nullable=False),
        sa.Column("fld_note", sa.Text(), nullable=True),
        sa.Column("fld_created_by", sa.Uuid(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_job_notes_job", "tbl_job_notes", ["fld_job_id"], unique=False)

    op.create_table(
        "tbl_job_documents",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id"), nullable=False),
        sa.Column("fld_document_type", sa.String(length=50), nullable=True),
        sa.Column("fld_file_url", sa.Text(), nullable=True),
        sa.Column("fld_is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fld_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fld_updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tbl_job_documents_job", "tbl_job_documents", ["fld_job_id"], unique=False)

    op.create_table(
        "tbl_job_tags",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_tag_name", sa.String(length=100), nullable=True),
    )
    op.create_index("ix_tbl_job_tags_name", "tbl_job_tags", ["fld_tag_name"], unique=False)

    op.create_table(
        "tbl_job_tag_mapping",
        sa.Column("fld_id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("fld_job_id", sa.Uuid(), sa.ForeignKey("tbl_jobs.fld_id"), nullable=False),
        sa.Column("fld_tag_id", sa.Uuid(), sa.ForeignKey("tbl_job_tags.fld_id"), nullable=False),
    )
    op.create_index("ix_tbl_job_tag_mapping_job", "tbl_job_tag_mapping", ["fld_job_id"], unique=False)
    op.create_index("ix_tbl_job_tag_mapping_tag", "tbl_job_tag_mapping", ["fld_tag_id"], unique=False)

    # Seed realistic workflow data.
    conn = op.get_bind()
    now = _utcnow()
    jobs = conn.execute(sa.text("select fld_id from tbl_jobs where coalesce(fld_is_deleted,false)=false limit 20")).fetchall()
    candidates = conn.execute(
        sa.text("select fld_id from tbl_candidates where coalesce(fld_is_deleted,false)=false order by fld_created_at desc limit 40")
    ).fetchall()
    if not jobs:
        return

    job_stage_rows = []
    job_activity_rows = []
    job_note_rows = []
    job_document_rows = []
    submission_rows = []
    tag_rows = []
    tag_mapping_rows = []
    tag_names = ["Urgent", "Hotlist", "Remote", "Java", "Python", "Finance", "Healthcare", "Contract"]
    tag_ids = {name: uuid.uuid4() for name in tag_names}
    for name, tid in tag_ids.items():
        tag_rows.append({"fld_id": tid, "fld_tag_name": name})

    for index, row in enumerate(jobs, start=1):
        job_id = row[0]
        stages = ["Screening", "Technical Interview", "Client Interview", "Offer", "Closure"]
        for order, stage_name in enumerate(stages, start=1):
            job_stage_rows.append(
                {
                    "fld_id": uuid.uuid4(),
                    "fld_job_id": job_id,
                    "fld_stage_name": stage_name,
                    "fld_stage_order": order,
                    "fld_is_default": order == 1,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=index),
                    "fld_updated_at": now - timedelta(days=index),
                }
            )
        job_activity_rows.extend(
            [
                {
                    "fld_id": uuid.uuid4(),
                    "fld_job_id": job_id,
                    "fld_action": "job_created",
                    "fld_description": "Job requisition created and shared with recruiting team.",
                    "fld_created_by": None,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=index),
                    "fld_updated_at": now - timedelta(days=index),
                },
                {
                    "fld_id": uuid.uuid4(),
                    "fld_job_id": job_id,
                    "fld_action": "pipeline_updated",
                    "fld_description": "Pipeline stages reviewed with client hiring manager.",
                    "fld_created_by": None,
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=max(index - 1, 0)),
                    "fld_updated_at": now - timedelta(days=max(index - 1, 0)),
                },
            ]
        )
        job_note_rows.append(
            {
                "fld_id": uuid.uuid4(),
                "fld_job_id": job_id,
                "fld_note": "Prioritize candidates with ATS and stakeholder communication experience.",
                "fld_created_by": None,
                "fld_is_deleted": False,
                "fld_created_at": now - timedelta(days=index),
                "fld_updated_at": now - timedelta(days=index),
            }
        )
        job_document_rows.append(
            {
                "fld_id": uuid.uuid4(),
                "fld_job_id": job_id,
                "fld_document_type": "JD",
                "fld_file_url": f"/uploads/job-docs/{job_id}/job-description.pdf",
                "fld_is_deleted": False,
                "fld_created_at": now - timedelta(days=index),
                "fld_updated_at": now - timedelta(days=index),
            }
        )
        for tag_name in ("Urgent", "Remote") if index % 2 == 0 else ("Hotlist", "Contract"):
            tag_mapping_rows.append(
                {
                    "fld_id": uuid.uuid4(),
                    "fld_job_id": job_id,
                    "fld_tag_id": tag_ids[tag_name],
                }
            )
        for c_idx, c_row in enumerate(candidates[index - 1 : index + 1], start=1):
            submission_rows.append(
                {
                    "fld_id": uuid.uuid4(),
                    "fld_candidate_id": c_row[0],
                    "fld_job_id": job_id,
                    "fld_submitted_by": None,
                    "fld_submitted_to": f"client.contact{index}@example.in",
                    "fld_submission_date": now - timedelta(days=max(index - c_idx, 0)),
                    "fld_status": ["submitted", "shortlisted", "rejected"][c_idx % 3],
                    "fld_feedback": "Client requested additional project details.",
                    "fld_is_deleted": False,
                    "fld_created_at": now - timedelta(days=max(index - c_idx, 0)),
                    "fld_updated_at": now - timedelta(days=max(index - c_idx, 0)),
                }
            )

    op.bulk_insert(
        sa.table("tbl_job_tags", sa.column("fld_id", sa.Uuid()), sa.column("fld_tag_name", sa.String())),
        tag_rows,
    )
    op.bulk_insert(
        sa.table(
            "tbl_job_stages",
            sa.column("fld_id", sa.Uuid()),
            sa.column("fld_job_id", sa.Uuid()),
            sa.column("fld_stage_name", sa.String()),
            sa.column("fld_stage_order", sa.Integer()),
            sa.column("fld_is_default", sa.Boolean()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        job_stage_rows,
    )
    op.bulk_insert(
        sa.table(
            "tbl_job_activity",
            sa.column("fld_id", sa.Uuid()),
            sa.column("fld_job_id", sa.Uuid()),
            sa.column("fld_action", sa.String()),
            sa.column("fld_description", sa.Text()),
            sa.column("fld_created_by", sa.Uuid()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        job_activity_rows,
    )
    op.bulk_insert(
        sa.table(
            "tbl_job_notes",
            sa.column("fld_id", sa.Uuid()),
            sa.column("fld_job_id", sa.Uuid()),
            sa.column("fld_note", sa.Text()),
            sa.column("fld_created_by", sa.Uuid()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        job_note_rows,
    )
    op.bulk_insert(
        sa.table(
            "tbl_job_documents",
            sa.column("fld_id", sa.Uuid()),
            sa.column("fld_job_id", sa.Uuid()),
            sa.column("fld_document_type", sa.String()),
            sa.column("fld_file_url", sa.Text()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        job_document_rows,
    )
    op.bulk_insert(
        sa.table(
            "tbl_candidate_submissions",
            sa.column("fld_id", sa.Uuid()),
            sa.column("fld_candidate_id", sa.Uuid()),
            sa.column("fld_job_id", sa.Uuid()),
            sa.column("fld_submitted_by", sa.Uuid()),
            sa.column("fld_submitted_to", sa.String()),
            sa.column("fld_submission_date", sa.DateTime(timezone=True)),
            sa.column("fld_status", sa.String()),
            sa.column("fld_feedback", sa.Text()),
            sa.column("fld_is_deleted", sa.Boolean()),
            sa.column("fld_created_at", sa.DateTime(timezone=True)),
            sa.column("fld_updated_at", sa.DateTime(timezone=True)),
        ),
        submission_rows,
    )
    op.bulk_insert(
        sa.table(
            "tbl_job_tag_mapping",
            sa.column("fld_id", sa.Uuid()),
            sa.column("fld_job_id", sa.Uuid()),
            sa.column("fld_tag_id", sa.Uuid()),
        ),
        tag_mapping_rows,
    )


def downgrade() -> None:
    op.drop_index("ix_tbl_job_tag_mapping_tag", table_name="tbl_job_tag_mapping")
    op.drop_index("ix_tbl_job_tag_mapping_job", table_name="tbl_job_tag_mapping")
    op.drop_table("tbl_job_tag_mapping")
    op.drop_index("ix_tbl_job_tags_name", table_name="tbl_job_tags")
    op.drop_table("tbl_job_tags")
    op.drop_index("ix_tbl_job_documents_job", table_name="tbl_job_documents")
    op.drop_table("tbl_job_documents")
    op.drop_index("ix_tbl_job_notes_job", table_name="tbl_job_notes")
    op.drop_table("tbl_job_notes")
    op.drop_index("ix_tbl_job_activity_job", table_name="tbl_job_activity")
    op.drop_table("tbl_job_activity")
    op.drop_index("ix_tbl_candidate_submissions_status", table_name="tbl_candidate_submissions")
    op.drop_index("ix_tbl_candidate_submissions_candidate", table_name="tbl_candidate_submissions")
    op.drop_index("ix_tbl_candidate_submissions_job", table_name="tbl_candidate_submissions")
    op.drop_table("tbl_candidate_submissions")
    op.drop_index("ix_tbl_job_stages_order", table_name="tbl_job_stages")
    op.drop_index("ix_tbl_job_stages_job", table_name="tbl_job_stages")
    op.drop_table("tbl_job_stages")
    op.drop_index("ix_tbl_jobs_fld_work_mode", table_name="tbl_jobs")
    op.drop_index("ix_tbl_jobs_fld_priority", table_name="tbl_jobs")
    op.drop_index("ix_tbl_jobs_fld_status", table_name="tbl_jobs")
    op.drop_column("tbl_jobs", "fld_notes")
    op.drop_column("tbl_jobs", "fld_assigned_recruiter_id")
    op.drop_column("tbl_jobs", "fld_account_manager_id")
    op.drop_column("tbl_jobs", "fld_open_positions")
    op.drop_column("tbl_jobs", "fld_work_mode")
    op.drop_column("tbl_jobs", "fld_preferred_skills")
