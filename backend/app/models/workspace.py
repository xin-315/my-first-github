"""Contracts for personal courses, material analysis and source-grounded practice."""

from typing import Annotated, Literal, Optional
from pydantic import ConfigDict, Field, StrictBool
from backend.app.models.common import CamelModel


class WorkspaceModel(CamelModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore", str_strip_whitespace=True)


class CourseRequest(WorkspaceModel):
    name: str = Field(min_length=1, max_length=100)
    name_en: str = Field(default="", max_length=100)
    name_zh: str = Field(default="", max_length=100)
    goal: str = Field(default="", max_length=500)
    color: str = Field(default="blue", pattern="^(blue|violet|green|amber)$")


class ProfileUpdate(WorkspaceModel):
    major: str = Field(min_length=1, max_length=120)
    major_en: Optional[str] = Field(default=None, max_length=120)
    major_zh: Optional[str] = Field(default=None, max_length=120)


class CourseEnglishNameUpdate(WorkspaceModel):
    name_en: str = Field(max_length=100)


class CourseNameUpdate(WorkspaceModel):
    name_en: str = Field(default="", max_length=100)
    name_zh: str = Field(default="", max_length=100)


class SharingUpdate(WorkspaceModel):
    is_public: StrictBool


class OutlinePointTranslations(WorkspaceModel):
    title_zh: Optional[str] = Field(default=None, max_length=160)
    title_en: Optional[str] = Field(default=None, max_length=160)
    content_zh: Optional[str] = Field(default=None, max_length=1200)
    content_en: Optional[str] = Field(default=None, max_length=1200)


class OutlinePointCreate(OutlinePointTranslations):
    title: str = Field(min_length=1, max_length=160)
    source_id: Optional[str] = Field(default=None, max_length=100)
    parent_id: Optional[str] = Field(default=None, max_length=100)
    content: str = Field(min_length=1, max_length=1200)


class OutlinePointUpdate(OutlinePointTranslations):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    source_id: Optional[str] = Field(default=None, max_length=100)
    parent_id: Optional[str] = Field(default=None, max_length=100)
    content: Optional[str] = Field(default=None, min_length=1, max_length=1200)
    mastered: Optional[StrictBool] = None


class OutlineCandidateText(WorkspaceModel):
    title: str = Field(min_length=1, max_length=160)
    content: str = Field(max_length=1200)


class OutlineCandidateTranslationRequest(WorkspaceModel):
    language: Literal["zh", "en"]
    entries: list[OutlineCandidateText] = Field(min_length=1, max_length=4)


class ModelConfig(WorkspaceModel):
    api_key: str = Field(default="", max_length=512, repr=False)
    api_url: str = Field(default="", max_length=500)
    model: str = Field(default="", max_length=100)
    use_page_images: bool = False


class AnalysisRequest(WorkspaceModel):
    model_config_override: Optional[ModelConfig] = None


class SlideBriefRequest(AnalysisRequest):
    language: Literal["zh", "en"] = "zh"


class SlideBrief(WorkspaceModel):
    summary: str = Field(min_length=1, max_length=650)
    understanding: str = Field(default="", max_length=1100)


class GuideRequest(AnalysisRequest):
    restart: bool = False
    progressive: bool = True
    core_preview: Literal["first", "all"] = "first"
    priority_module_id: str = Field(default="", max_length=100)


class GuidePriority(WorkspaceModel):
    generation_id: str = Field(min_length=1, max_length=100)
    module_id: str = Field(min_length=1, max_length=100)


class ConnectionCheck(WorkspaceModel):
    message: str = Field(min_length=1, max_length=120)


class KnowledgeReadingBlock(WorkspaceModel):
    kind: Literal["definition", "intuition", "application", "conditions", "connection"]
    text_zh: str = Field(min_length=1, max_length=500)
    text_en: str = Field(min_length=1, max_length=700)
    # References into GuideSection.formulas keep the equation next to the
    # paragraph teaching it, while retaining the formula's evidence gate.
    formula_indices: list[Annotated[int, Field(ge=0, le=7, strict=True)]] = Field(default_factory=list, max_length=8)


class DiagramNode(WorkspaceModel):
    id: str = Field(min_length=1, max_length=30, pattern=r"^[A-Za-z0-9_-]+$")
    label_zh: str = Field(min_length=1, max_length=80)
    label_en: str = Field(min_length=1, max_length=120)


class DiagramEdge(WorkspaceModel):
    from_id: str = Field(min_length=1, max_length=30)
    to_id: str = Field(min_length=1, max_length=30)
    label_zh: str = Field(default="", max_length=60)
    label_en: str = Field(default="", max_length=90)


class DiagramDatum(WorkspaceModel):
    label_zh: str = Field(min_length=1, max_length=60)
    label_en: str = Field(min_length=1, max_length=80)
    x: float = Field(default=0, ge=-1e12, le=1e12, allow_inf_nan=False)
    y: float = Field(ge=-1e12, le=1e12, allow_inf_nan=False)


class KnowledgeDiagram(WorkspaceModel):
    kind: Literal["source_figure", "flow", "concept_map", "bar", "line", "scatter", "normal"]
    title_zh: str = Field(min_length=1, max_length=120)
    title_en: str = Field(min_length=1, max_length=160)
    reading_zh: str = Field(min_length=1, max_length=600)
    reading_en: str = Field(min_length=1, max_length=800)
    takeaway_zh: str = Field(min_length=1, max_length=400)
    takeaway_en: str = Field(min_length=1, max_length=600)
    evidence: Literal["source_text", "source_image", "illustration", "needs_review"]
    source_ids: list[str] = Field(min_length=1, max_length=6)
    figure_id: str = Field(default="", max_length=60)
    nodes: list[DiagramNode] = Field(default_factory=list, max_length=8)
    edges: list[DiagramEdge] = Field(default_factory=list, max_length=12)
    data: list[DiagramDatum] = Field(default_factory=list, max_length=24)
    x_label_zh: str = Field(default="", max_length=80)
    x_label_en: str = Field(default="", max_length=100)
    y_label_zh: str = Field(default="", max_length=80)
    y_label_en: str = Field(default="", max_length=100)
    normal_mode: Literal["shape", "probability", "standardize"] = "shape"


class KnowledgePoint(WorkspaceModel):
    title_zh: str = Field(min_length=1, max_length=160)
    title_en: str = Field(min_length=1, max_length=200)
    reading_blocks: list[KnowledgeReadingBlock] = Field(default_factory=list, max_length=5)
    diagrams: list[KnowledgeDiagram] = Field(default_factory=list, max_length=2)
    explanation_zh: str = Field(min_length=1, max_length=2400)
    explanation_en: str = Field(min_length=1, max_length=3200)
    takeaway_zh: str = Field(min_length=1, max_length=600)
    takeaway_en: str = Field(min_length=1, max_length=800)
    pitfalls_zh: str = Field(min_length=1, max_length=600)
    pitfalls_en: str = Field(min_length=1, max_length=800)
    source_ids: list[str] = Field(min_length=1, max_length=6)
    source_block_ids: list[str] = Field(default_factory=list, max_length=20)


class SourceCoverage(WorkspaceModel):
    source_id: str = Field(min_length=1, max_length=100)
    disposition: Literal["knowledge", "non_content", "needs_review"]
    note_zh: str = Field(min_length=1, max_length=500)
    note_en: str = Field(min_length=1, max_length=700)


class FormulaSymbol(WorkspaceModel):
    latex: str = Field(min_length=1, max_length=160)
    meaning_zh: str = Field(min_length=1, max_length=300)
    meaning_en: str = Field(min_length=1, max_length=400)


class StudyFormula(WorkspaceModel):
    name_zh: str = Field(min_length=1, max_length=160)
    name_en: str = Field(min_length=1, max_length=200)
    latex: str = Field(default="", max_length=1800)
    meaning_zh: str = Field(min_length=1, max_length=800)
    meaning_en: str = Field(min_length=1, max_length=1000)
    conditions_zh: str = Field(min_length=1, max_length=600)
    conditions_en: str = Field(min_length=1, max_length=800)
    symbols: list[FormulaSymbol] = Field(default_factory=list, max_length=16)
    evidence: Literal["text", "page_image", "structured", "needs_review"]
    source_block_ids: list[str] = Field(default_factory=list, max_length=12)
    source_ids: list[str] = Field(min_length=1, max_length=6)


class SolutionStep(WorkspaceModel):
    title_zh: str = Field(min_length=1, max_length=160)
    title_en: str = Field(min_length=1, max_length=200)
    explanation_zh: str = Field(min_length=1, max_length=1200)
    explanation_en: str = Field(min_length=1, max_length=1600)
    equation_latex: str = Field(default="", max_length=1800)


class WorkedExample(WorkspaceModel):
    problem_zh: str = Field(min_length=1, max_length=1600)
    problem_en: str = Field(min_length=1, max_length=2000)
    steps: list[SolutionStep] = Field(default_factory=list, max_length=10)
    answer_zh: str = Field(min_length=1, max_length=1600)
    answer_en: str = Field(min_length=1, max_length=2000)
    check_zh: str = Field(min_length=1, max_length=800)
    check_en: str = Field(min_length=1, max_length=1000)
    status: Literal["explained", "needs_review"]
    source_ids: list[str] = Field(min_length=1, max_length=6)
    source_block_ids: list[str] = Field(default_factory=list, max_length=24)


class LearningLayer(WorkspaceModel):
    stage: Literal["foundation", "connections", "application", "reflection"]
    goal_zh: str = Field(min_length=1, max_length=500)
    goal_en: str = Field(min_length=1, max_length=700)
    activity_zh: str = Field(min_length=1, max_length=900)
    activity_en: str = Field(min_length=1, max_length=1200)
    question_zh: str = Field(min_length=1, max_length=600)
    question_en: str = Field(min_length=1, max_length=800)
    source_ids: list[str] = Field(min_length=1, max_length=6)


class GuideSection(WorkspaceModel):
    title_zh: str = Field(min_length=1, max_length=160)
    title_en: str = Field(min_length=1, max_length=200)
    summary_zh: str = Field(min_length=1, max_length=600)
    summary_en: str = Field(min_length=1, max_length=900)
    points: list[KnowledgePoint] = Field(default_factory=list, max_length=10)
    coverage: list[SourceCoverage] = Field(min_length=1, max_length=4)
    formulas: list[StudyFormula] = Field(default_factory=list, max_length=8)
    worked_examples: list[WorkedExample] = Field(default_factory=list, max_length=4)
    learning_layers: list[LearningLayer] = Field(default_factory=list, max_length=4)


# The first response teaches the same source concepts in Chinese. English,
# artwork and worked solutions belong to the subsequent full-section request.
# Copy the field constraints so the smaller contract cannot bypass validation.
def _chinese_contract(name, model, *, overrides=None, omit=()):
    from copy import deepcopy
    from pydantic import create_model
    overrides = overrides or {}
    fields = {key: (overrides.get(key, field.annotation), deepcopy(field))
              for key, field in model.model_fields.items()
              if not key.endswith('_en') and key not in omit}
    return create_model(name, __base__=WorkspaceModel, **fields)


CoreReadingBlock = _chinese_contract('CoreReadingBlock', KnowledgeReadingBlock)
CorePoint = _chinese_contract('CorePoint', KnowledgePoint,
                            overrides={'reading_blocks': list[CoreReadingBlock]}, omit=('diagrams',))
CoreSymbol = _chinese_contract('CoreSymbol', FormulaSymbol)
CoreFormula = _chinese_contract('CoreFormula', StudyFormula, overrides={'symbols': list[CoreSymbol]})
CoreCoverage = _chinese_contract('CoreCoverage', SourceCoverage)
GuideCore = _chinese_contract('GuideCore', GuideSection,
                            overrides={'points': list[CorePoint], 'coverage': list[CoreCoverage],
                                       'formulas': list[CoreFormula]}, omit=('worked_examples', 'learning_layers'))


class ReviewCheck(WorkspaceModel):
    aspect: Literal["source_alignment", "symbols", "solution_steps", "learning_path"]
    result: Literal["pass", "needs_review", "not_applicable"]
    note_zh: str = Field(min_length=1, max_length=600)
    note_en: str = Field(min_length=1, max_length=800)


class GuidePointRevision(WorkspaceModel):
    index: int = Field(ge=0, le=9, strict=True)
    point: KnowledgePoint


class GuideReview(WorkspaceModel):
    summary_zh: str = Field(min_length=1, max_length=800)
    summary_en: str = Field(min_length=1, max_length=1000)
    checks: list[ReviewCheck] = Field(min_length=4, max_length=4)
    point_revisions: list[GuidePointRevision] = Field(default_factory=list, max_length=10)
    revised_section: Optional[GuideSection] = None


class GuideOverview(WorkspaceModel):
    summary_zh: str = Field(min_length=1, max_length=2200)
    summary_en: str = Field(min_length=1, max_length=3000)
    prerequisites_zh: list[Annotated[str, Field(min_length=1, max_length=250)]] = Field(min_length=1, max_length=8)
    prerequisites_en: list[Annotated[str, Field(min_length=1, max_length=250)]] = Field(min_length=1, max_length=8)
    review_checklist_zh: list[Annotated[str, Field(min_length=1, max_length=250)]] = Field(min_length=1, max_length=12)
    review_checklist_en: list[Annotated[str, Field(min_length=1, max_length=250)]] = Field(min_length=1, max_length=12)


class GuideDigest(WorkspaceModel):
    summary_zh: str = Field(min_length=1, max_length=1000)
    summary_en: str = Field(min_length=1, max_length=1500)


class CurriculumConcept(WorkspaceModel):
    title_zh: str = Field(min_length=1, max_length=100)
    title_en: str = Field(min_length=1, max_length=140)


class CurriculumModule(WorkspaceModel):
    id: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    title_zh: str = Field(min_length=1, max_length=120)
    title_en: str = Field(min_length=1, max_length=160)
    objective_zh: str = Field(min_length=1, max_length=350)
    objective_en: str = Field(min_length=1, max_length=500)
    bridge_zh: str = Field(default="", max_length=350)
    bridge_en: str = Field(default="", max_length=500)
    concepts: list[CurriculumConcept] = Field(min_length=1, max_length=12)
    source_indexes: list[Annotated[int, Field(ge=0, strict=True)]] = Field(min_length=1, max_length=48)
    prerequisites: list[str] = Field(default_factory=list, max_length=12)


class CourseCurriculum(WorkspaceModel):
    modules: list[CurriculumModule] = Field(min_length=1, max_length=16)


class TeachingSceneOutline(CurriculumModule):
    """Upstream scene contract plus locally required grounding and pedagogy."""
    type: Literal['slide'] = 'slide'
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=850)
    keyPoints: list[str] = Field(min_length=1, max_length=12)


