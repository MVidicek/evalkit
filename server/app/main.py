"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.app.api import datasets, evals, prompts
from server.app.config import settings
from server.app.db import init_db
from server.app.services.eval_service import get_eval_stats, get_recent_runs
from server.app.db import get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="EvalKit API",
    description="Dashboard backend for EvalKit — LLM evaluation platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(evals.router)
app.include_router(prompts.router)
app.include_router(datasets.router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/stats")
async def stats(db=None):
    """Get dashboard overview statistics."""
    # When called directly without DI, create a session
    from server.app.db import async_session

    async with async_session() as session:
        return await get_eval_stats(session)
