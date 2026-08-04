"""FastAPI 入口 —— 易错反馈 Agent."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from feedback_agent.api.routes import router
from feedback_agent.core.config import get_config
from feedback_agent.core.models import Base


config = get_config()
engine = create_async_engine(config.database_url, echo=False)
async_session_factory = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Feedback Agent",
    description="易错反馈 Agent —— 基于标签错误率的反馈驱动练习增强系统",
    version="0.1.0",
    lifespan=lifespan,
)


async def get_session():
    async with async_session_factory() as session:
        yield session


router.dependency_overrides[router.get_session] = get_session  # type: ignore[attr-defined]
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok", "agent": "feedback"}
