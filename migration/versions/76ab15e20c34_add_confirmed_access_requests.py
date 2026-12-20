"""Store confirmed requests and mark interpretations as consumed."""

import sqlalchemy as sa
from alembic import op


revision = "76ab15e20c34"
down_revision = "0e3c2b8a54df"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("interpretations", sa.Column("consumed_at", sa.DateTime(timezone=True)))
    op.create_table(
        "access_requests",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("interpretation_id", sa.Uuid(), unique=True),
        sa.Column("requester_id", sa.Integer(), nullable=False),
        sa.Column("resource_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(500), nullable=False),
        sa.Column("requested_expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["interpretation_id"], ["interpretations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["requester_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["resource_id"], ["resources.id"]),
        sa.ForeignKeyConstraint(["permission_id"], ["resource_permissions.id"]),
    )


def downgrade() -> None:
    op.drop_table("access_requests")
    op.drop_column("interpretations", "consumed_at")
