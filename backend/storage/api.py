import asyncio
from contextlib import asynccontextmanager, suppress
import logging
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from policy.engine import FactName, Facts
from storage import service

logger = logging.getLogger(__name__)
Authorization = Annotated[str | None, Header()]
Idempotency = Annotated[UUID, Header(alias="Idempotency-Key")]


class SyntheticSession(BaseModel):
    model_config = ConfigDict(extra="forbid")
    synthetic: Literal[True]


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(strict=True, ge=0)


class FactUpdate(Revision):
    facts: Facts


class QuestionUpdate(Revision):
    fact: FactName
    event: Literal["shown", "answered", "skipped"]


def build_router(database_url: str, approved_digests: frozenset[str]) -> APIRouter:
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
        return transaction(service.create_session)

    @router.get("/{session_id}")
    def snapshot(session_id: UUID, authorization: Authorization = None):
        return transaction(lambda db: service.session_snapshot(
            db, service.owned_session(db, session_id, authorization),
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
        return mutate(session_id, authorization, idempotency_key, "facts",
                      request.expected_revision, changes,
                      lambda db, session: service.update_facts(db, session, changes))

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

    @router.delete("/{session_id}", status_code=204)
    def remove(session_id: UUID, authorization: Authorization = None):
        def apply(db):
            db.delete(service.owned_session(db, session_id, authorization))
        transaction(apply)
        return Response(status_code=204)

    return router
