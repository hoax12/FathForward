"""Track provider call reservations without storing intake text."""

from alembic import op
import sqlalchemy as sa

revision = "0002_extraction_quota"
down_revision = "0001_phase1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("household_sessions", sa.Column(
        "extraction_calls", sa.Integer(), nullable=False, server_default=sa.text("0"),
    ))


def downgrade():
    op.drop_column("household_sessions", "extraction_calls")
