"""FounderLoop FastAPI composition root."""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import Body, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from founderloop.adapters.sqlite.decision_repository import SQLiteDecisionRepository
from founderloop.adapters.sqlite.signal_repository import SQLiteSignalRepository
from founderloop.application.body_limit import RequestBodyLimitMiddleware
from founderloop.application.idempotency import IdempotencyRegistry
from founderloop.application.ledger_reader import list_ledger_decisions
from founderloop.application.single_writer import SingleWriterLock
from founderloop.application.snapshot import build_demo_snapshot
from founderloop.application.workflow_jobs import WorkflowJobRegistry
from founderloop.domain.enums import SourceType
from founderloop.domain.errors import DomainError
from founderloop.domain.models import ProductSignal
from founderloop.ports.models import SignalQuery

MAX_BATCH_SIGNALS = 100
MAX_REQUEST_BYTES = 8 * 1024 * 1024


class _StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InvestigationRequest(_StrictRequest):
    cohort_ref: str | None = None
    window: str = "7d"


class HypothesisRequest(_StrictRequest):
    evidence_signal_ids: list[UUID] = Field(min_length=1, max_length=1000)
    target_metric: dict[str, Any]


class ArenaRequest(_StrictRequest):
    hypothesis_id: str = Field(pattern=r"^HYP-[0-9]{6}$")


class DecisionRequest(_StrictRequest):
    evaluation_id: UUID


