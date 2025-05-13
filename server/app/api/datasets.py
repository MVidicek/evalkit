"""Dataset API endpoints."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.app.config import settings
from server.app.db import get_db
from server.app.models.dataset import DatasetRecord

router = APIRouter(prefix="/api/datasets", tags=["datasets"])

MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB


class DatasetSummary(BaseModel):
    id: str
    name: str
    row_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("")
async def list_datasets(
    db: AsyncSession = Depends(get_db),
) -> list[DatasetSummary]:
    """List all registered datasets."""
    query = select(DatasetRecord).order_by(DatasetRecord.created_at.desc())
    result = await db.execute(query)
    records = result.scalars().all()
    return [DatasetSummary.model_validate(r) for r in records]


@router.post("", status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str = Form(None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Upload a dataset file (CSV, JSON, or JSONL)."""
    if file.filename is None:
        raise HTTPException(status_code=400, detail="No file provided")

    # Sanitize filename to prevent path traversal
    safe_filename = Path(file.filename).name
    if not safe_filename or safe_filename.startswith("."):
        raise HTTPException(status_code=400, detail="Invalid filename")

    dataset_name = name or safe_filename.rsplit(".", 1)[0]
    content = await file.read()

    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 10 MB)")

    text = content.decode("utf-8")

    # Count rows based on format
    row_count = 0
    if safe_filename.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        row_count = sum(1 for _ in reader)
    elif safe_filename.endswith(".json"):
        data = json.loads(text)
        if isinstance(data, list):
            row_count = len(data)
    elif safe_filename.endswith(".jsonl"):
        row_count = sum(1 for line in text.strip().split("\n") if line.strip())
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format")

    # Save file to data directory
    data_dir = settings.data_dir / "datasets"
    data_dir.mkdir(parents=True, exist_ok=True)
    file_path = data_dir / safe_filename
    file_path.write_text(text, encoding="utf-8")

    record = DatasetRecord(
        name=dataset_name,
        path=str(file_path),
        row_count=row_count,
    )
    db.add(record)
    return {"id": record.id, "name": dataset_name, "row_count": str(row_count)}


@router.get("/{dataset_id}")
async def get_dataset(
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
) -> DatasetSummary:
    """Get dataset info by ID."""
    result = await db.execute(
        select(DatasetRecord).where(DatasetRecord.id == dataset_id)
    )
    record = result.scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=404, detail=f"Dataset not found: {dataset_id}")
    return DatasetSummary.model_validate(record)
