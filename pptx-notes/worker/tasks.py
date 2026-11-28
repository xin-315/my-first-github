import asyncio
from dataclasses import asdict
from time import monotonic
from typing import Any
from uuid import UUID, uuid4

import httpx
import psycopg
from psycopg.types.json import Jsonb
from redis import Redis
from rq import Callback, Queue
from rq.job import Job

from api.db import connect
from pipeline.config import Settings, log_event
from pipeline.extract import ExtractError, Extraction, Usage, extract_chunk, split_chunks
from pipeline.fingerprint import compact, digest, extract_version, pipeline_version, text_fingerprint
from pipeline.parser import ParseError, SlideData, parse_pptx
from worker.main import QUEUE


def enqueue(settings: Settings, job_id: UUID, delivery_id: UUID) -> None:
    queue = Queue(QUEUE, connection=Redis.from_url(settings.redis_url, socket_timeout=2, socket_connect_timeout=2))
    queue.enqueue(run_document, str(job_id), str(delivery_id), job_id=delivery_id.hex,
                  job_timeout=settings.job_timeout_seconds, on_failure=Callback(mark_worker_failure),
                  failure_ttl=settings.job_timeout_seconds, result_ttl=0, retry=None)


def mark_worker_failure(job: Job, _redis: Any, _type: type[BaseException],
                        _error: BaseException, _traceback: Any) -> None:
    job_id, delivery_id = job.args
    set_failed(Settings(), UUID(job_id), UUID(delivery_id), "worker_interrupted", "running")


def set_failed(settings: Settings, job_id: UUID, delivery_id: UUID, code: str,
               expected_status: str) -> None:
    with connect(settings) as db:
        row = db.execute("""UPDATE jobs SET status = 'failed', error_code = %s
                            WHERE id = %s AND delivery_id = %s AND status = %s
                            RETURNING doc_id""", (code, job_id, delivery_id, expected_status)).fetchone()
        if row and row["doc_id"]:
            db.execute("UPDATE documents SET status = 'partial' WHERE id = %s", (row["doc_id"],))
    log_event("job_failed", str(job_id), error_code=code)


def stage_metric(settings: Settings, job_id: UUID, stage: str, started: float, outcome: str,
                 usage: Usage | None = None, **fields: object) -> None:
    counters = asdict(usage or Usage())
    metric = {"duration_ms": round((monotonic() - started) * 1000, 2), "outcome": outcome, **counters, **fields}
    with connect(settings) as db:
        db.execute("UPDATE jobs SET metrics = jsonb_set(metrics, ARRAY[%s], %s) WHERE id = %s",
                   (stage, Jsonb(metric), job_id))
    log_event("stage", str(job_id), stage=stage, **metric)


def save_document(settings: Settings, job: dict[str, Any], slides: list[SlideData]) -> tuple[UUID, bool]:
    fingerprint = text_fingerprint(slide.fields() for slide in slides)
    with connect(settings) as db:
        row = db.execute("""INSERT INTO documents (id, file_hash, text_fingerprint, title, course, pipeline_ver, status)
                            VALUES (%s, %s, %s, %s, %s, %s, 'parsed')
                            ON CONFLICT DO NOTHING RETURNING id""",
                         (uuid4(), job["file_hash"], fingerprint, job["title"], job["course"], job["pipeline_ver"])).fetchone()
        if row is None:
            original = db.execute("""SELECT id FROM documents WHERE pipeline_ver = %s
                                     AND (file_hash = %s OR text_fingerprint = %s)""",
                                  (job["pipeline_ver"], job["file_hash"], fingerprint)).fetchone()
            assert original is not None
            doc_id = original["id"]
            counts = db.execute("""SELECT count(*) AS total,
                                   count(*) FILTER (WHERE status <> 'pending') AS completed,
                                   count(*) FILTER (WHERE status = 'failed') AS failed
                                   FROM slides WHERE doc_id = %s""", (doc_id,)).fetchone()
            assert counts is not None
            db.execute("""UPDATE jobs SET doc_id = %s, status = 'deduplicated', stage = 'dedup',
                          total_pages = %s, completed_pages = %s, failed_pages = %s WHERE id = %s""",
                       (doc_id, counts["total"], counts["completed"], counts["failed"], job["id"]))
            return doc_id, True
        doc_id = row["id"]
        with db.cursor() as cur:
            cur.executemany("""INSERT INTO slides (doc_id, idx, title, body_text, notes, image_keys)
                               VALUES (%s, %s, %s, %s, %s, %s)""",
                            [(doc_id, slide.idx, slide.title, slide.body_text, slide.notes, Jsonb(slide.image_keys))
                             for slide in slides])
        db.execute("UPDATE jobs SET doc_id = %s, stage = 'extract', total_pages = %s WHERE id = %s",
                   (doc_id, len(slides), job["id"]))
        return doc_id, False


