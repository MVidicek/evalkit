"""Prompt version API endpoints."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from server.app.db import get_db
from server.app.models.prompt_version import PromptVersion

router = APIRouter(prefix="/api/prompts", tags=["prompts"])


class PromptCreate(BaseModel):
    name: str
    template: str
    version: str


class PromptSummary(BaseModel):
    name: str
    latest_version: str
    version_count: int
    created_at: datetime


class PromptDetail(BaseModel):
    id: str
    name: str
    template: str
    version: str
    content_hash: str
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("")
async def list_prompts(
    db: AsyncSession = Depends(get_db),
) -> list[PromptSummary]:
    """List all prompts grouped by name with latest version info."""
    # Get distinct prompt names with their version counts
    query = (
        select(
            PromptVersion.name,
            func.count(PromptVersion.id).label("version_count"),
            func.min(PromptVersion.created_at).label("created_at"),
        )
        .group_by(PromptVersion.name)
        .order_by(PromptVersion.name)
    )
    result = await db.execute(query)
    rows = result.all()

    summaries = []
    for row in rows:
        # Get latest version for this prompt
        latest_q = (
            select(PromptVersion.version)
            .where(PromptVersion.name == row.name)
            .order_by(PromptVersion.created_at.desc())
            .limit(1)
        )
        latest_result = await db.execute(latest_q)
        latest_version = latest_result.scalar_one_or_none() or "0.0"

        summaries.append(
            PromptSummary(
                name=row.name,
                latest_version=latest_version,
                version_count=row.version_count,
                created_at=row.created_at,
            )
        )

    return summaries


@router.get("/{prompt_name}")
async def get_prompt(
    prompt_name: str,
    db: AsyncSession = Depends(get_db),
) -> list[PromptDetail]:
    """Get all versions of a prompt by name."""
    query = (
        select(PromptVersion)
        .where(PromptVersion.name == prompt_name)
        .order_by(PromptVersion.created_at.desc())
    )
    result = await db.execute(query)
    versions = result.scalars().all()

    if not versions:
        raise HTTPException(status_code=404, detail=f"Prompt not found: {prompt_name}")

    return [PromptDetail.model_validate(v) for v in versions]


@router.post("", status_code=201)
async def create_prompt(
    body: PromptCreate,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Create or update a prompt version."""
    content_hash = hashlib.sha256(body.template.encode()).hexdigest()[:16]

    # Check if this exact version already exists
    existing = await db.execute(
        select(PromptVersion).where(
            PromptVersion.name == body.name,
            PromptVersion.content_hash == content_hash,
        )
    )
    if existing.scalar_one_or_none():
        return {"status": "unchanged", "id": ""}

    pv = PromptVersion(
        name=body.name,
        template=body.template,
        version=body.version,
        content_hash=content_hash,
    )
    db.add(pv)
    await db.commit()
    return {"status": "created", "id": pv.id}
