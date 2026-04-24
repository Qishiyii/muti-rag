"""应用配置 - pydantic-settings 读取 .env"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 应用
    app_env: Literal["dev", "staging", "prod"] = "dev"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"

    # 数据库
    database_url: str = "sqlite+aiosqlite:///./data/app.db"

    # 存储
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_root: str = "./data/storage"

    # MinerU
    mineru_api_token: str = ""
    mineru_base_url: str = "https://mineru.net/api/v4"
    mineru_model_version: str = "pipeline"
    mineru_language: str = "ch"
    mineru_poll_interval: int = 3
    mineru_max_retries: int = 100

    # DeepSeek
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model_id: str = "deepseek-chat"

    # FAISS
    faiss_index_dir: str = "./data/faiss"
    embedding_dim: int = 384

    # 上传
    max_upload_bytes: int = 209_715_200  # 200 MB

    # CORS
    cors_origins: str = "*"

    # 便利属性
    @property
    def storage_root_path(self) -> Path:
        p = Path(self.storage_local_root)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def faiss_dir_path(self) -> Path:
        p = Path(self.faiss_index_dir)
        if not p.is_absolute():
            p = BASE_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def mineru_mock_mode(self) -> bool:
        return not bool(self.mineru_api_token)

    @property
    def llm_mock_mode(self) -> bool:
        return not bool(self.deepseek_api_key)

    def cors_origin_list(self) -> list[str]:
        if self.cors_origins == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
