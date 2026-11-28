"""Authored bilingual teaching cards and stateless practice contracts."""

from typing import List, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.models.retrieval import RetrievalRequest


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Text(StrictModel):
    zh: str = Field(min_length=1)
    en: str = Field(min_length=1)


class TeachingBlock(StrictModel):
    title: Text
    body: Text
    citations: List[str] = Field(min_length=1)


class PracticeOption(StrictModel):
    id: str
    text: Text
    feedback: Text


class PracticeQuestion(StrictModel):
    id: str
    prompt: Text
    options: List[PracticeOption] = Field(min_length=2)
    correct_id: str
    review_step: int = Field(ge=0)
    citations: List[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_options(self) -> "PracticeQuestion":
        ids = [option.id for option in self.options]
        if len(ids) != len(set(ids)) or self.correct_id not in ids:
            raise ValueError("Practice options must be unique and contain the correct ID")
        return self


class Lesson(StrictModel):
    id: str
    title: Text
    query: Text
    goal: Text
    scope: Text
    takeaway: TeachingBlock
    vocabulary: List[TeachingBlock] = Field(min_length=1)
    steps: List[TeachingBlock] = Field(min_length=1)
    example: TeachingBlock
    misconception: TeachingBlock
    questions: List[PracticeQuestion] = Field(min_length=2, max_length=2)
    references: List[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_practice(self) -> "Lesson":
        ids = [question.id for question in self.questions]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate practice question ID")
        if any(question.review_step >= len(self.steps) for question in self.questions):
            raise ValueError("Practice review step must exist")
        return self


class LessonBank(StrictModel):
    version: str
    lessons: List[Lesson]

    @model_validator(mode="after")
    def validate_ids(self) -> "LessonBank":
        ids = [lesson.id for lesson in self.lessons]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate lesson ID")
        return self


class LearnRequest(RetrievalRequest):
    language: Literal["zh", "en"] = "zh"
    generation_mode: Literal["template"] = "template"


class PracticeRequest(StrictModel):
    lesson_id: str = Field(min_length=1, max_length=40)
    question_id: str = Field(min_length=1, max_length=60)
    option_id: str = Field(min_length=1, max_length=10)
    language: Literal["zh", "en"] = "zh"
