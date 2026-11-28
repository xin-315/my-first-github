"""Learning-card support, scope boundaries and actionable practice feedback."""

import copy

import httpx
import pytest
from pydantic import ValidationError

from backend.app.models.learning import LearnRequest, LessonBank, PracticeRequest
from backend.app.services.learning_service import LearningService
from backend.app.services.retrieval_service import RetrievalService


@pytest.fixture
def learning():
    return LearningService()


@pytest.mark.parametrize("topic,query,required,unused", [
    ("tlb", "快表未命中一定会引起缺页吗？", {"tlb.core", "tlb.walk", "tlb.trap"}, {"tlb.restart"}),
    ("cache", "四路组相联 cache 怎么计算？", {"cache.core", "cache.offset", "cache.sets", "cache.trap"}, set()),
    ("pipeline", "流水线前递为什么有用？", {"pipeline.core", "pipeline.forwarding", "pipeline.trap"}, {"pipeline.order"}),
])
@pytest.mark.parametrize("language", ["zh", "en"])
def test_card_uses_only_available_graph_support_and_withholds_answer_keys(learning, topic, query, required, unused, language):
    result = learning.open(LearnRequest(query=query, language=language))
    assert result["status"] == "ready"
    assert result["content_mode"] == "authored_learning_card"
    lesson = result["lesson"]
    assert lesson["id"] == topic
    assert set(result["used_fact_ids"]) == required
    assert set(result["unused_fact_ids"]) == unused
    assert required.issubset({fact["node"]["id"] for fact in result["retrieval"]["evidence"]})
    assert len(lesson["questions"]) == 2
    assert all("correct_id" not in item for item in lesson["questions"])
    assert all("feedback" not in choice for item in lesson["questions"] for choice in item["options"])
    assert all(isinstance(block["body"], str) for block in lesson["steps"])
    if topic == "tlb":
        assert "TLB" in result["lesson"]["title"]


@pytest.mark.parametrize("max_hops,top_k", [(0, 4), (1, 1), (1, 2)])
def test_card_is_withheld_if_retrieval_did_not_supply_required_facts(learning, max_hops, top_k):
    result = learning.open(LearnRequest(query="TLB", max_hops=max_hops, top_k=top_k))
    assert result["status"] == "insufficient_evidence"
    assert result["lesson"] is None
    assert result["used_fact_ids"] == []


@pytest.mark.parametrize("query,status", [
    ("How does stellar nucleosynthesis work?", "no_match"),
    ("cache and TLB", "ambiguous_query"),
    ("Our sales pipeline needs more leads.", "out_of_scope"),
    ("销售 pipeline", "out_of_scope"),
    ("Redis cache invalidation", "out_of_scope"),
    ("浏览器 cache 清理", "out_of_scope"),
    ("DevOps pipeline deployment", "out_of_scope"),
])
def test_unsupported_questions_do_not_receive_a_misleading_learning_card(learning, query, status):
    result = learning.open(LearnRequest(query=query))
    assert result["status"] == status
    assert result["lesson"] is None
    assert result["used_fact_ids"] == []


def test_scope_guard_does_not_rewrite_raw_research_retrieval(learning):
    query = "Our sales pipeline needs more leads."
    result = learning.open(LearnRequest(query=query))
    assert result["status"] == "out_of_scope"
    assert result["retrieval"]["status"] == "matched"
    assert learning.retrieval.retrieve(LearnRequest(query=query)).status == "matched"


def test_complete_learning_and_practice_make_no_model_requests(learning, monkeypatch):
    def reject_network(*args, **kwargs):
        pytest.fail("Learning and practice must remain local")
    monkeypatch.setattr(httpx, "AsyncClient", reject_network)
    for lesson in learning.bank.lessons:
        result = learning.open(LearnRequest(query=lesson.query.zh))
        assert result["status"] == "ready"
        for question in lesson.questions:
            feedback = learning.check(PracticeRequest(lesson_id=lesson.id, question_id=question.id, option_id=question.correct_id))
            assert feedback["is_correct"]
        assert result == learning.open(LearnRequest(query=lesson.query.zh))


