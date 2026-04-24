"""FastAPI 依赖注入"""
from __future__ import annotations

from app.db.session import async_session_maker, get_db

__all__ = ["get_db", "async_session_maker"]
