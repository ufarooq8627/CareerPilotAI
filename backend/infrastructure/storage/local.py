import re
from pathlib import Path
from uuid import uuid4

import aiofiles


class LocalStorageProvider:
    """Store resume uploads beneath the backend media directory."""

    def __init__(self, base_path: Path | None = None) -> None:
        self.resumes_dir = base_path or Path(__file__).resolve().parents[2] / "media" / "resumes"

    async def save_file(self, original_filename: str, file_content: bytes) -> str:
        """Save uploaded content and return a storage-relative file path."""
        self.resumes_dir.mkdir(parents=True, exist_ok=True)
        safe_name = self._safe_filename(original_filename)
        unique_name = f"{uuid4().hex}_{safe_name}"
        file_path = self.resumes_dir / unique_name

        async with aiofiles.open(file_path, "wb") as stored_file:
            await stored_file.write(file_content)

        return f"resumes/{unique_name}"

    def resolve_file_path(self, relative_path: str) -> Path:
        """Resolve a stored path without allowing directory traversal."""
        return self.resumes_dir / Path(relative_path).name

    @staticmethod
    def _safe_filename(original_filename: str) -> str:
        filename = Path(original_filename or "resume").name
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
        return safe_name or "resume"
