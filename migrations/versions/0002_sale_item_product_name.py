"""Agregar product_name a sale_items.

Revision ID: 0002_sale_item_product_name
Revises: 0001_initial
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_sale_item_product_name"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("sale_items", sa.Column("product_name", sa.String(150), nullable=False))


def downgrade() -> None:
    op.drop_column("sale_items", "product_name")
