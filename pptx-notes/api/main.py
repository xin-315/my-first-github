import asyncio
import hashlib
import json
import os
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from time import monotonic
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse, StreamingResponse
from redis.exceptions import RedisError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from api.db import connect, migrate
from pipeline.config import ROOT, Settings, log_event
from pipeline.fingerprint import pipeline_version
from worker.tasks import enqueue, set_failed

settings = Settings()
TERMINAL = {"ready", "partial", "failed", "deduplicated"}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    await run_in_threadpool(migrate, settings)
    yield


app = FastAPI(title="PPTX Notes", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]", "testserver"])


def require_local_write(request: Request) -> None:
    origin = request.headers.get("origin")
    if request.headers.get("sec-fetch-site") == "cross-site" or (
        origin and origin != f"{request.url.scheme}://{request.headers.get('host')}"
    ):
        raise HTTPException(403, "请从本地课件页面发起操作。")


def get_job(job_id: UUID) -> dict[str, Any]:
    with connect(settings) as db:
        job = db.execute("""SELECT id, doc_id AS document_id, stage, status, completed_pages, total_pages,
                                   failed_pages, error_code, metrics FROM jobs WHERE id = %s""", (job_id,)).fetchone()
        if job is None:
            raise HTTPException(404, "找不到任务。")
        if job["status"] == "deduplicated":
            counts = db.execute("""SELECT count(*) AS total_pages,
                                   count(*) FILTER (WHERE status <> 'pending') AS completed_pages,
                                   count(*) FILTER (WHERE status = 'failed') AS failed_pages
                                   FROM slides WHERE doc_id = %s""", (job["document_id"],)).fetchone()
            if counts:
                job.update(counts)
        return job


def send_job(job_id: UUID, delivery: UUID) -> None:
    try:
        enqueue(settings, job_id, delivery)
    except RedisError:
        set_failed(settings, job_id, delivery, "queue_unavailable", "queued")
        raise HTTPException(503, detail={"code": "queue_unavailable", "job_id": str(job_id)}) from None


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(ROOT / "static/index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/documents", status_code=202)
async def upload(request: Request, file: Annotated[UploadFile, File()],
                 course: Annotated[str, Form(max_length=120)] = "") -> dict[str, Any]:
    require_local_write(request)
    name = Path((file.filename or "").replace("\\", "/")).name
    if Path(name).suffix.lower() != ".pptx":
        raise HTTPException(415, "仅支持 .pptx 文件。")
    start = monotonic()
    hasher = hashlib.sha256()
    limit = settings.max_upload_mb * 1024**2
    size = 0
    with tempfile.NamedTemporaryFile(dir=settings.storage_dir, delete=False) as temp:
        path = Path(temp.name)
        try:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > limit:
                    raise HTTPException(413, "PPTX 超过上传大小限制。")
                hasher.update(chunk)
                temp.write(chunk)
            if not size:
                raise HTTPException(422, "文件为空。")
            temp.close()
            return await run_in_threadpool(register_upload, path, hasher.hexdigest(), Path(name).stem[:200], course, start)
        finally:
            path.unlink(missing_ok=True)


def register_upload(path: Path, file_hash: str, title: str, course: str, start: float) -> dict[str, Any]:
    version = pipeline_version(settings)
    job_id, delivery = uuid4(), uuid4()
    with connect(settings) as db:
        inserted = db.execute("""INSERT INTO jobs (id, file_hash, pipeline_ver, delivery_id, title, course, stage, status)
                                 VALUES (%s, %s, %s, %s, %s, %s, 'parse', 'queued')
                                 ON CONFLICT (file_hash, pipeline_ver) DO NOTHING RETURNING id""",
                              (job_id, file_hash, version, delivery, title, course)).fetchone()
        if inserted:
            source = settings.storage_dir / file_hash / "source.pptx"
            source.parent.mkdir(parents=True, exist_ok=True)
            if not source.exists():
                os.replace(path, source)
        else:
            original = db.execute("""SELECT id, doc_id FROM jobs WHERE file_hash = %s AND pipeline_ver = %s""",
                                  (file_hash, version)).fetchone()
            assert original is not None
            log_event("upload", str(original["id"]), file_hash=file_hash, outcome="cache_hit",
                      duration_ms=round((monotonic() - start) * 1000, 2), requests=0)
            return {"job_id": original["id"], "document_id": original["doc_id"], "duplicate": True}
    send_job(job_id, delivery)
    log_event("upload", str(job_id), file_hash=file_hash, outcome="queued",
              duration_ms=round((monotonic() - start) * 1000, 2), requests=0)
    return {"job_id": job_id, "document_id": None, "duplicate": False}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: UUID) -> dict[str, Any]:
    job = get_job(job_id)
    job.pop("metrics")
    return job


@app.get("/api/jobs/{job_id}/metrics")
def job_metrics(job_id: UUID) -> dict[str, Any]:
    return {"job_id": job_id, "stages": get_job(job_id)["metrics"]}


@app.get("/api/jobs/{job_id}/events")
async def events(job_id: UUID, request: Request) -> StreamingResponse:
    initial = await run_in_threadpool(job_status, job_id)

    async def updates() -> AsyncIterator[str]:
        current = initial
        previous = None
        while not await request.is_disconnected():
            message = json.dumps(jsonable_encoder(current), ensure_ascii=False)
            if previous != message:
                yield f"data: {message}\n\n"
                previous = message
            else:
                yield ": heartbeat\n\n"
            if current["status"] in TERMINAL:
                break
            await asyncio.sleep(0.5)
            current = await run_in_threadpool(job_status, job_id)

    return StreamingResponse(updates(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.post("/api/jobs/{job_id}/retry", status_code=202)
def retry_job(request: Request, job_id: UUID, stage: Literal["parse", "dedup", "extract"]) -> dict[str, UUID]:
    require_local_write(request)
    delivery = uuid4()
    with connect(settings) as db:
        row = db.execute("SELECT * FROM jobs WHERE id = %s FOR UPDATE", (job_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "找不到任务。")
        if row["status"] not in {"partial", "failed"} or row["stage"] != stage:
            raise HTTPException(409, "只能重跑当前失败的阶段。")
        if row["pipeline_ver"] != pipeline_version(settings):
            raise HTTPException(409, "模型或流程版本已变更。请重新上传以使用新版本。")
        if stage == "extract" and not row["doc_id"]:
            raise HTTPException(409, "请先完成解析。")
        db.execute("""UPDATE jobs SET status = 'queued', delivery_id = %s, error_code = NULL WHERE id = %s""",
                   (delivery, job_id))
    send_job(job_id, delivery)
    return {"job_id": job_id}


@app.get("/api/documents/{doc_id}/points")
def points(doc_id: UUID) -> dict[str, Any]:
    with connect(settings) as db:
        document = db.execute("SELECT id, title, status FROM documents WHERE id = %s", (doc_id,)).fetchone()
        if document is None:
            raise HTTPException(404, "找不到课件。")
        slides = db.execute("""SELECT idx, title, topic, status, error_code FROM slides
                               WHERE doc_id = %s ORDER BY idx""", (doc_id,)).fetchall()
        rows = db.execute("""SELECT slide_idx, type, text, terms, importance FROM points
                             WHERE doc_id = %s ORDER BY slide_idx, importance DESC, text""", (doc_id,)).fetchall()
    return {"document": document, "slides": slides, "points": rows}
