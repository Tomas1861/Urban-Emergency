"""Persist activity preparation snapshots without changing existing tables."""
from alembic import op
import sqlalchemy as sa

revision = "20260917_preparations"
down_revision = "d6ad9cc675d1"
branch_labels = None
depends_on = None


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("preparation_versions"):
        op.create_table("preparation_versions",
            sa.Column("id", sa.String(40), primary_key=True),
            sa.Column("activity_id", sa.String(40), sa.ForeignKey("activities.id"), nullable=False),
            sa.Column("number", sa.Integer(), nullable=False),
            sa.Column("snapshot", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("activity_id", "number"))
        op.create_index("ix_preparation_versions_activity_id", "preparation_versions", ["activity_id"])


def downgrade():
    op.drop_table("preparation_versions")
