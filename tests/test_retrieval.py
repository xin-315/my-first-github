"""Cycle 4 retrieval, provenance, paired-generation and failure checks."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from backend.app.config import settings
from backend.app.data.seed_questions import SEED_QUESTIONS
from backend.app.models.retrieval import RetrievalCorpus, RetrievalRequest
from backend.app.services.retrieval_service import RetrievalService, SYSTEM_PROMPT
from scripts.evaluate_retrieval import evaluate


@pytest.fixture
def service():
    return RetrievalService()


@pytest.mark.parametrize("query,seed", [
    ("PIPELINE forwarding", "pipeline.core"),
    ("流水线旁路", "pipeline.core"),
    ("Set-associative cache", "cache.core"),
    ("组相联", "cache.core"),
    ("TLB miss", "tlb.core"),
    ("快表与缺页", "tlb.core"),
])
def test_topics_retrieve_connected_facts_with_sources(service, query, seed):
    result = service.retrieve(RetrievalRequest(query=query))
    assert result.status == "matched"
    assert result.seed_ids == [seed]
    assert len(result.evidence) == 4
    assert len(result.relations) == 3
    for fact in result.evidence:
        assert fact.node.source.startswith("backend/app/data/seed_questions.py#cs_")
        assert fact.node.source_note
        assert fact.path_nodes[0] == seed
        assert fact.path_nodes[-1] == fact.node.id
        assert len(fact.path_edges) == fact.distance


def test_nonlexical_neighbours_are_retrieved_through_real_edges(service):
    result = service.retrieve(RetrievalRequest(query="TLB"))
    fact = next(item for item in result.evidence if item.node.id == "tlb.restart")
    assert "tlb" not in fact.node.text.lower()
    assert fact.node.aliases == []
    assert fact.path_nodes == ["tlb.core", "tlb.restart"]
    assert fact.path_edges == ["tlb.e2"]
    edge = next(item for item in result.relations if item.id == "tlb.e2")
    assert (edge.source, edge.target) == ("tlb.restart", "tlb.core")


def test_hop_and_result_limits_change_the_retrieved_evidence(service):
    assert len(service.retrieve(RetrievalRequest(query="cache", max_hops=0)).evidence) == 1
    assert len(service.retrieve(RetrievalRequest(query="cache", top_k=2)).evidence) == 2


def test_two_hop_traversal_stops_at_the_requested_depth(service):
    raw = service.corpus.model_dump()
    raw["nodes"] = raw["nodes"][:4]
    raw["edges"] = [
        {"id": "e1", "source": "pipeline.core", "target": "pipeline.order", "relation": "R1"},
        {"id": "e2", "source": "pipeline.order", "target": "pipeline.forwarding", "relation": "R2"},
        {"id": "e3", "source": "pipeline.forwarding", "target": "pipeline.trap", "relation": "R3"},
    ]
    chain = RetrievalService(RetrievalCorpus.model_validate(raw))
    result = chain.retrieve(RetrievalRequest(query="pipeline", max_hops=2, top_k=8))
    assert [fact.distance for fact in result.evidence] == [0, 1, 2]
    assert result.evidence[-1].path_edges == ["e1", "e2"]
    assert "pipeline.trap" not in [fact.node.id for fact in result.evidence]


@pytest.mark.parametrize("query,subject,status", [
    ("stellar nucleosynthesis", None, "no_match"),
    ("draw on wallpaper", None, "no_match"),
    ("cache", "law", "unsupported_subject"),
    ("cache and TLB", None, "ambiguous_query"),
])
def test_no_evidence_is_substituted_outside_scope(service, query, subject, status):
    result = asyncio.run(service.compare(RetrievalRequest(query=query, subject=subject)))
    assert result.retrieval.status == status
    assert result.retrieval.evidence == []
    assert result.retrieval.relations == []
    assert result.baseline.text == result.graph_rag.text
    assert result.graph_rag.citations == []


def test_empty_corpus_is_an_explicit_empty_state(service):
    raw = service.corpus.model_dump()
    raw.update(nodes=[], edges=[])
    empty = RetrievalService(RetrievalCorpus.model_validate(raw))
    assert empty.retrieve(RetrievalRequest(query="TLB")).status == "empty_corpus"


@pytest.mark.parametrize("mutation", ["duplicate_node", "duplicate_edge", "dangling_edge"])
def test_invalid_graphs_are_rejected_before_retrieval(service, mutation):
    raw = service.corpus.model_dump()
    if mutation == "duplicate_node":
        raw["nodes"].append(raw["nodes"][0])
    elif mutation == "duplicate_edge":
        raw["edges"].append(raw["edges"][0])
    else:
        raw["edges"][0]["target"] = "missing"
    with pytest.raises(ValidationError):
        RetrievalCorpus.model_validate(raw)


def test_default_comparison_is_repeatable_and_offline(service, monkeypatch):
    def reject_network(*args, **kwargs):
        pytest.fail("Template comparison must not open a network client")
    monkeypatch.setattr(httpx, "AsyncClient", reject_network)
    req = RetrievalRequest(query="TLB")
    first = asyncio.run(service.compare(req))
    second = asyncio.run(service.compare(req))
    assert first.model_dump_json() == second.model_dump_json()
    assert first.baseline.text != first.graph_rag.text
    assert first.generation_mode_used == "template"
    base_prompt = json.loads(first.baseline.prompt)
    graph_prompt = json.loads(first.graph_rag.prompt)
    assert base_prompt.pop("graph_evidence") == []
    assert len(graph_prompt.pop("graph_evidence")) == 4
    assert base_prompt == graph_prompt
    for citation in first.graph_rag.citations:
        assert "[" + citation + "]" in first.graph_rag.text


def test_corpus_does_not_ingest_quiz_answers_or_options(service):
    questions = {question.id: question for question in SEED_QUESTIONS}
    for node in service.corpus.model_dump()["nodes"]:
        assert not {"answer", "correct_key", "options", "is_correct"}.intersection(node)
        question_id, section, item = node["source"].split("#")[1].split(".")
        question = questions[question_id]
        if section == "graph":
            assert item in {graph_node.id for graph_node in question.graph.nodes}
        else:
            assert section == "traps" and item in question.traps
    assert service.describe()["node_count"] == 12
    assert service.describe()["edge_count"] == 9


def test_known_lexical_failures_are_retained_in_the_evaluation(service):
    result = asyncio.run(evaluate(service))
    assert result["all_contract_checks_passed"] is True
    assert result["classification_counts"] == {
        "true_positive": 6, "false_negative": 1, "false_positive": 1, "true_negative": 4,
    }
    rows = {row["case"]["id"]: row for row in result["results"]}
    assert rows["alias-collision"]["classification"] == "false_positive"
    assert rows["unseen-paraphrase"]["classification"] == "false_negative"
    assert result == asyncio.run(evaluate(service))


def install_fake_llm(monkeypatch, behaviour="ok"):
    calls = []

    class FakeClient:
        def __init__(self, **kwargs):
            assert kwargs["timeout"] == settings.LLM_TIMEOUT

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, json, headers):
            calls.append(json)
            if behaviour == "timeout":
                raise httpx.ReadTimeout("sensitive-provider-detail")
            if behaviour == "network":
                raise httpx.ConnectError("sensitive-provider-detail")
            if behaviour == "rate_limit":
                return httpx.Response(429, json={"message": "sensitive-provider-detail"})
            supplied = __import__("json").loads(json["input"]["messages"][1]["content"])["graph_evidence"]
            if behaviour == "malformed":
                return httpx.Response(200, json={"output": {"choices": "invalid"}})
            if behaviour == "business_error":
                return httpx.Response(200, json={"code": "InvalidApiKey"})
            if supplied:
                text = "Check the translation conditions [tlb.core]. Which assumption applies?"
                if behaviour == "invented_citation":
                    text = "A claim [invented.node]."
                if behaviour == "no_citation":
                    text = "A claim without evidence."
            else:
                text = "Which assumptions have you checked?"
            return httpx.Response(200, json={"output": {"choices": [{"message": {"content": text}}]}})

    monkeypatch.setattr(settings, "QWEN_API_KEY", "fake-test-key")
    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    return calls


def test_live_arms_use_same_policy_model_and_query(service, monkeypatch):
    calls = install_fake_llm(monkeypatch)
    result = asyncio.run(service.compare(RetrievalRequest(query="TLB", generation_mode="live")))
    assert result.generation_mode_used == "live"
    assert len(calls) == 2
    assert calls[0]["model"] == calls[1]["model"]
    assert calls[0]["parameters"] == calls[1]["parameters"]
    assert calls[0]["input"]["messages"][0] == {"role": "system", "content": SYSTEM_PROMPT}
    assert calls[0]["input"]["messages"][0] == calls[1]["input"]["messages"][0]
    assert json.loads(calls[0]["input"]["messages"][1]["content"])["graph_evidence"] == []
    assert result.graph_rag.citations == ["tlb.core"]


@pytest.mark.parametrize("failure,code", [
    ("timeout", "live_timeout"), ("network", "live_network"),
    ("rate_limit", "live_rate_limit"), ("malformed", "live_payload"),
    ("business_error", "live_auth"),
    ("invented_citation", "live_invalid_citations"), ("no_citation", "live_invalid_citations"),
])
def test_failed_live_pair_falls_back_together_without_leaking_details(service, monkeypatch, failure, code):
    install_fake_llm(monkeypatch, failure)
    result = asyncio.run(service.compare(RetrievalRequest(query="TLB", generation_mode="live")))
    assert result.generation_mode_used == "template"
    assert result.baseline.model_used == result.graph_rag.model_used == "evidence-template-v1"
    assert code in result.generation_note
    assert "sensitive-provider-detail" not in result.model_dump_json()
    assert "fake-test-key" not in result.model_dump_json()


def test_missing_key_and_missing_evidence_do_not_attempt_live_calls(service, monkeypatch):
    calls = install_fake_llm(monkeypatch)
    monkeypatch.setattr(settings, "QWEN_API_KEY", "")
    missing = asyncio.run(service.compare(RetrievalRequest(query="TLB", generation_mode="live")))
    assert "live_no_key" in missing.generation_note
    monkeypatch.setattr(settings, "QWEN_API_KEY", "fake-test-key")
    unmatched = asyncio.run(service.compare(RetrievalRequest(query="astronomy", generation_mode="live")))
    assert "live_no_evidence" in unmatched.generation_note
    assert calls == []


@pytest.mark.parametrize("payload", [
    {}, {"query": " "}, {"query": "x" * 1001}, {"query": 123},
    {"query": "TLB", "max_hops": -1}, {"query": "TLB", "max_hops": 3},
    {"query": "TLB", "top_k": 0}, {"query": "TLB", "top_k": 9},
    {"query": "TLB", "generation_mode": "unknown"}, {"query": "TLB", "answer": "A"},
    {"query": "TLB", "max_hops": True}, {"query": "TLB", "top_k": 1.5},
])
def test_invalid_api_inputs_are_422(client, payload):
    assert client.post("/api/retrieval/compare", json=payload).status_code == 422


def test_api_and_static_lab_are_available(client):
    metadata = client.get("/api/retrieval/corpus")
    assert metadata.status_code == 200
    assert metadata.json()["node_count"] == 12
    result = client.post("/api/retrieval/compare", json={"query": "TLB"})
    assert result.status_code == 200
    assert result.json()["retrieval"]["status"] == "matched"
    for path, marker in [
        ("/retrieval.html", "retrieval-form"),
        ("/retrieval.js", "textContent"),
        ("/retrieval.css", ".comparison-grid"),
    ]:
        response = client.get(path)
        assert response.status_code == 200
        assert marker in response.text


def test_cli_produces_reproducible_json_and_rejects_blank_query(tmp_path):
    root = Path(__file__).resolve().parents[1]
    script = root / "scripts/evaluate_retrieval.py"
    output = tmp_path / "evaluation.json"
    proc = subprocess.run(
        [sys.executable, str(script), "--evaluate", "--output", str(output)],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(output.read_text(encoding="utf-8"))["case_count"] == 12
    invalid = subprocess.run(
        [sys.executable, str(script), "--query", "   "],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert invalid.returncode == 2
