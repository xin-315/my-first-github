import asyncio
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Literal

import httpx
import tiktoken
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

from pipeline.config import ROOT, Settings
from pipeline.fingerprint import compact, normalize

PointType = Literal["定义", "公式", "流程", "对比", "例子", "易错"]
NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Point(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    type: PointType
    text: NonBlank
    terms: list[NonBlank]
    importance: Annotated[int, Field(ge=1, le=3)]


class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    slide: Annotated[int, Field(ge=1)]
    topic: NonBlank
    points: list[Point]

    @model_validator(mode="after")
    def unique_points(self) -> "Extraction":
        keys = [compact(point.text) for point in self.points]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate_points")
        return self


@dataclass
class Usage:
    requests: int = 0
    first_attempts: int = 0
    first_passed: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reused_chunks: int = 0


class ExtractError(RuntimeError):
    pass


@lru_cache(maxsize=8)
def tokenizer(name: str) -> tiktoken.Encoding:
    return tiktoken.get_encoding(name)


def split_chunks(text: str, budget: int, encoding_name: str) -> list[str]:
    """Split at paragraphs, then sentences, then Unicode character boundaries."""
    encoding = tokenizer(encoding_name)

    def size(value: str) -> int:
        return len(encoding.encode_ordinary(value))

    def bounded(unit: str) -> list[str]:
        pieces: list[str] = []
        while size(unit) > budget:
            lower, upper = 1, len(unit)
            while lower < upper:
                mid = (lower + upper + 1) // 2
                if size(unit[:mid]) <= budget:
                    lower = mid
                else:
                    upper = mid - 1
            if size(unit[:lower]) > budget:
                raise ValueError("chunk_budget_too_small")
            pieces.append(unit[:lower])
            unit = unit[lower:]
        if unit:
            pieces.append(unit)
        return pieces

    units: list[str] = []
    for paragraph in re.split(r"(\n\s*\n)", normalize(text).strip()):
        if size(paragraph) <= budget:
            units.append(paragraph)
        else:
            for sentence in re.split(r"(?<=[。！？.!?；;])", paragraph):
                units.extend(bounded(sentence))
    batches, current = [], ""
    for unit in units:
        if current and size(current + unit) > budget:
            if current.strip():
                batches.append(current)
            current = ""
        current += unit
    if current.strip():
        batches.append(current)
    return batches


async def extract_chunk(client: httpx.AsyncClient, settings: Settings, chunk: str, usage: Usage) -> Extraction:
    # Bind actual slide numbers at read/write time so identical text can be
    # reused when a slide moves. The model sees a stable chunk-local slide number.
    prompt = (ROOT / "prompts/extract_prompt.md").read_text(encoding="utf-8")
    repair = ""
    usage.first_attempts += 1
    for attempt in range(settings.extract_retries + 1):
        usage.requests += 1
        try:
            async with asyncio.timeout(settings.model_timeout_seconds):
                response = await client.post(settings.extract_api_url, headers={
                    "Authorization": "Bearer " + settings.extract_api_key.get_secret_value()
                }, json={
                    "model": settings.extract_model, "temperature": 0,
                    "max_tokens": settings.model_max_output_tokens,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": prompt + repair},
                                 {"role": "user", "content": json.dumps({"slide": 1, "source": chunk}, ensure_ascii=False)}],
                })
            response.raise_for_status()
            data = response.json()
            tokens = data.get("usage") or {}
            if isinstance(tokens, dict):
                for token_key, attr in (("prompt_tokens", "input_tokens"), ("completion_tokens", "output_tokens")):
                    count = tokens.get(token_key)
                    if type(count) is int and count >= 0:
                        setattr(usage, attr, getattr(usage, attr) + count)
            content = data["choices"][0]["message"]["content"]
            result = Extraction.model_validate_json(content)
            if result.slide != 1:
                raise ValueError("wrong_slide")
            if attempt == 0:
                usage.first_passed += 1
            return result
        except (ValidationError, ValueError, KeyError, IndexError, TypeError, AttributeError):
            repair = ("\n上一次输出未通过校验。返回一个完整 JSON 对象，slide 必须为 1，"
                      "topic 和 text 不能为空；type 必须来自枚举，importance 必须为 1 到 3 的整数，"
                      "删除重复知识点，只保留有课件依据的信息。")
        except httpx.HTTPStatusError as error:
            if error.response.status_code in {400, 401, 403, 404, 422}:
                raise ExtractError("model_configuration") from None
            repair = ""
        except (httpx.RequestError, TimeoutError):
            repair = ""
    raise ExtractError("extract_retries_exhausted")
