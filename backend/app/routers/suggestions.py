from typing import Annotated

from fastapi import APIRouter, Response
from pydantic import BaseModel, StringConstraints, UUID4

from backend.app.services.workspace_store import workspace_store

router = APIRouter()


class SuggestionSubmission(BaseModel):
    id: UUID4
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


@router.post("/suggestions", status_code=204, tags=["Suggestions"])
def submit_suggestion(submission: SuggestionSubmission) -> Response:
    workspace_store.save_suggestion(str(submission.id), submission.message)
    return Response(status_code=204)
