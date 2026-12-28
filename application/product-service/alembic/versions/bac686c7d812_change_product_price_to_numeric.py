"""create products table if missing and change price to numeric

Revision ID: bac686c7d812
Revises: 1dcb37c11f4e
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision: str = "bac686c7d812"
down_revision: Union[str, Sequence[str], None] = "1dcb37c11f4e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    connection = op.get_bind()
    inspector = inspect(connection)

    if "products" not in inspector.get_table_names():
        op.create_table(
            "products",
            sa.Column("product_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=100), nullable=False),
            sa.Column("description", sa.String(length=500), nullable=False),
            sa.Column(
                "price",
                sa.Numeric(precision=12, scale=2),
                nullable=False,
            ),
            sa.Column("currency", sa.String(length=3), nullable=False),
            sa.Column("available_quantity", sa.Integer(), nullable=False),
            sa.PrimaryKeyConstraint("product_id"),
        )
        op.create_index(
            op.f("ix_products_product_id"),
            "products",
            ["product_id"],
            unique=False,
        )
        return

    columns = {
        column["name"]: column
        for column in inspector.get_columns("products")
    }

    price_type = columns["price"]["type"]

    if isinstance(price_type, sa.DOUBLE_PRECISION):
        op.alter_column(
            "products",
            "price",
            existing_type=sa.DOUBLE_PRECISION(precision=53),
            type_=sa.Numeric(precision=12, scale=2),
            existing_nullable=False,
            postgresql_using="ROUND(price::NUMERIC, 2)",
        )


def downgrade() -> None:
    connection = op.get_bind()
    inspector = inspect(connection)

    if "products" not in inspector.get_table_names():
        return

    columns = {
        column["name"]: column
        for column in inspector.get_columns("products")
    }

    price_type = columns["price"]["type"]

    if isinstance(price_type, sa.Numeric):
        op.alter_column(
            "products",
            "price",
            existing_type=sa.Numeric(precision=12, scale=2),
            type_=sa.DOUBLE_PRECISION(precision=53),
            existing_nullable=False,
            postgresql_using="price::DOUBLE PRECISION",
        )
