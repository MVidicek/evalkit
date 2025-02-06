"""Eval run API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from server.app.db import get_db
from server.app.models.eval_run import EvalExample, EvalRun

router = APIRouter(prefix="/api/evals", tags=["evals"])


# ---------- Schemas ----------


class ExampleSubmission(BaseModel):
    input: dict[str, Any]
    expected: str | None = None
    outputs: dict[str, str]
    scores: dict[str, dict[str, dict[str, Any]]]
    latencies_ms: dict[str, float] = {}


class EvalSubmission(BaseModel):
    prompt_name: str
    prompt_version: str
    models: list[str]
    scorer_names: list[str]
    avg_score: float
    min_score: float = 0.0
    max_score: float = 0.0
    pass_rate: float = 0.0
    num_examples: int = 0
    duration_ms: float = 0.0
    total_cost: float = 0.0
    examples: list[ExampleSubmission] = []


class EvalSummary(BaseModel):
    id: str
    prompt_name: str
    prompt_version: str
    models: list[str]
    scorer_names: list[str]
    avg_score: float
    num_examples: int
    duration_ms: float
    total_cost: float
    created_at: datetime

    model_config = {"from_attributes": True}


class EvalDetail(EvalSummary):
    min_score: float
    max_score: float
    pass_rate: float
    examples: list[dict[str, Any]]


class PaginatedResponse(BaseModel):
    items: list[EvalSummary]
    total: int
    page: int
    per_page: int


# ---------- Endpoints ----------


@router.post("", status_code=201)
async def submit_eval(
    body: EvalSubmission,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Submit evaluation results from the SDK."""
    run = EvalRun(
        prompt_name=body.prompt_name,
        prompt_version=body.prompt_version,
        models=body.models,
        scorer_names=body.scorer_names,
        avg_score=body.avg_score,
        min_score=body.min_score,
        max_score=body.max_score,
        pass_rate=body.pass_rate,
        num_examples=body.num_examples or len(body.examples),
        duration_ms=body.duration_ms,
        total_cost=body.total_cost,
    )
    db.add(run)
    await db.flush()

    for ex in body.examples:
        db.add(
            EvalExample(
                run_id=run.id,
                input=ex.input,
                expected=ex.expected,
                outputs=ex.outputs,
                scores=ex.scores,
                latencies_ms=ex.latencies_ms,
            )
        )

    await db.commit()
    return {"id": run.id}


@router.get("")
async def list_evals(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    prompt_name: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    """List eval runs with pagination and optional filtering."""
    query = select(EvalRun).order_by(EvalRun.created_at.desc())
    count_query = select(func.count()).select_from(EvalRun)

    if prompt_name:
        query = query.where(EvalRun.prompt_name == prompt_name)
        count_query = count_query.where(EvalRun.prompt_name == prompt_name)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    runs = result.scalars().all()

    return PaginatedResponse(
        items=[EvalSummary.model_validate(r) for r in runs],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{eval_id}")
async def get_eval(
    eval_id: str,
    db: AsyncSession = Depends(get_db),
) -> EvalDetail:
    """Get detailed results for a specific eval run."""
    query = (
        select(EvalRun)
        .options(selectinload(EvalRun.examples))
        .where(EvalRun.id == eval_id)
    )
    result = await db.execute(query)
    run = result.scalar_one_or_none()

    if run is None:
        raise HTTPException(status_code=404, detail=f"Eval run not found: {eval_id}")

    examples = [
        {
            "id": ex.id,
            "input": ex.input,
            "expected": ex.expected,
            "outputs": ex.outputs,
            "scores": ex.scores,
            "latencies_ms": ex.latencies_ms,
        }
        for ex in run.examples
    ]

    return EvalDetail(
        id=run.id,
        prompt_name=run.prompt_name,
        prompt_version=run.prompt_version,
        models=run.models,
        scorer_names=run.scorer_names,
        avg_score=run.avg_score,
        min_score=run.min_score,
        max_score=run.max_score,
        pass_rate=run.pass_rate,
        num_examples=run.num_examples,
        duration_ms=run.duration_ms,
        total_cost=run.total_cost,
        created_at=run.created_at,
        examples=examples,
    )
