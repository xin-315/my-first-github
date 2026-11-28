"""Select fixed teaching cards using retrieved support, never synthesize answers."""

import re
from pathlib import Path

from backend.app.models.learning import LearnRequest, LessonBank, PracticeRequest
from backend.app.models.retrieval import RetrievalRequest
from backend.app.services.retrieval_service import _normalise, retrieval_service


LESSONS_PATH = Path(__file__).resolve().parents[1] / "data" / "retrieval_lessons.json"


def localise(value, language):
    if isinstance(value, dict):
        if set(value) == {"zh", "en"}:
            return value[language]
        return {key: localise(item, language) for key, item in value.items()}
    if isinstance(value, list):
        return [localise(item, language) for item in value]
    return value


class LearningService:
    def __init__(self, retrieval=None, bank=None):
        self.retrieval = retrieval if retrieval is not None else retrieval_service
        self.bank = bank if bank is not None else LessonBank.model_validate_json(
            LESSONS_PATH.read_text(encoding="utf-8")
        )
        self.lessons = {lesson.id: lesson for lesson in self.bank.lessons}
        for lesson in self.bank.lessons:
            citations = self.citations(lesson)
            if not citations or not citations.issubset(self.retrieval.nodes):
                raise ValueError("A teaching citation does not resolve to the graph")
            if any(self.retrieval.nodes[key].topic != lesson.id for key in citations):
                raise ValueError("A teaching citation belongs to another topic")

    @staticmethod
    def citations(lesson):
        blocks = [lesson.takeaway, *lesson.vocabulary, *lesson.steps,
                  lesson.example, lesson.misconception, *lesson.questions]
        return {key for block in blocks for key in block.citations}

    def catalogue(self, language):
        return {
            "version": self.bank.version,
            "lessons": [localise({
                "id": lesson.id, "title": lesson.title.model_dump(),
                "query": lesson.query.model_dump(), "goal": lesson.goal.model_dump(),
            }, language) for lesson in self.bank.lessons],
        }

    @staticmethod
    def outside_learning_scope(query, topic):
        # Explicit context guards are intentionally narrow, not a semantic classifier.
        text = _normalise(query)
        contexts = {
            "pipeline": r"\b(sales|leads|plumbing|oil|gas|ci/cd|devops)\b|销售|水管|输油|天然气|部署流水线",
            "cache": r"\b(redis|browser|http|cdn)\b|浏览器|网页缓存|清理缓存",
        }
        return bool(re.search(contexts.get(topic, r"(?!)"), text))

    def open(self, request: LearnRequest):
        retrieval_request = RetrievalRequest.model_validate(
            request.model_dump(exclude={"language"})
        )
        evidence = self.retrieval.retrieve(retrieval_request)
        response = {
            "status": evidence.status, "query": request.query,
            "lesson": None, "retrieval": evidence.model_dump(),
            "used_fact_ids": [], "unused_fact_ids": [],
            "content_mode": "authored_learning_card", "language": request.language,
        }
        if evidence.status != "matched":
            return response
        topic = evidence.evidence[0].node.topic
        if self.outside_learning_scope(request.query, topic):
            response["status"] = "out_of_scope"
            return response
        lesson = self.lessons.get(topic)
        if lesson is None:
            response["status"] = "unavailable"
            return response
        required = self.citations(lesson)
        available = {fact.node.id for fact in evidence.evidence}
        if not required.issubset(available):
            response["status"] = "insufficient_evidence"
            return response
        content = localise(lesson.model_dump(), request.language)
        for question in content["questions"]:
            question.pop("correct_id")
            for option in question["options"]:
                option.pop("feedback")
        response.update(
            status="ready", lesson=content, used_fact_ids=sorted(required),
            unused_fact_ids=sorted(available - required),
        )
        return response

    def check(self, request: PracticeRequest):
        lesson = self.lessons.get(request.lesson_id)
        if lesson is None:
            raise ValueError("Unknown lesson")
        question = next((item for item in lesson.questions if item.id == request.question_id), None)
        if question is None:
            raise ValueError("Unknown practice question")
        option = next((item for item in question.options if item.id == request.option_id), None)
        if option is None:
            raise ValueError("Unknown practice option")
        return {
            "lesson_id": lesson.id, "question_id": question.id,
            "is_correct": option.id == question.correct_id,
            "feedback": getattr(option.feedback, request.language),
            "review_step": question.review_step,
            "citations": question.citations,
        }


learning_service = LearningService()
