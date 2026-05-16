"""remove sample users and purge specified user ids

User request:
1) Don't add any test/sample users into tbl_users
2) Remove the specific user IDs provided (and relevant login/password history rows)

Revision ID: 012_remove_sample_users_and_purge_ids
Revises: 011_refresh_seed_users_to_20
Create Date: 2026-04-26
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op


revision = "012_remove_sample_users_and_purge_ids"
down_revision = "011_refresh_seed_users_to_20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()

    ids = [
        "0b4f9274-7083-4199-a897-df9b173776f2",
        "3577a401-a8d6-41c1-9d30-fb72734e2729",
        "3f2bea36-aaae-4fba-8937-debe58e886be",
        "54f1ce86-f91e-4507-8fa3-c514fcab7b54",
        "5cc36f9f-64e8-4d8c-a6ba-c996f32d334b",
        "5cd3f2b3-9d08-42f4-9625-585e58992955",
        "60afd860-9d0b-45f8-8738-6a120e6b6c99",
        "614a4dfb-64dc-4862-a6ee-d706e0a343b0",
        "7193d61e-83a8-4ee5-90e0-0140b4170db6",
        "76a9334e-21e5-44e5-98bc-921cb9c7b4fe",
        "78b1e007-31ac-47b9-94e3-832fbe0d0ac9",
        "a0ff821b-aee0-451d-a18a-f4c83e45bf63",
        "aa2fc309-3597-4361-8399-d21335a2fc87",
        "b3a3eb08-ffe7-482b-991f-5148088a76b1",
        "be2b1769-6779-45d5-b639-710e1f653af5",
        "c35f6962-2344-4daa-bdd1-4c6bed4fa92f",
        "c8569756-aab7-42e2-b2bd-ef5ed97af84f",
        "cc791f0f-5d37-48bf-932f-d2a20950277e",
        "d79309a8-11da-4bce-97fd-e5e120b9a110",
        "f5c71317-d783-4dd1-a851-4e9b4cd66a44",
        "fd2e666b-16cb-4445-ad49-2729ce85606f",
    ]
    uuid_ids = [uuid.UUID(x) for x in ids]

    # Delete child rows first to satisfy FK constraints.
    conn.execute(
        sa.text("delete from tbl_users_login_history where fld_userid = any(:ids)"),
        {"ids": uuid_ids},
    )
    conn.execute(
        sa.text("delete from tbl_password_history where fld_userid = any(:ids)"),
        {"ids": uuid_ids},
    )

    # Delete user rows
    conn.execute(sa.text("delete from tbl_users where fld_id = any(:ids)"), {"ids": uuid_ids})

    # Also ensure seeded sample users by email are removed (if present).
    sample_emails = [
        "recruiter1@ats.com",
        "recruiter2@ats.com",
        "hr1@ats.com",
        "hr2@ats.com",
        "bde1@ats.com",
        "bde2@ats.com",
        "user1@ats.com",
        "user2@ats.com",
        "user3@ats.com",
        "user4@ats.com",
        "user5@ats.com",
        "aarav.sharma@ats.com",
        "ananya.iyer@ats.com",
        "vihaan.patel@ats.com",
        "isha.reddy@ats.com",
        "aditya.nair@ats.com",
        "meera.singh@ats.com",
        "arjun.menon@ats.com",
        "kavya.jain@ats.com",
        "rahul.verma@ats.com",
        "priya.kapoor@ats.com",
        "rohan.gupta@ats.com",
        "sneha.bose@ats.com",
        "karthik.subramaniam@ats.com",
        "neha.chopra@ats.com",
        "varun.agarwal@ats.com",
        "sanjana.das@ats.com",
    ]

    # Purge history for any users matched by email, then delete the users.
    matched_ids = [
        r[0]
        for r in conn.execute(
            sa.text("select fld_id from tbl_users where fld_email = any(:emails)"),
            {"emails": sample_emails},
        ).fetchall()
    ]
    if matched_ids:
        conn.execute(sa.text("delete from tbl_users_login_history where fld_userid = any(:ids)"), {"ids": matched_ids})
        conn.execute(sa.text("delete from tbl_password_history where fld_userid = any(:ids)"), {"ids": matched_ids})
        conn.execute(sa.text("delete from tbl_users where fld_id = any(:ids)"), {"ids": matched_ids})


def downgrade() -> None:
    # Data-destructive; no downgrade.
    return

