from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import Settings
from app.shared.db import Base

# Import models so Base.metadata is populated for autogenerate.
# Alembic only sees tables that are registered on `Base.metadata`.
from app.features.requisitions import models as _requisitions_models  # noqa: F401
from app.features.audit import models as _audit_models  # noqa: F401
from app.features.candidates import models as _candidates_models  # noqa: F401
from app.features.companies import models as _companies_models  # noqa: F401
from app.features.hr import models as _hr_models  # noqa: F401
from app.features.jobs import models as _jobs_models  # noqa: F401
from app.features.users import models as _users_models  # noqa: F401
from app.features.saved_searches import models as _saved_searches_models  # noqa: F401
from app.features.talent_pools import models as _talent_pools_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_url() -> str:
    # Prefer DATABASE_URL then ATS_DATABASE_URL so local `.env` works.
    return os.getenv("DATABASE_URL") or os.getenv("ATS_DATABASE_URL") or Settings().database_url


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        # keep default table name in offline mode
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        version_table = "tbl_alembic_version"
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            version_table=version_table,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

