"""seed top 100 India cities

Revision ID: 016_seed_top_100_india_cities
Revises: 015_add_candidate_profile_image
Create Date: 2026-04-27
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from alembic import op


revision = "016_seed_top_100_india_cities"
down_revision = "015_add_candidate_profile_image"
branch_labels = None
depends_on = None


TOP_100_INDIA_CITIES = [
    "Mumbai",
    "Delhi",
    "Bengaluru",
    "Hyderabad",
    "Ahmedabad",
    "Chennai",
    "Kolkata",
    "Surat",
    "Pune",
    "Jaipur",
    "Lucknow",
    "Kanpur",
    "Nagpur",
    "Indore",
    "Thane",
    "Bhopal",
    "Visakhapatnam",
    "Patna",
    "Vadodara",
    "Ghaziabad",
    "Ludhiana",
    "Agra",
    "Nashik",
    "Faridabad",
    "Meerut",
    "Rajkot",
    "Kalyan-Dombivli",
    "Vasai-Virar",
    "Varanasi",
    "Srinagar",
    "Dhanbad",
    "Jodhpur",
    "Amritsar",
    "Raipur",
    "Allahabad",
    "Coimbatore",
    "Jabalpur",
    "Gwalior",
    "Vijayawada",
    "Madurai",
    "Guwahati",
    "Chandigarh",
    "Hubballi-Dharwad",
    "Mysuru",
    "Tiruchirappalli",
    "Bareilly",
    "Aligarh",
    "Tiruppur",
    "Gurugram",
    "Moradabad",
    "Jalandhar",
    "Bhubaneswar",
    "Salem",
    "Mira-Bhayandar",
    "Warangal",
    "Guntur",
    "Bhiwandi",
    "Saharanpur",
    "Gorakhpur",
    "Bikaner",
    "Amravati",
    "Noida",
    "Jamshedpur",
    "Bhilai",
    "Cuttack",
    "Firozabad",
    "Kochi",
    "Bhavnagar",
    "Dehradun",
    "Durgapur",
    "Asansol",
    "Nanded",
    "Kolhapur",
    "Ajmer",
    "Akola",
    "Gulbarga",
    "Jamnagar",
    "Ujjain",
    "Loni",
    "Siliguri",
    "Jhansi",
    "Ulhasnagar",
    "Jammu",
    "Sangli-Miraj-Kupwad",
    "Mangalore",
    "Erode",
    "Belagavi",
    "Ambattur",
    "Tirunelveli",
    "Malegaon",
    "Gaya",
    "Jalgaon",
    "Udaipur",
    "Maheshtala",
    "Davanagere",
    "Kozhikode",
    "Kurnool",
    "Rajpur Sonarpur",
    "Bokaro",
]


def upgrade() -> None:
    conn = op.get_bind()
    now = datetime.now(timezone.utc)
    existing_names = {
        str(row[0]).strip().lower()
        for row in conn.execute(sa.text("select fld_city_name from tbl_cities where fld_is_deleted = false"))
    }
    table = sa.table(
        "tbl_cities",
        sa.column("fld_city_id", sa.Uuid()),
        sa.column("fld_city_name", sa.String()),
        sa.column("fld_state", sa.String()),
        sa.column("fld_country", sa.String()),
        sa.column("fld_is_active", sa.Boolean()),
        sa.column("fld_is_deleted", sa.Boolean()),
        sa.column("fld_created_at", sa.DateTime(timezone=True)),
        sa.column("fld_updated_at", sa.DateTime(timezone=True)),
    )
    rows = []
    for city in TOP_100_INDIA_CITIES:
        key = city.strip().lower()
        if key in existing_names:
            continue
        rows.append(
            {
                "fld_city_id": uuid.uuid4(),
                "fld_city_name": city,
                "fld_state": None,
                "fld_country": "India",
                "fld_is_active": True,
                "fld_is_deleted": False,
                "fld_created_at": now,
                "fld_updated_at": now,
            }
        )
    if rows:
        op.bulk_insert(table, rows)


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(
        sa.text(
            "delete from tbl_cities where lower(fld_city_name) = any(:names) and coalesce(fld_country, 'India') = 'India'"
        ),
        {"names": [city.lower() for city in TOP_100_INDIA_CITIES]},
    )
