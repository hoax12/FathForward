from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from secrets import compare_digest, token_urlsafe
from threading import Lock
from time import monotonic
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from ai.ranker import rank_matches
from graph.traversal import traverse_programs
from schemas import ActionStep, ClassifiedIntent, IntakeProfile, IntakeResponse, Program, RoutingResult
from security import Guard, allowed_origins, limit

PROGRAM_DIR = Path(__file__).resolve().parent / "data" / "programs"
SESSION_TTL_SECONDS = 900
MAX_SESSIONS = 256
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StoredResult:
    owner_token: str
    expires_at: float
    result: RoutingResult


sessions: dict[str, StoredResult] = {}
session_lock = Lock()


def purge_expired(now: float) -> None:
    for session_id in [key for key, record in sessions.items() if record.expires_at <= now]:
        del sessions[session_id]


async def clean_up_sessions() -> None:
    while True:
        await asyncio.sleep(30)
        with session_lock:
            purge_expired(monotonic())


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.programs = [
        Program.model_validate_json(path.read_text(encoding="utf-8"))
        for path in sorted(PROGRAM_DIR.glob("*.json"))
    ]
    if not app.state.programs:
        raise RuntimeError("Synthetic program fixtures are missing")
    cleanup = asyncio.create_task(clean_up_sessions())
    try:
        yield
    finally:
        cleanup.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup
        with session_lock:
            sessions.clear()


public_demo = os.getenv("PATHFORWARD_PUBLIC_DEMO") == "1"
app = FastAPI(
    title="PathForward Demo API", version="0.3.0", lifespan=lifespan,
    openapi_url=None if public_demo else "/openapi.json",
)
app.add_middleware(Guard, public_demo=public_demo,
                   peer_limit=limit("HTTP_REQUESTS_PER_PEER_MINUTE", 180, 600),
                   global_limit=limit("HTTP_REQUESTS_GLOBAL_MINUTE", 1200, 6000))
if origins := allowed_origins(os.getenv("CORS_ALLOWED_ORIGINS", "")):
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "PATCH", "DELETE"],
                       allow_headers=["Authorization", "Content-Type", "Idempotency-Key"], allow_credentials=False)

extraction_enabled = False
if database_url := os.environ.get("DATABASE_URL"):
    from ai.proposals import from_environment
    from storage.api import build_router
    from storage.demo import EXTRACTION_EXAMPLES

    approved_digests = (frozenset() if public_demo else
                        frozenset(os.environ.get("PATHFORWARD_APPROVED_POLICY_DIGESTS", "").split()))
    extractor = from_environment({} if public_demo else os.environ)
    extraction_enabled = extractor.enabled
    app.include_router(build_router(database_url, approved_digests, extractor, public_demo=public_demo))

    @app.get("/api/v1/demo/extraction-examples")
    def extraction_examples():
        return {"mode": "mocked", "examples": EXTRACTION_EXAMPLES}


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": "Invalid structured intake."})


def build_routing_result(session_id: str, profile: IntakeProfile, programs: list[Program]) -> RoutingResult:
    primary_need = profile.urgent_needs[0] if profile.urgent_needs else "general_assistance"
    intent = ClassifiedIntent(primary_intent=primary_need)
    county = profile.location.county
    flags = []
    matches = []
    if county is None:
        flags.append("Select Los Angeles County to run the demo screening.")
    elif county != "Los Angeles":
        flags.append("This demo covers Los Angeles County.")
    else:
        matches = rank_matches(traverse_programs(profile, programs), intent, top_k=15)

    steps = []
    if matches:
        steps.append(ActionStep(
            description=f"Review the example criteria for {matches[0].name}.",
            program_id=matches[0].program_id,
        ))
    return RoutingResult(
        session_id=session_id, classified_intent=intent, ranked_matches=matches,
        action_plan=steps, fairness_flags=flags,
    )


@app.get("/health")
def health(request: Request) -> dict:
    return {"status": "ok", "graph_loaded": bool(request.app.state.programs),
            "program_count": len(request.app.state.programs),
            "conversation_enabled": bool(database_url), "extraction_enabled": extraction_enabled,
            "public_demo": public_demo}


@app.get("/ready")
def ready():
    if not database_url and not public_demo:
        return {"status": "ready"}
    if database_url:
        import psycopg
        from sqlalchemy.engine import make_url

        try:
            url = make_url(database_url).set(drivername="postgresql")
            with psycopg.connect(url.render_as_string(hide_password=False), connect_timeout=3,
                                 options="-c statement_timeout=2000") as connection:
                row = connection.execute("SELECT version_num FROM alembic_version").fetchone()
                if row == ("0003_model_budget",):
                    return {"status": "ready"}
        except (psycopg.Error, ValueError):
            pass
    return JSONResponse({"detail": "Storage is unavailable or migrations are pending."}, status_code=503)


@app.post("/api/intake", response_model=IntakeResponse)
def intake(profile: IntakeProfile, request: Request) -> IntakeResponse:
    session_id = str(uuid4())
    owner_token = token_urlsafe(32)
    try:
        result = build_routing_result(session_id, profile, request.app.state.programs)
    except Exception:
        logger.error("Synthetic screening failed")
        raise HTTPException(status_code=500, detail="Screening failed.") from None
    with session_lock:
        now = monotonic()
        purge_expired(now)
        if len(sessions) >= MAX_SESSIONS:
            raise HTTPException(status_code=503, detail="Demo is busy. Try again later.")
        sessions[session_id] = StoredResult(owner_token, now + SESSION_TTL_SECONDS, result)
    return IntakeResponse(session_id=session_id, owner_token=owner_token, status="complete")


def owned_result(session_id: str, authorization: str | None) -> StoredResult:
    purge_expired(monotonic())
    record = sessions.get(session_id)
    if not record or not authorization or not compare_digest(
        authorization.encode("utf-8"), f"Bearer {record.owner_token}".encode("ascii")
    ):
        raise HTTPException(status_code=404, detail="Session not found or expired.")
    return record


@app.get("/api/results/{session_id}", response_model=RoutingResult)
def get_results(session_id: str, authorization: str | None = Header(default=None)) -> RoutingResult:
    with session_lock:
        return owned_result(session_id, authorization).result


@app.delete("/api/results/{session_id}", status_code=204)
def delete_results(session_id: str, authorization: str | None = Header(default=None)) -> Response:
    with session_lock:
        owned_result(session_id, authorization)
        del sessions[session_id]
    return Response(status_code=204)


if static_dir := os.getenv("PATHFORWARD_STATIC_DIR"):
    ui = Path(static_dir)
    app.mount("/assets", StaticFiles(directory=ui / "assets"), name="assets")

    @app.get("/{browser_path:path}", include_in_schema=False)
    def index(browser_path: str):
        if (browser_path == "api" or browser_path.startswith("api/")
                or public_demo and browser_path in {"docs", "redoc", "openapi.json"}):
            raise HTTPException(status_code=404, detail="Route unavailable.")
        return FileResponse(ui / "index.html")
