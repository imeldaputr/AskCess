"""Store validated mock proposals for authenticated requesters."""

import sqlalchemy as sa
from alembic import op


revision = "0e3c2b8a54df"
down_revision = "7c42fb96e15a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "interpretations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("requester_id", sa.Integer(), nullable=False),
        sa.Column("resource_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(500), nullable=False),
        sa.Column("requested_expires_on", sa.Date(), nullable=False),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("prompt_version", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmation_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["requester_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resource_id"], ["resources.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["permission_id"], ["resource_permissions.id"], ondelete="CASCADE"),
    )


def downgrade() -> None:
    op.drop_table("interpretations")
