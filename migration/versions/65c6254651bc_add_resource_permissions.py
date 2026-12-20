"""Add permissions scoped to individual resources."""

import sqlalchemy as sa
from alembic import op


revision = "65c6254651bc"
down_revision = "3dc723f5ccd0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "resource_permissions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("resource_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("risk_level", sa.String(32), nullable=False),
        sa.ForeignKeyConstraint(["resource_id"], ["resources.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "uq_resource_permissions_resource_name_lower",
        "resource_permissions",
        ["resource_id", sa.text("lower(name)")],
        unique=True,
    )


def downgrade() -> None:
    op.drop_table("resource_permissions")
