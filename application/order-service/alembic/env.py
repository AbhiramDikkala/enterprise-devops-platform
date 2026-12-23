import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.database import Base, DATABASE_URL
import app.models  # Register all SQLAlchemy models


config = context.config


# Allow explicitly selecting the isolated test database for migrations.
migration_database_name = os.getenv("ALEMBIC_DATABASE_NAME")

if migration_database_name:
    if migration_database_name != "orderdb_test":
        raise RuntimeError(
            "ALEMBIC_DATABASE_NAME only permits orderdb_test"
        )

    MIGRATION_DATABASE_URL = DATABASE_URL.set(
        database=migration_database_name
    )
else:
    MIGRATION_DATABASE_URL = DATABASE_URL


if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# SQLAlchemy metadata used by Alembic for autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = MIGRATION_DATABASE_URL.render_as_string(
        hide_password=False
    )

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        {
            "sqlalchemy.url": MIGRATION_DATABASE_URL.render_as_string(
                hide_password=False
            )
        },
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
