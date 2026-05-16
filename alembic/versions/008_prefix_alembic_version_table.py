"""prefix alembic version table (tbl_alembic_version)

Revision ID: 008_prefix_alembic_version_table
Revises: 007_normalize_sqlite_uuid_text
Create Date: 2026-04-26
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "008_prefix_alembic_version_table"
down_revision = "007_normalize_sqlite_uuid_text"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    dialect = getattr(conn.dialect, "name", "")

    if dialect == "postgresql":
        # Important:
        # During this migration run, Alembic will still try to UPDATE the version table
        # at the end of the migration. So we can't just rename/destroy `alembic_version`
        # without providing a compatible object with that name.
        #
        # Strategy:
        # - Create `tbl_alembic_version` (real storage table)
        # - Copy existing value from `alembic_version`
        # - Rename old `alembic_version` away
        # - Create an updatable VIEW named `alembic_version` that proxies to `tbl_alembic_version`
        #   (so Alembic's final UPDATE still works)
        op.execute(
            sa.text(
                """
                create table if not exists tbl_alembic_version (
                  version_num varchar(64) not null primary key
                )
                """
            )
        )

        op.execute(
            sa.text(
                """
                insert into tbl_alembic_version(version_num)
                select version_num from alembic_version
                on conflict (version_num) do nothing
                """
            )
        )

        # Move the old table out of the way (if it exists)
        op.execute(sa.text("alter table if exists alembic_version rename to alembic_version_legacy"))

        # Create proxy view for Alembic compatibility during/after transition
        op.execute(sa.text("create or replace view alembic_version as select version_num from tbl_alembic_version"))

        # Make the view updatable for Alembic's UPDATE/INSERT/DELETE patterns
        op.execute(
            sa.text(
                """
                create or replace rule alembic_version_ins as
                on insert to alembic_version do instead
                insert into tbl_alembic_version(version_num) values (new.version_num)
                """
            )
        )
        op.execute(
            sa.text(
                """
                create or replace rule alembic_version_upd as
                on update to alembic_version do instead
                update tbl_alembic_version set version_num = new.version_num
                where version_num = old.version_num
                """
            )
        )
        op.execute(
            sa.text(
                """
                create or replace rule alembic_version_del as
                on delete to alembic_version do instead
                delete from tbl_alembic_version where version_num = old.version_num
                """
            )
        )

        # Drop legacy table if present (view now covers Alembic access)
        op.execute(sa.text("drop table if exists alembic_version_legacy"))
        return

    if dialect == "sqlite":
        # SQLite supports ALTER TABLE RENAME TO
        try:
            op.execute(sa.text("ALTER TABLE alembic_version RENAME TO tbl_alembic_version"))
        except Exception:
            # already renamed or missing
            pass
        return

    # Fallback (best-effort)
    try:
        op.execute(sa.text("ALTER TABLE alembic_version RENAME TO tbl_alembic_version"))
    except Exception:
        pass


def downgrade() -> None:
    conn = op.get_bind()
    dialect = getattr(conn.dialect, "name", "")

    if dialect == "postgresql":
        # If we created a proxy view, drop it/rules and restore the original table name.
        # NOTE: this is best-effort; many environments won't downgrade.
        try:
            op.execute(sa.text("drop view if exists alembic_version"))
        except Exception:
            pass
        try:
            op.execute(sa.text("alter table if exists tbl_alembic_version rename to alembic_version"))
        except Exception:
            pass
        return

    if dialect == "sqlite":
        try:
            op.execute(sa.text("ALTER TABLE tbl_alembic_version RENAME TO alembic_version"))
        except Exception:
            pass
        return

    try:
        op.execute(sa.text("ALTER TABLE tbl_alembic_version RENAME TO alembic_version"))
    except Exception:
        pass

