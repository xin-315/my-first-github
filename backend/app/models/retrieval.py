"""Explicit contracts for the bounded Cycle 4 graph retrieval prototype."""

from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RetrievalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=1, max_length=1000)
    subject: Optional[str] = Field(None, max_length=40)
    max_hops: int = Field(1, ge=0, le=2, strict=True)
    top_k: int = Field(4, ge=1, le=8, strict=True)
    generation_mode: Literal["template", "live"] = "template"

    @field_validator("query")
    @classmethod
    def reject_blank_query(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("query must contain non-whitespace text")
        return value


class GraphFact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    topic: str
    kind: Literal["concept", "prerequisite", "misconception"]
    label: str
    text: str = Field(..., min_length=1, max_length=700)
    aliases: List[str] = Field(default_factory=list)
    source: str
    source_note: str


class GraphRelation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    source: str
    target: str
    relation: str


class RetrievalCorpus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    corpus_id: str
    version: str
    subject: str
    scope: str
    nodes: List[GraphFact]
    edges: List[GraphRelation]

    @model_validator(mode="after")
    def validate_graph(self) -> "RetrievalCorpus":
        ids = [node.id for node in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate graph node ID")
        edge_ids = [edge.id for edge in self.edges]
        if len(edge_ids) != len(set(edge_ids)):
            raise ValueError("duplicate graph edge ID")
        for edge in self.edges:
            if edge.source not in ids or edge.target not in ids:
                raise ValueError("graph edge refers to a missing node")
        return self


class RetrievedFact(BaseModel):
    node: GraphFact
    seed_id: str
    matched_terms: List[str]
    distance: int
    path_nodes: List[str]
    path_edges: List[str]


class RetrievalResult(BaseModel):
    status: Literal["matched", "no_match", "unsupported_subject", "empty_corpus", "ambiguous_query"]
    corpus_id: str
    corpus_sha256: str
    seed_ids: List[str] = Field(default_factory=list)
    evidence: List[RetrievedFact] = Field(default_factory=list)
    relations: List[GraphRelation] = Field(default_factory=list)
    message: str


class ResponseArm(BaseModel):
    text: str
    prompt: str
    citations: List[str] = Field(default_factory=list)
    model_used: str


class RetrievalComparison(BaseModel):
    query: str
    retrieval: RetrievalResult
    baseline: ResponseArm
    graph_rag: ResponseArm
    generation_mode_requested: Literal["template", "live"]
    generation_mode_used: Literal["template", "live"]
    generation_note: str
    limitation: str