async def cached_extract(settings: Settings, client: httpx.AsyncClient, chunk: str, version: str,
                         usage: Usage, configured: bool) -> tuple[Extraction, bool, str]:
    key = digest([version, chunk])
    lock_id = int.from_bytes(bytes.fromhex(key[:16]), byteorder="big", signed=True)
    async with await psycopg.AsyncConnection.connect(settings.database_url, connect_timeout=5) as db:
        # Same chunk in concurrent jobs: the second one reads the validated result
        # once the first commits. A crash releases the lock with the transaction.
        await db.execute("SELECT pg_advisory_xact_lock(%s)", (lock_id,))
        row = await (await db.execute("SELECT payload FROM extraction_cache WHERE chunk_hash = %s", (key,))).fetchone()
        if row is not None:
            usage.reused_chunks += 1
            return Extraction.model_validate(row[0]), True, key
        if not configured:
            raise ExtractError("model_not_configured")
        parsed = await extract_chunk(client, settings, chunk, usage)
        await db.execute("INSERT INTO extraction_cache (chunk_hash, payload) VALUES (%s, %s)",
                         (key, Jsonb(parsed.model_dump())))
        return parsed, False, key


def save_slide(settings: Settings, job_id: UUID, doc_id: UUID, idx: int, results: list[Extraction],
               status: str, code: str | None) -> None:
    points = {}
    for result in results:
        for point in result.points:
            point_hash = digest(compact(point.text))
            if point_hash not in points or point.importance > points[point_hash].importance:
                points[point_hash] = point
    with connect(settings) as db:
        db.execute("DELETE FROM points WHERE doc_id = %s AND slide_idx = %s", (doc_id, idx))
        if status == "ready":
            with db.cursor() as cur:
                cur.executemany("""INSERT INTO points (id, doc_id, slide_idx, type, text, terms, importance, point_hash)
                                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                                [(uuid4(), doc_id, idx, p.type, p.text, p.terms, p.importance, key)
                                 for key, p in points.items()])
        db.execute("""UPDATE slides SET status = %s, error_code = %s, topic = %s
                      WHERE doc_id = %s AND idx = %s""",
                   (status, code, results[0].topic if results and status == "ready" else None, doc_id, idx))
        db.execute("""UPDATE jobs SET completed_pages = completed_pages + 1,
                      failed_pages = failed_pages + %s WHERE id = %s""", (int(status == "failed"), job_id))


async def run_extraction(settings: Settings, job_id: UUID, doc_id: UUID, usage: Usage) -> str:
    with connect(settings) as db:
        db.execute("UPDATE documents SET status = 'extracting' WHERE id = %s", (doc_id,))
        pages = db.execute("""SELECT idx, title, body_text, notes, image_keys FROM slides
                              WHERE doc_id = %s AND status IN ('pending', 'failed') ORDER BY idx""", (doc_id,)).fetchall()
        db.execute("""UPDATE jobs SET completed_pages = total_pages - %s, failed_pages = 0 WHERE id = %s""",
                   (len(pages), job_id))
        db.execute("UPDATE slides SET status = 'pending', error_code = NULL WHERE doc_id = %s AND status = 'failed'", (doc_id,))
    configured = bool(settings.extract_api_key.get_secret_value() and settings.extract_api_url and settings.extract_model)
    gate = asyncio.Semaphore(settings.extract_concurrency)
    version = extract_version(settings)

    async def page(client: httpx.AsyncClient, row: dict[str, Any]) -> None:
        async with gate:
            slide = SlideData.model_validate(row)
            results = []
            status, code = "skipped", None
            for position, chunk in enumerate(split_chunks(slide.source(), settings.chunk_tokens, settings.token_encoding), 1):
                chunk_usage = Usage()
                started = monotonic()
                chunk_status, key = "failed", None
                try:
                    result, cached, key = await cached_extract(settings, client, chunk, version, chunk_usage, configured)
                    results.append(result)
                    status, chunk_status = "ready", "cache_hit" if cached else "model"
                except ExtractError as error:
                    status, code = "failed", str(error)
                    break
                finally:
                    for attr, amount in asdict(chunk_usage).items():
                        setattr(usage, attr, getattr(usage, attr) + amount)
                    log_event("extract_chunk", str(job_id), slide=slide.idx, chunk=position, chunk_hash=key,
                              outcome=chunk_status, duration_ms=round((monotonic() - started) * 1000, 2),
                              **asdict(chunk_usage))
            await asyncio.to_thread(save_slide, settings, job_id, doc_id, slide.idx, results, status, code)

    async with httpx.AsyncClient(follow_redirects=False, timeout=settings.model_timeout_seconds) as client:
        async with asyncio.TaskGroup() as tasks:
            for row in pages:
                tasks.create_task(page(client, row))

    with connect(settings) as db:
        row = db.execute("SELECT failed_pages FROM jobs WHERE id = %s", (job_id,)).fetchone()
        assert row is not None
        status = "partial" if row["failed_pages"] else "ready"
        return status


def run_document(job_id: str, delivery_id: str) -> None:
    settings = Settings()
    identifier, delivery = UUID(job_id), UUID(delivery_id)
    with connect(settings) as db:
        job = db.execute("""UPDATE jobs SET status = 'running', error_code = NULL
                            WHERE id = %s AND delivery_id = %s AND status = 'queued'
                            RETURNING *""", (identifier, delivery)).fetchone()
    if job is None:
        return
    if job["pipeline_ver"] != pipeline_version(settings):
        set_failed(settings, identifier, delivery, "pipeline_changed", "running")
        return
    doc_id = job["doc_id"]
    if doc_id is None:
        folder = settings.storage_dir / job["file_hash"]
        if job["stage"] == "parse":
            started = monotonic()
            try:
                slides = parse_pptx(folder / "source.pptx", folder, settings)
            except ParseError as error:
                stage_metric(settings, identifier, "parse", started, "failed")
                set_failed(settings, identifier, delivery, str(error), "running")
                return
            stage_metric(settings, identifier, "parse", started, "ready", pages=len(slides))
            with connect(settings) as db:
                db.execute("UPDATE jobs SET stage = 'dedup', total_pages = %s WHERE id = %s", (len(slides), identifier))
        else:
            slides = [SlideData.model_validate_json((folder / "parsed" / f"{idx}.json").read_bytes())
                      for idx in range(1, job["total_pages"] + 1)]
        started = monotonic()
        try:
            doc_id, reused = save_document(settings, job, slides)
        except Exception:
            stage_metric(settings, identifier, "dedup", started, "failed")
            raise
        stage_metric(settings, identifier, "dedup", started, "cache_hit" if reused else "new")
        if reused:
            return
    usage = Usage()
    started = monotonic()
    try:
        status = asyncio.run(run_extraction(settings, identifier, doc_id, usage))
    except Exception:
        stage_metric(settings, identifier, "extract", started, "failed", usage)
        raise
    stage_metric(settings, identifier, "extract", started, status, usage)
    with connect(settings) as db:
        db.execute("UPDATE documents SET status = %s WHERE id = %s", (status, doc_id))
        db.execute("UPDATE jobs SET status = %s, error_code = NULL WHERE id = %s", (status, identifier))
