"""Add transactional global extraction quotas."""

from alembic import op
import sqlalchemy as sa

revision = "0003_model_budget"
down_revision = "0002_extraction_quota"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "model_budgets",
        sa.Column("bucket", sa.String(100), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("calls", sa.Integer(), nullable=False),
    )
    op.create_index("ix_model_budgets_expires_at", "model_budgets", ["expires_at"])


def downgrade():
    op.drop_table("model_budgets")
