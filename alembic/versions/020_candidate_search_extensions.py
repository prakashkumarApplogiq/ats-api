"""candidate search: resume text, embeddings, pg_trgm (Postgres optional)

Revision ID: 020_candidate_search_extensions
Revises: 019_job_module_full_integration
Create Date: 2026-04-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision = "020_candidate_search_extensions"
down_revision = "019_job_module_full_integration"
branch_labels = None
depends_on = None


def _safe_exec(sql: str) -> None:
    """Run DDL in a savepoint so one failure does not abort the whole migration."""
    conn = op.get_bind()
    nested = conn.begin_nested()
    try:
        conn.execute(sa.text(sql))
        nested.commit()
    except Exception:
        nested.rollback()


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"

    if is_pg:
        for ext in ("vector", "pg_trgm", "unaccent"):
            _safe_exec(f"CREATE EXTENSION IF NOT EXISTS {ext}")

    op.add_column("tbl_candidate_documents", sa.Column("fld_extracted_text", sa.Text(), nullable=True))
    if is_pg:
        op.add_column(
            "tbl_candidate_documents",
            sa.Column("fld_extracted_fields_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        )
        op.add_column(
            "tbl_candidate_documents",
            sa.Column("fld_embedding", sa.Text(), nullable=True),
        )
    else:
        op.add_column("tbl_candidate_documents", sa.Column("fld_extracted_fields_json", sa.JSON(), nullable=True))
        op.add_column("tbl_candidate_documents", sa.Column("fld_embedding", sa.Text(), nullable=True))

    op.add_column("tbl_candidates", sa.Column("fld_search_embedding", sa.Text(), nullable=True))

    if is_pg:
        _safe_exec(
            """
            ALTER TABLE tbl_candidate_documents
            ADD COLUMN fld_extracted_tsv tsvector
            GENERATED ALWAYS AS (
                to_tsvector('english', coalesce(fld_extracted_text, ''))
            ) STORED
            """
        )
        _safe_exec(
            """
            CREATE INDEX IF NOT EXISTS ix_tbl_candidate_documents_tsv
            ON tbl_candidate_documents USING gin (fld_extracted_tsv)
            """
        )

        for stmt in (
            """
            CREATE INDEX IF NOT EXISTS ix_tbl_candidates_name_trgm
            ON tbl_candidates USING gin (
                (lower(trim(coalesce(fld_first_name, '') || ' ' || coalesce(fld_last_name, '')))) gin_trgm_ops
            )
            """,
            """
            CREATE INDEX IF NOT EXISTS ix_tbl_candidates_designation_trgm
            ON tbl_candidates USING gin ((lower(coalesce(fld_current_designation, ''))) gin_trgm_ops)
            """,
            """
            CREATE INDEX IF NOT EXISTS ix_tbl_candidates_company_trgm
            ON tbl_candidates USING gin ((lower(coalesce(fld_current_company, ''))) gin_trgm_ops)
            """,
            """
            CREATE INDEX IF NOT EXISTS ix_tbl_candidates_location_trgm
            ON tbl_candidates USING gin ((lower(coalesce(fld_current_location, ''))) gin_trgm_ops)
            """,
            """
            CREATE INDEX IF NOT EXISTS ix_tbl_candidate_skills_name_trgm
            ON tbl_candidate_skills USING gin ((lower(coalesce(fld_skill_name, ''))) gin_trgm_ops)
            """,
            """
            CREATE INDEX IF NOT EXISTS ix_tbl_candidate_documents_text_trgm
            ON tbl_candidate_documents USING gin ((coalesce(fld_extracted_text, '')) gin_trgm_ops)
            """,
        ):
            _safe_exec(stmt)


def downgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"

    if is_pg:
        for name in (
            "ix_tbl_candidate_documents_text_trgm",
            "ix_tbl_candidate_skills_name_trgm",
            "ix_tbl_candidates_location_trgm",
            "ix_tbl_candidates_company_trgm",
            "ix_tbl_candidates_designation_trgm",
            "ix_tbl_candidates_name_trgm",
            "ix_tbl_candidate_documents_tsv",
        ):
            _safe_exec(f"DROP INDEX IF EXISTS {name}")
        _safe_exec("ALTER TABLE tbl_candidate_documents DROP COLUMN IF EXISTS fld_extracted_tsv")

    op.drop_column("tbl_candidates", "fld_search_embedding")
    op.drop_column("tbl_candidate_documents", "fld_embedding")
    op.drop_column("tbl_candidate_documents", "fld_extracted_fields_json")
    op.drop_column("tbl_candidate_documents", "fld_extracted_text")
