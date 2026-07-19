"""Add sku to products, carrier/tracking to orders

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-18
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("products", sa.Column("sku", sa.String(length=100), nullable=True, unique=True))
    op.create_index(op.f("ix_products_sku"), "products", ["sku"])

    op.add_column("orders", sa.Column("carrier", sa.String(length=100), nullable=True))
    op.add_column("orders", sa.Column("tracking_number", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_index(op.f("ix_products_sku"), table_name="products")
    op.drop_column("products", "sku")

    op.drop_column("orders", "tracking_number")
    op.drop_column("orders", "carrier")
