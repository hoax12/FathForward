from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, ForeignKeyConstraint, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class HouseholdSession(Base):
    __tablename__ = "household_sessions"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    token_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revision: Mapped[int] = mapped_column(default=0)
    extraction_calls: Mapped[int] = mapped_column(server_default=text("0"))


class ModelBudget(Base):
    __tablename__ = "model_budgets"
    bucket: Mapped[str] = mapped_column(String(100), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    calls: Mapped[int]


class PolicyVersion(Base):
    __tablename__ = "policy_versions"
    __table_args__ = (UniqueConstraint("program", "version"),)
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    program: Mapped[str] = mapped_column(String(80))
    version: Mapped[str] = mapped_column(String(80))
    digest: Mapped[str] = mapped_column(String(64), unique=True)
    definition: Mapped[dict[str, Any]] = mapped_column(JSONB)


class SessionPolicy(Base):
    __tablename__ = "session_policies"
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("household_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    policy_id: Mapped[UUID] = mapped_column(ForeignKey("policy_versions.id"), primary_key=True)


class Fact(Base):
    __tablename__ = "facts"
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("household_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[Any] = mapped_column(JSONB)
    revision: Mapped[int]


class FactRevision(Base):
    __tablename__ = "fact_revisions"
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("household_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    revision: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[Any] = mapped_column(JSONB)


class ScreeningDecision(Base):
    __tablename__ = "screening_decisions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_id", "policy_id"],
            ["session_policies.session_id", "session_policies.policy_id"],
            ondelete="CASCADE",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID]
    policy_id: Mapped[UUID]
    revision: Mapped[int]
    screened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    outcome: Mapped[dict[str, Any]] = mapped_column(JSONB)


class QuestionEvent(Base):
    __tablename__ = "question_events"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("household_sessions.id", ondelete="CASCADE"), index=True)
    revision: Mapped[int]
    fact: Mapped[str] = mapped_column(String(80))
    event: Mapped[str] = mapped_column(String(12))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Mutation(Base):
    __tablename__ = "session_mutations"
    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("household_sessions.id", ondelete="CASCADE"), primary_key=True
    )
    key: Mapped[UUID] = mapped_column(primary_key=True)
    request_digest: Mapped[str] = mapped_column(String(64))
    response: Mapped[dict[str, Any]] = mapped_column(JSONB)
