"""SQLAlchemy 2.0 async session"""
from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.settings import BASE_DIR, settings


def _resolve_sqlite_url(url: str) -> str:
    """将 sqlite+aiosqlite:///./data/app.db 转为绝对路径，并确保目录存在"""
    if url.startswith("sqlite+aiosqlite:///"):
        rel = url[len("sqlite+aiosqlite:///"):]
        path = Path(rel)
        if not path.is_absolute():
            path = BASE_DIR / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite+aiosqlite:///{path.as_posix()}"
    return url


DATABASE_URL = _resolve_sqlite_url(settings.database_url)

engine = create_async_engine(DATABASE_URL, echo=False, future=True)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session
