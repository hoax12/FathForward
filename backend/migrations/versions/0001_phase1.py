"""Create PostgreSQL screening foundation."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_phase1"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('household_sessions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_household_sessions_expires_at'), 'household_sessions', ['expires_at'], unique=False)
    op.create_table('policy_versions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('program', sa.String(length=80), nullable=False),
    sa.Column('version', sa.String(length=80), nullable=False),
    sa.Column('digest', sa.String(length=64), nullable=False),
    sa.Column('definition', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('digest'),
    sa.UniqueConstraint('program', 'version')
    )
    op.create_table('fact_revisions',
    sa.Column('session_id', sa.Uuid(), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['session_id'], ['household_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id', 'revision', 'name')
    )
    op.create_table('facts',
    sa.Column('session_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('value', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['session_id'], ['household_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id', 'name')
    )
    op.create_table('question_events',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('session_id', sa.Uuid(), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.Column('fact', sa.String(length=80), nullable=False),
    sa.Column('event', sa.String(length=12), nullable=False),
    sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['session_id'], ['household_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_question_events_session_id'), 'question_events', ['session_id'], unique=False)
    op.create_table('session_mutations',
    sa.Column('session_id', sa.Uuid(), nullable=False),
    sa.Column('key', sa.Uuid(), nullable=False),
    sa.Column('request_digest', sa.String(length=64), nullable=False),
    sa.Column('response', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['session_id'], ['household_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id', 'key')
    )
    op.create_table('session_policies',
    sa.Column('session_id', sa.Uuid(), nullable=False),
    sa.Column('policy_id', sa.Uuid(), nullable=False),
    sa.ForeignKeyConstraint(['policy_id'], ['policy_versions.id'], ),
    sa.ForeignKeyConstraint(['session_id'], ['household_sessions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('session_id', 'policy_id')
    )
    op.create_table('screening_decisions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('session_id', sa.Uuid(), nullable=False),
    sa.Column('policy_id', sa.Uuid(), nullable=False),
    sa.Column('revision', sa.Integer(), nullable=False),
    sa.Column('screened_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('outcome', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['session_id', 'policy_id'], ['session_policies.session_id', 'session_policies.policy_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    op.drop_table("screening_decisions")
    op.drop_table("session_policies")
    op.drop_table("session_mutations")
    op.drop_table("question_events")
    op.drop_table("facts")
    op.drop_table("fact_revisions")
    op.drop_table("policy_versions")
    op.drop_table("household_sessions")
