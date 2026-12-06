"""Dodaj fotografije okvar."""

import sqlalchemy as sa
from alembic import op

revision = "f7324e15b207"
down_revision = "3ad417c26ad8"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "issue_photos",
        sa.Column("issue_id", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(length=32), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(["issue_id"], ["issues.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("issue_id"),
    )


def downgrade():
    op.drop_table("issue_photos")
