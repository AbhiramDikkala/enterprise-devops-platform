"""change product price to numeric

Revision ID: bac686c7d812
Revises: 1dcb37c11f4e
Create Date: 2026-12-22 06:22:58.495272

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bac686c7d812'
down_revision: Union[str, Sequence[str], None] = '1dcb37c11f4e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    op.alter_column(
        "products",
        "price",
        existing_type=sa.DOUBLE_PRECISION(precision=53),
        type_=sa.Numeric(precision=12, scale=2),
        existing_nullable=False,
        postgresql_using="ROUND(price::NUMERIC, 2)",
    )


def downgrade() -> None:
    op.alter_column(
        "products",
        "price",
        existing_type=sa.Numeric(precision=12, scale=2),
        type_=sa.DOUBLE_PRECISION(precision=53),
        existing_nullable=False,
        postgresql_using="price::DOUBLE PRECISION",
    )
