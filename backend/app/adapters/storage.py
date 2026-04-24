"""对象存储适配（本地文件系统实现，接口预留 S3）"""
from __future__ import annotations

import shutil
from pathlib import Path

from app.settings import settings


class LocalStorage:
    """本地文件存储。布局：
    {root}/raw/{document_id}/origin.{ext}
    {root}/parsed/{document_id}/full.md | layout.json | ...
    {root}/extractions/{document_id}/enhanced.jsonl
    """

    def __init__(self, root: Path | None = None):
        self.root: Path = root or settings.storage_root_path
        self.root.mkdir(parents=True, exist_ok=True)

    # --- URI 生成 ---
    def raw_uri(self, document_id: str, filename: str) -> str:
        return f"local://{self.root.as_posix()}/raw/{document_id}/{filename}"

    def raw_path(self, document_id: str, filename: str) -> Path:
        p = self.root / "raw" / document_id / filename
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def parsed_dir(self, document_id: str) -> Path:
        p = self.root / "parsed" / document_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def parsed_path(self, document_id: str, name: str) -> Path:
        return self.parsed_dir(document_id) / name

    def extractions_dir(self, document_id: str) -> Path:
        p = self.root / "extractions" / document_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    # --- 基本操作 ---
    def write_bytes(self, path: Path, data: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def write_text(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read_text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def delete_document(self, document_id: str) -> None:
        for sub in ("raw", "parsed", "extractions"):
            p = self.root / sub / document_id
            if p.exists():
                shutil.rmtree(p, ignore_errors=True)


storage = LocalStorage()
