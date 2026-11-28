import hashlib
import json
import re
import unicodedata
from collections.abc import Iterable
from typing import Any

from pipeline.config import ROOT, Settings

PARSER_VERSION = "1"
CONTRACT_VERSION = "1"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(value: Any) -> str:
    return sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode())


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).replace("\r\n", "\n").replace("\r", "\n")


def compact(text: str) -> str:
    return re.sub(r"\s+", "", normalize(text))


def text_fingerprint(pages: Iterable[tuple[str, str, str]]) -> str | None:
    canonical = [[compact(field) for field in page] for page in pages]
    # Preserve the position of empty slides for source references.
    return digest(canonical) if any(any(page) for page in canonical) else None


def extract_version(settings: Settings) -> str:
    prompt = (ROOT / "prompts/extract_prompt.md").read_bytes()
    return digest([CONTRACT_VERSION, sha256(prompt), settings.extract_api_url, settings.extract_model,
                   settings.extract_model_revision, settings.chunk_tokens, settings.token_encoding,
                   settings.model_max_output_tokens])


def pipeline_version(settings: Settings) -> str:
    return digest([PARSER_VERSION, extract_version(settings), settings.noise_patterns])