@pytest.mark.parametrize("lesson_id,question_id,correct_id,wrong_id,feedback_fragment", [
    ("tlb", "tlb-resident", "B", "A", "快捷记录"),
    ("tlb", "tlb-inference", "A", "B", "转换"),
    ("cache", "cache-sets", "B", "A", "块数"),
    ("cache", "cache-transfer", "C", "A", "组数"),
    ("pipeline", "pipeline-raw", "A", "B", "资源"),
    ("pipeline", "pipeline-limit", "B", "C", "原因不对"),
])
def test_feedback_explains_the_selected_misconception_and_links_a_real_review_step(learning, lesson_id, question_id, correct_id, wrong_id, feedback_fragment):
    request = dict(lesson_id=lesson_id, question_id=question_id)
    correct = learning.check(PracticeRequest(**request, option_id=correct_id))
    wrong = learning.check(PracticeRequest(**request, option_id=wrong_id))
    assert correct["is_correct"] is True
    assert wrong["is_correct"] is False
    assert feedback_fragment in wrong["feedback"]
    assert wrong["feedback"] != correct["feedback"]
    lesson = learning.lessons[lesson_id]
    assert 0 <= wrong["review_step"] < len(lesson.steps)
    assert set(wrong["citations"]).issubset(learning.citations(lesson))
    english = learning.check(PracticeRequest(**request, option_id=wrong_id, language="en"))
    assert english["feedback"] != wrong["feedback"]
    assert english["is_correct"] is False


@pytest.mark.parametrize("mutation", ["dangling_citation", "cross_topic", "bad_option", "duplicate_option", "duplicate_question", "bad_review", "duplicate_lesson"])
def test_invalid_authored_learning_data_is_rejected(learning, mutation):
    raw = copy.deepcopy(learning.bank.model_dump())
    lesson = raw["lessons"][0]
    if mutation == "dangling_citation":
        lesson["takeaway"]["citations"] = ["missing.fact"]
    elif mutation == "cross_topic":
        lesson["takeaway"]["citations"] = ["cache.core"]
    elif mutation == "bad_option":
        lesson["questions"][0]["correct_id"] = "Z"
    elif mutation == "duplicate_option":
        lesson["questions"][0]["options"].append(lesson["questions"][0]["options"][0])
    elif mutation == "duplicate_question":
        lesson["questions"][1]["id"] = lesson["questions"][0]["id"]
    elif mutation == "bad_review":
        lesson["questions"][0]["review_step"] = 20
    elif mutation == "duplicate_lesson":
        raw["lessons"].append(lesson)
    with pytest.raises((ValidationError, ValueError)):
        LearningService(bank=LessonBank.model_validate(raw), retrieval=RetrievalService())


def test_catalogue_exposes_learning_goals_without_practice_answer_data(client):
    zh = client.get("/api/retrieval/lessons").json()
    en = client.get("/api/retrieval/lessons?language=en").json()
    assert {lesson["id"] for lesson in zh["lessons"]} == {"tlb", "cache", "pipeline"}
    assert zh["lessons"][0]["title"] != en["lessons"][0]["title"]
    assert all(set(lesson) == {"id", "title", "query", "goal"} for lesson in zh["lessons"])
    assert client.get("/api/retrieval/lessons?language=unknown").status_code == 422


def test_learning_and_practice_endpoints_support_the_complete_local_flow(client):
    learned = client.post("/api/retrieval/learn", json={"query": "TLB"})
    assert learned.status_code == 200
    assert learned.json()["status"] == "ready"
    correct = client.post("/api/retrieval/practice", json={"lesson_id": "tlb", "question_id": "tlb-resident", "option_id": "B"})
    assert correct.status_code == 200
    assert correct.json()["is_correct"] is True
    wrong = client.post("/api/retrieval/practice", json={"lesson_id": "tlb", "question_id": "tlb-resident", "option_id": "A"})
    assert wrong.status_code == 200
    assert wrong.json()["is_correct"] is False


@pytest.mark.parametrize("path,payload", [
    ("learn", {"query": " "}),
    ("learn", {"query": "TLB", "language": "fr"}),
    ("learn", {"query": "TLB", "generation_mode": "live"}),
    ("learn", {"query": "TLB", "unexpected": True}),
    ("practice", {"lesson_id": "missing", "question_id": "tlb-resident", "option_id": "A"}),
    ("practice", {"lesson_id": "tlb", "question_id": "cache-sets", "option_id": "A"}),
    ("practice", {"lesson_id": "tlb", "question_id": "tlb-resident", "option_id": "Z"}),
    ("practice", {"lesson_id": "tlb", "question_id": "tlb-resident", "option_id": "B", "language": "fr"}),
    ("practice", {"lesson_id": "tlb", "question_id": "tlb-resident", "option_id": "B", "is_correct": True}),
])
def test_invalid_learning_requests_return_422(client, path, payload):
    assert client.post(f"/api/retrieval/{path}", json=payload).status_code == 422
