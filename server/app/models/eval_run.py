"""EvalRun and EvalExample database models."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.app.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _gen_id() -> str:
    return uuid.uuid4().hex[:16]


class EvalRun(Base):
    __tablename__ = "eval_runs"

    id: Mapped[str] = mapped_column(String(16), primary_key=True, default=_gen_id)
    prompt_name: Mapped[str] = mapped_column(String(255), index=True)
    prompt_version: Mapped[str] = mapped_column(String(50))
    models: Mapped[list] = mapped_column(JSON, default=list)
    scorer_names: Mapped[list] = mapped_column(JSON, default=list)
    avg_score: Mapped[float] = mapped_column(Float, default=0.0)
    min_score: Mapped[float] = mapped_column(Float, default=0.0)
    max_score: Mapped[float] = mapped_column(Float, default=0.0)
    pass_rate: Mapped[float] = mapped_column(Float, default=0.0)
    num_examples: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    total_cost: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)

    examples: Mapped[list[EvalExample]] = relationship(
        "EvalExample", back_populates="run", cascade="all, delete-orphan"
    )


class EvalExample(Base):
    __tablename__ = "eval_examples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(
        String(16), ForeignKey("eval_runs.id", ondelete="CASCADE"), index=True
    )
    input: Mapped[dict] = mapped_column(JSON, default=dict)
    expected: Mapped[str | None] = mapped_column(Text, nullable=True)
    outputs: Mapped[dict] = mapped_column(JSON, default=dict)  # model -> text
    scores: Mapped[dict] = mapped_column(JSON, default=dict)  # model -> {scorer: {score, reasoning}}
    latencies_ms: Mapped[dict] = mapped_column(JSON, default=dict)

    run: Mapped[EvalRun] = relationship("EvalRun", back_populates="examples")