class OpenMAICCurriculum(WorkspaceModel):
    languageDirective: str = Field(default='Teach in equivalent Chinese and English.', max_length=500)
    courseTitle: str = Field(default='', max_length=120)
    outlines: list[TeachingSceneOutline] = Field(min_length=1, max_length=16)


class BilingualLesson(WorkspaceModel):
    source_id: str = Field(min_length=1, max_length=100)
    title_zh: str = Field(min_length=1, max_length=160)
    title_en: str = Field(min_length=1, max_length=160)
    explanation_zh: str = Field(min_length=1, max_length=4000)
    explanation_en: str = Field(min_length=1, max_length=5000)
    study_goal_zh: str = Field(min_length=1, max_length=500)
    study_goal_en: str = Field(min_length=1, max_length=600)
    study_tasks_zh: list[str] = Field(min_length=1, max_length=4)
    key_terms: list[str] = Field(default_factory=list, max_length=12)


class AnalysisBatch(WorkspaceModel):
    lessons: list[BilingualLesson] = Field(min_length=1, max_length=6)


class PracticeAnswer(AnalysisRequest):
    exercise_id: str = Field(min_length=1, max_length=100)
    answer: str = Field(min_length=1, max_length=4000)


class GroundedQuestion(AnalysisRequest):
    question: str = Field(min_length=1, max_length=1000)


class TutorAnswer(WorkspaceModel):
    answer_zh: str = Field(min_length=1, max_length=5000)
    answer_en: str = Field(min_length=1, max_length=6000)
    source_ids: list[str] = Field(min_length=1, max_length=8)


class AnswerFeedback(WorkspaceModel):
    verdict: Literal["correct", "needs_review", "insufficient_evidence"]
    feedback_zh: str = Field(min_length=1, max_length=2000)
    feedback_en: str = Field(min_length=1, max_length=2500)
