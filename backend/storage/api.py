import asyncio
from contextlib import asynccontextmanager, suppress
import logging
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from policy.engine import FactName, Facts
from storage import service
from ai.proposals import Extractor, MAX_CALLS_PER_SESSION

logger = logging.getLogger(__name__)
Authorization = Annotated[str | None, Header()]
Idempotency = Annotated[UUID, Header(alias="Idempotency-Key")]


class SyntheticSession(BaseModel):
    model_config = ConfigDict(extra="forbid")
    synthetic: Literal[True]
    demo: bool = False


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(strict=True, ge=0)


class FactUpdate(Revision):
    facts: Facts
    answered_question: FactName | None = None


class QuestionUpdate(Revision):
    fact: FactName
    event: Literal["shown", "answered", "skipped"]


class ExtractionRequest(Revision):
    text: Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=1000)]


def build_router(database_url: str, approved_digests: frozenset[str],
                 extractor: Extractor | None = None) -> APIRouter:
    extractor = extractor or Extractor()
    engine = create_engine(database_url, pool_pre_ping=True, hide_parameters=True)
    open_transaction = sessionmaker(engine).begin

    def transaction(action):
        try:
            with open_transaction() as db:
                return action(db)
        except service.MissingSession:
            raise HTTPException(status_code=404, detail="Session not found or expired.") from None
        except service.Conflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from None
        except SQLAlchemyError:
            logger.error("Phase 1 database operation failed")
            raise HTTPException(status_code=503, detail="Screening storage is unavailable.") from None

    def cleanup():
        with open_transaction() as db:
            service.purge_expired(db)

    async def retention_loop():
        while True:
            try:
                await asyncio.to_thread(cleanup)
            except SQLAlchemyError:
                logger.error("Phase 1 retention cleanup failed")
            await asyncio.sleep(60)

    @asynccontextmanager
    async def lifespan(app):
        retention = asyncio.create_task(retention_loop())
        try:
            yield
        finally:
            retention.cancel()
            with suppress(asyncio.CancelledError):
                await retention
            engine.dispose()

    router = APIRouter(prefix="/api/v1/sessions", lifespan=lifespan)

    @router.post("", status_code=201)
    def create(request: SyntheticSession):
        return transaction(lambda db: service.create_session(db, demo=request.demo))

    @router.get("/{session_id}")
    def snapshot(session_id: UUID, authorization: Authorization = None):
        return transaction(lambda db: service.session_snapshot(
            db, service.owned_session(db, session_id, authorization),
        ))

    @router.get("/{session_id}/next-question")
    def next_prompt(session_id: UUID, strategy: Literal["adaptive", "static"] = "adaptive",
                    authorization: Authorization = None):
        return transaction(lambda db: service.next_question(
            db, service.owned_session(db, session_id, authorization), approved_digests, strategy,
        ))

    def mutate(session_id, authorization, key, operation, revision, payload, action):
        def apply(db):
            session = service.owned_session(db, session_id, authorization)
            return service.transact(db, session, key, operation, revision, payload,
                                    lambda: action(db, session))
        return transaction(apply)

    @router.patch("/{session_id}/facts")
    def update(session_id: UUID, request: FactUpdate, idempotency_key: Idempotency,
               authorization: Authorization = None):
        changes = request.facts.model_dump(exclude_unset=True)
        if not changes:
            raise HTTPException(status_code=422, detail="Supply at least one fact.")
        if request.answered_question and changes.get(request.answered_question) is None:
            raise HTTPException(status_code=422, detail="The confirmed answer is missing.")

        def apply(db, session):
            result = service.update_facts(db, session, changes)
            if request.answered_question:
                service.log_question(db, session, request.answered_question, "answered")
            return result

        payload = changes if not request.answered_question else {
            "facts": changes, "answered_question": request.answered_question,
        }
        return mutate(session_id, authorization, idempotency_key, "facts",
                      request.expected_revision, payload, apply)

    @router.post("/{session_id}/screen")
    def run_screen(session_id: UUID, request: Revision, idempotency_key: Idempotency,
                   authorization: Authorization = None):
        def apply(db):
            session = service.owned_session(db, session_id, authorization)
            screened_at = service.utc_now()
            context = service.screen_context(db, session, approved_digests, screened_at)
            return service.transact(
                db, session, idempotency_key, "screen", request.expected_revision, context,
                lambda: service.record_screen(db, session, approved_digests, screened_at),
            )
        return transaction(apply)

    @router.post("/{session_id}/questions")
    def question(session_id: UUID, request: QuestionUpdate, idempotency_key: Idempotency,
                 authorization: Authorization = None):
        payload = request.model_dump(exclude={"expected_revision"})
        return mutate(session_id, authorization, idempotency_key, "question",
                      request.expected_revision, payload,
                      lambda db, session: service.log_question(db, session, **payload))

    @router.post("/{session_id}/extract")
    async def extract(session_id: UUID, request: ExtractionRequest, authorization: Authorization = None):
        def current(db):
            session = service.owned_session(db, session_id, authorization)
            if session.revision != request.expected_revision:
                raise service.Conflict("Session revision has changed.")
            return session

        if not extractor.enabled:
            await run_in_threadpool(transaction, lambda db: current(db).id)
            return {"status": "disabled", "proposals": {}}

        def reserve_call(db):
            session = current(db)
            if session.extraction_calls >= MAX_CALLS_PER_SESSION:
                return False
            session.extraction_calls += 1
            return True

        async def reserve():
            return await run_in_threadpool(transaction, reserve_call)

        result = await extractor.extract(request.text, reserve)
        facts = await run_in_threadpool(transaction, lambda db: service.session_facts(db, current(db)))
        pending = {fact: value for fact, value in result.proposals.model_dump(exclude_none=True).items()
                   if facts.get(fact) is None}
        return {"status": result.status, "proposals": pending}

    @router.delete("/{session_id}", status_code=204)
    def remove(session_id: UUID, authorization: Authorization = None):
        def apply(db):
            db.delete(service.owned_session(db, session_id, authorization))
        transaction(apply)
        return Response(status_code=204)

    return router
