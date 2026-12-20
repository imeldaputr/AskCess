"""Add server-side demo sessions and seed an employee identity."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import insert


revision = "7c42fb96e15a"
down_revision = "65c6254651bc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    users = sa.table(
        "users",
        sa.column("email", sa.String),
        sa.column("full_name", sa.String),
        sa.column("is_admin", sa.Boolean),
        sa.column("is_active", sa.Boolean),
    )
    op.execute(
        insert(users)
        .values(email="alice@demo.example.test", full_name="Alice (Demo)", is_admin=False, is_active=True)
        .on_conflict_do_nothing(index_elements=[sa.func.lower(users.c.email)])
    )


def downgrade() -> None:
    op.drop_table("user_sessions")
    # Keep the demo user: other data can already reference its ID.
