from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from secrets import compare_digest, token_urlsafe
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from policy.engine import Facts, Policy, load_policy, screen
from policy.questions import select_question
from storage.models import (
    Fact, FactRevision, HouseholdSession, ModelBudget, Mutation, PolicyVersion, QuestionEvent,
    ScreeningDecision, SessionPolicy,
)

DEFINITIONS = Path(__file__).resolve().parents[1] / "policy" / "definitions"
DEMO_DEFINITIONS = DEFINITIONS.with_name("demo_definitions")
SESSION_TTL = timedelta(minutes=15)
LOS_ANGELES = ZoneInfo("America/Los_Angeles")


class MissingSession(Exception):
    pass


class Conflict(Exception):
    pass


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def digest(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def create_session(db: Session, demo: bool = False, initial_facts: dict | None = None) -> dict:
    token = token_urlsafe(32)
    session = HouseholdSession(token_hash=digest(token), expires_at=utc_now() + SESSION_TTL)
    db.add(session)
    db.flush()
    paths = list(DEFINITIONS.glob("*.yaml"))
    if demo:
        paths.extend(DEMO_DEFINITIONS.glob("*.yaml"))
    for path in sorted(paths):
        policy = load_policy(path)
        definition = policy.model_dump(mode="json")
        fingerprint = digest(definition)
        db.execute(insert(PolicyVersion).values(
            program=policy.program, version=policy.version, digest=fingerprint, definition=definition,
        ).on_conflict_do_nothing(index_elements=["program", "version"]))
        version = db.scalar(select(PolicyVersion).where(
            PolicyVersion.program == policy.program, PolicyVersion.version == policy.version,
        ))
        if version.digest != fingerprint:
            raise Conflict("Policy changed without a new version.")
        db.add(SessionPolicy(session_id=session.id, policy_id=version.id))
    if initial_facts:
        update_facts(db, session, initial_facts)
    return {"session_id": str(session.id), "owner_token": token, "revision": session.revision,
            "expires_at": session.expires_at.isoformat()}


def owned_session(db: Session, session_id: UUID, authorization: str | None) -> HouseholdSession:
    session = db.scalar(select(HouseholdSession).where(
        HouseholdSession.id == session_id, HouseholdSession.expires_at > utc_now(),
    ).with_for_update())
    if (session is None or session.expires_at <= utc_now()
            or not authorization or not authorization.startswith("Bearer ")
            or not compare_digest(session.token_hash, digest(authorization[7:]))):
        raise MissingSession()
    return session


def transact(db: Session, session: HouseholdSession, key: UUID, operation: str,
             expected_revision: int, payload: dict, action) -> dict:
    fingerprint = digest([operation, expected_revision, payload])
    existing = db.get(Mutation, (session.id, key))
    if existing:
        if not compare_digest(existing.request_digest, fingerprint):
            raise Conflict("Idempotency key already used for a different request.")
        return existing.response
    if session.revision != expected_revision:
        raise Conflict("Session revision has changed.")
    result = action()
    db.add(Mutation(session_id=session.id, key=key, request_digest=fingerprint, response=result))
    return result


def update_facts(db: Session, session: HouseholdSession, changes: dict) -> dict:
    session.revision += 1
    for name, value in changes.items():
        statement = insert(Fact).values(session_id=session.id, name=name, value=value,
                                        revision=session.revision)
        db.execute(statement.on_conflict_do_update(
            index_elements=["session_id", "name"],
            set_={"value": statement.excluded.value, "revision": session.revision},
        ))
        db.add(FactRevision(session_id=session.id, revision=session.revision, name=name, value=value))
    return {"revision": session.revision}


def session_facts(db: Session, session: HouseholdSession) -> dict:
    return dict(db.execute(
        select(Fact.name, Fact.value).where(Fact.session_id == session.id)
    ).all())


def pinned_versions(db: Session, session: HouseholdSession):
    return db.scalars(select(PolicyVersion).join(
        SessionPolicy, SessionPolicy.policy_id == PolicyVersion.id,
    ).where(SessionPolicy.session_id == session.id).order_by(PolicyVersion.program)).all()


def session_snapshot(db: Session, session: HouseholdSession) -> dict:
    return {
        "revision": session.revision,
        "expires_at": session.expires_at.isoformat(),
        "facts": session_facts(db, session),
        "skipped": sorted(skipped_facts(db, session)),
        "policies": [{"program": version.program, "version": version.version, "digest": version.digest}
                     for version in pinned_versions(db, session)],
    }


def skipped_facts(db: Session, session: HouseholdSession) -> set[str]:
    events = db.execute(select(QuestionEvent.fact, QuestionEvent.event).where(
        QuestionEvent.session_id == session.id, QuestionEvent.event.in_(("skipped", "answered")),
    ).order_by(QuestionEvent.occurred_at, QuestionEvent.id))
    return {fact for fact, event in dict(events.all()).items() if event == "skipped"}


def next_question(db: Session, session: HouseholdSession, approved_digests: frozenset[str],
                  strategy: str) -> dict:
    versions = pinned_versions(db, session)
    policies = [Policy.model_validate(version.definition) for version in versions]
    approved = frozenset((version.program, version.version) for version in versions
                         if version.digest in approved_digests and digest(version.definition) == version.digest)
    question = select_question(
        policies, Facts.model_validate(session_facts(db, session)), skipped_facts(db, session),
        utc_now().astimezone(LOS_ANGELES).date(), strategy=strategy, approved=approved,
    )
    return {"revision": session.revision, "question": question}


def screen_context(db: Session, session: HouseholdSession, approved_digests: frozenset[str],
                   screened_at: datetime) -> dict:
    return {
        "date": screened_at.astimezone(LOS_ANGELES).date().isoformat(),
        "approved": [version.digest for version in pinned_versions(db, session)
                     if version.digest in approved_digests
                     and digest(version.definition) == version.digest],
    }


def record_screen(db: Session, session: HouseholdSession, approved_digests: frozenset[str],
                  screened_at: datetime) -> dict:
    facts = Facts.model_validate(session_facts(db, session))
    decisions = []
    for version in pinned_versions(db, session):
        policy = Policy.model_validate(version.definition)
        approved = version.digest in approved_digests and digest(version.definition) == version.digest
        outcome = asdict(screen(policy, facts, screened_at.astimezone(LOS_ANGELES).date(),
                                approved=approved))
        outcome = {**outcome, "explanations": list(outcome["explanations"]), "sources": list(outcome["sources"])}
        db.add(ScreeningDecision(session_id=session.id, policy_id=version.id, revision=session.revision,
                                 screened_at=screened_at, outcome=outcome))
        decisions.append({"program": version.program, "version": version.version, "title": policy.title,
                          "data_kind": "synthetic" if policy.mode == "synthetic" else "provider",
                          "digest": version.digest, **outcome})
    return {"revision": session.revision, "decisions": decisions}


def log_question(db: Session, session: HouseholdSession, fact: str, event: str) -> dict:
    db.add(QuestionEvent(session_id=session.id, revision=session.revision, fact=fact, event=event,
                         occurred_at=utc_now()))
    return {"revision": session.revision, "event": event}


def purge_expired(db: Session) -> int:
    now = utc_now()
    db.execute(delete(ModelBudget).where(ModelBudget.expires_at <= now))
    return db.execute(delete(HouseholdSession).where(HouseholdSession.expires_at <= now)).rowcount


def reserve_model_call(db: Session, session: HouseholdSession, scope: str,
                       session_limit: int, minute_limit: int, day_limit: int) -> bool:
    if session.extraction_calls >= session_limit:
        return False
    now = utc_now()
    minute = now.replace(second=0, microsecond=0)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    with db.begin_nested() as attempt:
        for start, interval, capacity in ((day, timedelta(days=1), day_limit),
                                          (minute, timedelta(minutes=1), minute_limit)):
            bucket = f"{scope}:{interval}:{start.isoformat()}"
            statement = insert(ModelBudget).values(bucket=bucket, calls=1, expires_at=start + interval)
            reserved = db.scalar(statement.on_conflict_do_update(
                index_elements=["bucket"], set_={"calls": ModelBudget.calls + 1},
                where=ModelBudget.calls < capacity,
            ).returning(ModelBudget.calls))
            if reserved is None:
                attempt.rollback()
                return False
        session.extraction_calls += 1
    return True
