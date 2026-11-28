from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql://notes:notes_local@localhost:5432/notes"
    redis_url: str = "redis://localhost:6379/0"
    storage_dir: Path = ROOT / "storage"
    extract_api_key: SecretStr = SecretStr("")
    extract_api_url: str = ""
    extract_model: str = ""
    extract_model_revision: str = "1"
    extract_concurrency: Annotated[int, Field(ge=1, le=32)] = 5
    chunk_tokens: Annotated[int, Field(ge=8)] = 1200
    token_encoding: str = "cl100k_base"
    extract_retries: Annotated[int, Field(ge=0, le=2)] = 2
    model_timeout_seconds: Annotated[float, Field(gt=0)] = 35
    model_max_output_tokens: Annotated[int, Field(gt=0)] = 1500
    job_timeout_seconds: Annotated[int, Field(gt=0)] = 1800
    max_upload_mb: Annotated[int, Field(gt=0)] = 40
    max_unpacked_mb: Annotated[int, Field(gt=0)] = 240
    max_slides: Annotated[int, Field(gt=0)] = 300
    noise_patterns: tuple[str, ...] = (
        r"^(?:第\s*\d+\s*页(?:\s*(?:/|共)\s*\d+\s*页?)?|\d+(?:\s*/\s*\d+)?)$",
        r"^第\s*[\d一二三四五六七八九十百零]+\s*章$",
        r"^(?:目录|课程目录|提纲|agenda|table of contents|contents)[:：]?$",
        r"^(?:致谢|谢谢|谢谢观看|感谢聆听|thank you|thanks|q\s*&\s*a)[!！。]?$",
        r"^(?:过渡页|transition|章节分隔)$",
    )


def log_event(event: str, trace_id: str, **fields: object) -> None:
    import json

    print(json.dumps({"event": event, "trace_id": trace_id, **fields}, ensure_ascii=False), flush=True)
