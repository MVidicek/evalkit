"""Evaluation service — business logic for eval operations."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from server.app.models.eval_run import EvalRun


async def get_eval_stats(db: AsyncSession) -> dict:
    """Get aggregate statistics across all evaluation runs."""
    total_query = select(func.count()).select_from(EvalRun)
    total_result = await db.execute(total_query)
    total_runs = total_result.scalar_one()

    if total_runs == 0:
        return {
            "total_runs": 0,
            "avg_score": 0.0,
            "total_cost": 0.0,
            "total_examples": 0,
            "most_tested_prompt": None,
        }

    avg_query = select(func.avg(EvalRun.avg_score))
    avg_result = await db.execute(avg_query)
    avg_score = avg_result.scalar_one() or 0.0

    cost_query = select(func.sum(EvalRun.total_cost))
    cost_result = await db.execute(cost_query)
    total_cost = cost_result.scalar_one() or 0.0

    examples_query = select(func.sum(EvalRun.num_examples))
    examples_result = await db.execute(examples_query)
    total_examples = examples_result.scalar_one() or 0

    # Most tested prompt
    prompt_query = (
        select(EvalRun.prompt_name, func.count(EvalRun.id).label("count"))
        .group_by(EvalRun.prompt_name)
        .order_by(func.count(EvalRun.id).desc())
        .limit(1)
    )
    prompt_result = await db.execute(prompt_query)
    prompt_row = prompt_result.first()
    most_tested = prompt_row[0] if prompt_row else None

    return {
        "total_runs": total_runs,
        "avg_score": round(float(avg_score), 3),
        "total_cost": round(float(total_cost), 4),
        "total_examples": int(total_examples),
        "most_tested_prompt": most_tested,
    }


async def get_recent_runs(db: AsyncSession, limit: int = 10) -> list[EvalRun]:
    """Get the most recent evaluation runs."""
    query = select(EvalRun).order_by(EvalRun.created_at.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())
