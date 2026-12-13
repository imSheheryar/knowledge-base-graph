from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class Document(BaseModel):
    id: str
    title: str
    text: str
    source: str = "local"


class Entity(BaseModel):
    id: str
    name: str
    entity_type: str = "Concept"
    description: str | None = None


class Relation(BaseModel):
    subject_id: str
    predicate: str
    object_id: str
    evidence: str
    document_id: str
    confidence: float = Field(ge=0, le=1, default=0.8)


class GraphStats(BaseModel):
    entities: int
    relations: int
    documents: int
    last_ingested_at: datetime | None = None


class SearchResult(BaseModel):
    entity: Entity
    score: float
    connected_entities: list[Entity] = []


class Neighborhood(BaseModel):
    center: Entity
    entities: list[Entity]
    relations: list[Relation]