def _problem(
    *,
    request: Request,
    status: int,
    code: str,
    title: str,
    detail: str,
    errors: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    body = {
        "type": f"https://founderloop.local/problems/{code.lower().replace('_', '-')}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "code": code,
        "request_id": str(uuid4()),
        "errors": errors or [],
    }
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


def _validation_errors(exc: RequestValidationError | ValidationError) -> list[dict[str, Any]]:
    return [
        {
            "loc": [str(part) for part in error.get("loc", ())],
            "msg": str(error.get("msg", "invalid value")),
            "type": str(error.get("type", "validation_error")),
        }
        for error in exc.errors()
    ]


def _settings() -> dict[str, Any]:
    database_path = Path(os.getenv("FOUNDERLOOP_DATABASE_PATH", "state/founderloop.sqlite3"))
    return {
        "database_path": database_path,
        "ledger_path": Path(os.getenv("FOUNDERLOOP_LEDGER_PATH", "state/DECISIONS.md")),
        "org_id": os.getenv(
            "FOUNDERLOOP_DEVELOPMENT_ORG_ID", "3f654879-23a8-49f1-889f-f198438e393a"
        ),
        "provider_mode": os.getenv("FOUNDERLOOP_PROVIDER_MODE", "deterministic"),
        "role": os.getenv("FOUNDERLOOP_DEVELOPMENT_ROLE", "operator"),
        "network_disabled": os.getenv("FOUNDERLOOP_DISABLE_NETWORK", "1") == "1",
    }


def create_app() -> FastAPI:
    """Compose a fresh, isolated application from ``FOUNDERLOOP_*`` settings."""

    settings = _settings()
    signal_repository = SQLiteSignalRepository(settings["database_path"])
    decision_repository = SQLiteDecisionRepository(
        database_path=settings["database_path"], projection_path=settings["ledger_path"]
    )
    idempotency = IdempotencyRegistry(settings["database_path"])
    workflow_jobs = WorkflowJobRegistry(settings["database_path"])
    writer_lock = SingleWriterLock(settings["database_path"])

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        writer_lock.acquire()
        try:
            signal_repository.initialize()
            decision_repository.initialize()
            idempotency.initialize()
            workflow_jobs.initialize()
            app.state.signal_repository = signal_repository
            app.state.decision_repository = decision_repository
            yield
        finally:
            writer_lock.release()

    role_rank = {"viewer": 0, "analyst": 1, "operator": 2, "admin": 3}

    def authorized(minimum_role: str) -> bool:
        return role_rank.get(str(settings["role"]), -1) >= role_rank[minimum_role]

    app = FastAPI(
        title="FounderLoop API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(RequestBodyLimitMiddleware, max_bytes=MAX_REQUEST_BYTES)

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _problem(
            request=request,
            status=422,
            code="VALIDATION_ERROR",
            title="Request validation failed",
            detail="The request does not match the versioned API contract.",
            errors=_validation_errors(exc),
        )

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        status = {
            "SIGNAL_CONFLICT": 409,
            "IDEMPOTENCY_KEY_REUSED": 409,
            "LEDGER_INTEGRITY_FAILURE": 503,
        }.get(exc.code, 400)
        return _problem(
            request=request,
            status=status,
            code=exc.code,
            title="Request conflict" if status == 409 else "Request rejected",
            detail=str(exc),
        )

    @app.get("/health/live", tags=["health"])
    def health_live() -> dict[str, str]:
        return {"status": "live"}

    @app.get("/health/ready", tags=["health"])
    def health_ready() -> JSONResponse:
        verification = decision_repository.verify_chain(settings["org_id"])
        ready = verification.valid and settings["provider_mode"] == "deterministic"
        body = {
            "status": "ready" if ready else "not_ready",
            "database": "ready",
            "ledger": "verified" if verification.valid else "failed",
            "provider": {
                "kind": settings["provider_mode"],
                "network_used": False,
                "network_disabled": settings["network_disabled"],
            },
        }
        return JSONResponse(body, status_code=200 if ready else 503)

    @app.post("/api/v1/signals", status_code=201, tags=["signals"])
    def create_signal(
        request: Request,
        signal: Annotated[ProductSignal, Body()],
        idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    ) -> JSONResponse:
        payload = signal.model_dump(mode="json")
        if not authorized("analyst"):
            return _problem(
                request=request,
                status=403,
                code="ROLE_FORBIDDEN",
                title="Insufficient role",
                detail="The development principal cannot mutate signals.",
            )
        if str(signal.org_id) != settings["org_id"]:
            return _problem(
                request=request,
                status=403,
                code="TENANT_SCOPE_VIOLATION",
                title="Organization scope mismatch",
                detail="The signal organization does not match the development principal.",
            )
        invalid_key = not 8 <= len(idempotency_key) <= 128 or not idempotency_key.isprintable()
        if invalid_key:
            return _problem(
                request=request,
                status=422,
                code="VALIDATION_ERROR",
                title="Invalid idempotency key",
                detail="Idempotency-Key must contain 8 to 128 printable characters.",
            )
        key_state = idempotency.claim(
            org_id=str(signal.org_id),
            route="POST /api/v1/signals",
            key=idempotency_key,
            body=payload,
        )
        if key_state == "conflict":
            return _problem(
                request=request,
                status=409,
                code="IDEMPOTENCY_KEY_REUSED",
                title="Idempotency key conflict",
                detail="The idempotency key was already used with a different request body.",
            )

        stored, created = signal_repository.add(signal)
        response = stored.model_dump(mode="json")
        response["duplicate"] = not created
        return JSONResponse(response, status_code=201 if created else 200)

    @app.get("/api/v1/signals", tags=["signals"])
    def list_signals(
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
        offset: Annotated[int, Query(ge=0)] = 0,
        source_type: SourceType | None = None,
    ) -> dict[str, Any]:
        page = signal_repository.list(
            settings["org_id"],
            SignalQuery(
                limit=limit,
                offset=offset,
                source_type=source_type,
            ),
        )
        return {
            "items": [item.model_dump(mode="json") for item in page.items],
            "total": page.total,
        }

    @app.post("/api/v1/signals/batch", status_code=207, tags=["signals"])
    async def create_signal_batch(request: Request) -> JSONResponse:
        chunks: list[bytes] = []
        byte_count = 0
        async for chunk in request.stream():
            byte_count += len(chunk)
            if byte_count > MAX_REQUEST_BYTES:
                return _problem(
                    request=request,
                    status=413,
                    code="REQUEST_SIZE_EXCEEDED",
                    title="Request size exceeded",
                    detail=f"The request body may not exceed {MAX_REQUEST_BYTES} bytes.",
                )
            chunks.append(chunk)
        try:
            document = json.loads(b"".join(chunks))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return _problem(
                request=request,
                status=422,
                code="VALIDATION_ERROR",
                title="Invalid JSON",
                detail="The request body must be valid JSON.",
            )
        raw_signals = document.get("signals") if isinstance(document, dict) else None
        if not isinstance(raw_signals, list):
            return _problem(
                request=request,
                status=422,
                code="VALIDATION_ERROR",
                title="Request validation failed",
                detail="signals must be an array.",
            )
        if len(raw_signals) > MAX_BATCH_SIGNALS:
            return _problem(
                request=request,
                status=413,
                code="BATCH_LIMIT_EXCEEDED",
                title="Batch limit exceeded",
                detail=f"A batch may contain at most {MAX_BATCH_SIGNALS} signals.",
            )
        if not raw_signals:
            return _problem(
                request=request,
                status=422,
                code="VALIDATION_ERROR",
                title="Request validation failed",
                detail="signals must contain at least one item.",
            )
        idempotency_key = request.headers.get("Idempotency-Key")
        if idempotency_key is None:
            return _problem(
                request=request,
                status=422,
                code="VALIDATION_ERROR",
                title="Missing idempotency key",
                detail="Idempotency-Key is required for batch mutations.",
            )
        if not 8 <= len(idempotency_key) <= 128 or not idempotency_key.isprintable():
            return _problem(
                request=request,
                status=422,
                code="VALIDATION_ERROR",
                title="Invalid idempotency key",
                detail="Idempotency-Key must contain 8 to 128 printable characters.",
            )
        if not authorized("analyst"):
            return _problem(
                request=request,
                status=403,
                code="ROLE_FORBIDDEN",
                title="Insufficient role",
                detail="The development principal cannot mutate signals.",
            )
        key_state = idempotency.claim(
            org_id=settings["org_id"],
            route="POST /api/v1/signals/batch",
            key=idempotency_key,
            body=document,
        )
        if key_state == "conflict":
            return _problem(
                request=request,
                status=409,
                code="IDEMPOTENCY_KEY_REUSED",
                title="Idempotency key conflict",
                detail="The idempotency key was already used with a different request body.",
            )

        results: list[dict[str, Any]] = []
        for index, item in enumerate(raw_signals):
            try:
                signal = ProductSignal.model_validate(item)
                if str(signal.org_id) != settings["org_id"]:
                    results.append(
                        {
                            "index": index,
                            "status": 403,
                            "code": "TENANT_SCOPE_VIOLATION",
                        }
                    )
                    continue
                stored, created = signal_repository.add(signal)
                results.append(
                    {
                        "index": index,
                        "signal_id": str(stored.signal_id),
                        "status": 201 if created else 200,
                        "duplicate": not created,
                    }
                )
            except ValidationError as exc:
                results.append(
                    {
                        "index": index,
                        "status": 422,
                        "code": "VALIDATION_ERROR",
                        "errors": _validation_errors(exc),
                    }
                )
            except DomainError as exc:
                results.append({"index": index, "status": 409, "code": exc.code})
        return JSONResponse({"items": results, "total": len(results)}, status_code=207)

    @app.post("/api/v1/investigations", status_code=202, tags=["workflow"])
    def create_investigation(
        request: Request,
        body: InvestigationRequest,
        key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
    ) -> Any:
        if not authorized("analyst"):
            return _problem(
                request=request,
                status=403,
                code="ROLE_FORBIDDEN",
                title="Insufficient role",
                detail="The development principal cannot create investigations.",
            )
        return workflow_jobs.create_or_replay(
            org_id=settings["org_id"],
            kind="investigation",
            idempotency_key=key,
            body=body.model_dump(mode="json"),
        )[0]

    @app.post("/api/v1/hypotheses", status_code=202, tags=["workflow"])
    def create_hypothesis(
        request: Request,
        body: HypothesisRequest,
        key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
    ) -> Any:
        if not authorized("analyst"):
            return _problem(
                request=request,
                status=403,
                code="ROLE_FORBIDDEN",
                title="Insufficient role",
                detail="The development principal cannot create hypotheses.",
            )
        return workflow_jobs.create_or_replay(
            org_id=settings["org_id"],
            kind="hypothesis",
            idempotency_key=key,
            body=body.model_dump(mode="json"),
        )[0]

    @app.post("/api/v1/arenas", status_code=202, tags=["workflow"])
    def create_arena(
        request: Request,
        body: ArenaRequest,
        key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
    ) -> Any:
        if not authorized("analyst"):
            return _problem(
                request=request,
                status=403,
                code="ROLE_FORBIDDEN",
                title="Insufficient role",
                detail="The development principal cannot create arenas.",
            )
        return workflow_jobs.create_or_replay(
            org_id=settings["org_id"],
            kind="arena",
            idempotency_key=key,
            body=body.model_dump(mode="json"),
        )[0]

    @app.post("/api/v1/decisions", status_code=202, tags=["workflow"])
    def create_decision(
        request: Request,
        body: DecisionRequest,
        key: Annotated[str, Header(alias="Idempotency-Key", min_length=8, max_length=128)],
    ) -> Any:
        if not authorized("operator"):
            return _problem(
                request=request,
                status=403,
                code="ROLE_FORBIDDEN",
                title="Insufficient role",
                detail="The development principal cannot create decision jobs.",
            )
        return workflow_jobs.create_or_replay(
            org_id=settings["org_id"],
            kind="decision",
            idempotency_key=key,
            body=body.model_dump(mode="json"),
        )[0]

    @app.get("/api/v1/decisions", tags=["workflow"])
    def list_decisions() -> dict[str, Any]:
        items = list_ledger_decisions(decision_repository, org_id=settings["org_id"])
        return {"items": items, "total": len(items)}

    @app.get("/api/v1/demo/golden-path", tags=["demo"])
    def golden_path_snapshot() -> dict[str, Any]:
        return build_demo_snapshot()

    return app


app = create_app()
