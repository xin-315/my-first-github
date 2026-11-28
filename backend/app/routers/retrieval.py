"""Separate experimental endpoints; existing diagnosis contracts are unchanged."""

from typing import Literal

from fastapi import APIRouter, HTTPException

from backend.app.models.learning import LearnRequest, PracticeRequest
from backend.app.models.retrieval import RetrievalComparison, RetrievalRequest
from backend.app.services.learning_service import learning_service
from backend.app.services.retrieval_service import retrieval_service

router = APIRouter(prefix="/retrieval", tags=["Cycle 4 Graph Retrieval"])


@router.get("/corpus")
def describe_retrieval_corpus() -> dict:
    return retrieval_service.describe()


@router.post("/compare", response_model=RetrievalComparison)
async def compare_retrieval(req: RetrievalRequest) -> RetrievalComparison:
    return await retrieval_service.compare(req)


@router.get("/lessons")
def list_lessons(language: Literal["zh", "en"] = "zh") -> dict:
    return learning_service.catalogue(language)


@router.post("/learn")
def open_learning_card(req: LearnRequest) -> dict:
    return learning_service.open(req)


@router.post("/practice")
def check_practice(req: PracticeRequest) -> dict:
    try:
        return learning_service.check(req)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
