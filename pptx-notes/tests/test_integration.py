import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import monotonic

import pytest
from fastapi.testclient import TestClient
from redis import Redis
from rq import Queue, SimpleWorker

from api import main
from api.db import connect, migrate
from pipeline.config import Settings
from test_pipeline import make_deck
from worker.main import QUEUE

pytestmark = pytest.mark.skipif(os.getenv("NOTES_INTEGRATION") != "1",
                                reason="Run through make integration with an isolated database and Redis")


def test_upload_dedup_changed_pages_and_failed_page_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    fail = {"source": None}

    class Model(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            source = json.loads(body["messages"][1]["content"])["source"]
            calls.append(source)
            importance = 4 if fail["source"] and fail["source"] in source else 2
            content = {"slide": 1, "topic": "课件", "points": [
                {"type": "定义", "text": source.splitlines()[-1], "terms": [], "importance": importance}]}
            payload = json.dumps({"choices": [{"message": {"content": json.dumps(content)}}],
                                  "usage": {"prompt_tokens": 20, "completion_tokens": 10}}).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    for key, value in {
        "EXTRACT_API_URL": f"http://127.0.0.1:{server.server_port}/v1/chat/completions",
        "EXTRACT_API_KEY": "test-only",
        "EXTRACT_MODEL": "integration-fixture",
        "STORAGE_DIR": str(tmp_path / "storage"),
    }.items():
        monkeypatch.setenv(key, value)
    settings = Settings()
    monkeypatch.setattr(main, "settings", settings)
    conn = Redis.from_url(settings.redis_url)
    queue = Queue(QUEUE, connection=conn)

    def work() -> None:
        SimpleWorker([queue], connection=conn).work(burst=True, logging_level="WARNING")

    try:
        migrate(settings)
        migrate(settings)
        with connect(settings) as db:
            assert db.execute("SELECT extname FROM pg_extension WHERE extname = 'vector'").fetchone()
        lines = [f"第 {i} 个概念的原文" for i in range(30)]
        with TestClient(main.app) as client:
            def upload(name: str, data: bytes) -> dict:
                res = client.post("/api/documents", files={"file": (name, data)})
                assert res.status_code == 202, res.text
                return res.json()

            raw = make_deck(tmp_path / "original.pptx", lines)
            before = monotonic()
            first = upload("original.pptx", raw)
            work()
            print(f"30 slides with local model fixture: {(monotonic() - before):.3f}s")
            jid = first["job_id"]
            status = client.get(f"/api/jobs/{jid}").json()
            assert status["status"] == "ready" and status["completed_pages"] == 30
            assert "data:" in client.get(f"/api/jobs/{jid}/events").text
            assert len(calls) == 30
            metrics = client.get(f"/api/jobs/{jid}/metrics").json()["stages"]
            assert metrics["extract"]["first_passed"] == metrics["extract"]["first_attempts"] == 30
            start = monotonic()
            duplicate = upload("renamed.pptx", raw)
            repeat_ms = (monotonic() - start) * 1000
            print(f"Identical upload: {repeat_ms:.1f}ms")
            assert repeat_ms < 500 and duplicate["document_id"] == status["document_id"]
            assert queue.count == 0 and len(calls) == 30

            spaced = make_deck(tmp_path / "spaced.pptx", ["  " + line for line in lines])
            assert spaced != raw
            same_text = upload("spaced.pptx", spaced)
            work()
            assert client.get(f"/api/jobs/{same_text['job_id']}").json()["document_id"] == status["document_id"]
            assert len(calls) == 30

            lines[7], lines[18] = "第八页改动", "第十九页改动"
            edited = upload("edited.pptx", make_deck(tmp_path / "edited.pptx", lines))
            work()
            assert len(calls) == 32
            ed_id = edited["job_id"]
            ed = client.get(f"/api/jobs/{ed_id}").json()
            assert ed["document_id"] != status["document_id"]
            assert client.get(f"/api/jobs/{ed_id}/metrics").json()["stages"]["extract"]["reused_chunks"] == 28
            assert len(client.get(f"/api/documents/{ed['document_id']}/points").json()["points"]) == 30

            lines[18] = "模拟契约错误"
            fail["source"] = lines[18]
            failed = upload("failed.pptx", make_deck(tmp_path / "retry.pptx", lines))
            work()
            f_id = failed["job_id"]
            assert len(calls) == 35
            state = client.get(f"/api/jobs/{f_id}").json()
            assert state["status"] == "partial" and state["failed_pages"] == 1
            assert state["completed_pages"] == 30
            fail["source"] = None
            assert client.post(f"/api/jobs/{f_id}/retry?stage=extract").status_code == 202
            work()
            assert len(calls) == 36
            state = client.get(f"/api/jobs/{f_id}").json()
            assert state["status"] == "ready" and state["failed_pages"] == 0
            result = client.get(f"/api/documents/{state['document_id']}/points").json()
            assert len(result["points"]) == 30 and len(result["slides"]) == 30
            assert client.post(f"/api/jobs/{f_id}/retry?stage=extract").status_code == 409
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
