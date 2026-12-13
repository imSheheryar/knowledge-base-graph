from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import create_engine, String, Text, Float, DateTime, ForeignKey, select, func, or_
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.config import settings
from app.schemas.models import Entity, Relation, Document, GraphStats, Neighborhood, SearchResult


class Base(DeclarativeBase):
    pass


class EntityRow(Base):
    __tablename__ = "entities"
    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    entity_type: Mapped[str] = mapped_column(String(80), default="Concept")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class DocumentRow(Base):
    __tablename__ = "documents"
    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    title: Mapped[str] = mapped_column(String(500))
    text: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(255), default="local")
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class RelationRow(Base):
    __tablename__ = "relations"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    subject_id: Mapped[str] = mapped_column(ForeignKey("entities.id"), index=True)
    predicate: Mapped[str] = mapped_column(String(120), index=True)
    object_id: Mapped[str] = mapped_column(ForeignKey("entities.id"), index=True)
    evidence: Mapped[str] = mapped_column(Text)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)


class GraphStore:
    def __init__(self, database_url: str | None = None):
        url = database_url or settings.database_url
        if url.startswith("sqlite"):
            Path("data").mkdir(exist_ok=True)
            self.engine = create_engine(url, connect_args={"check_same_thread": False})
        else:
            self.engine = create_engine(url)
        self.Session = sessionmaker(self.engine, expire_on_commit=False)
        Base.metadata.create_all(self.engine)

    @staticmethod
    def _entity(row: EntityRow) -> Entity:
        return Entity(id=row.id, name=row.name, entity_type=row.entity_type, description=row.description)

    def upsert_document(self, doc: Document) -> None:
        with self.Session.begin() as s:
            existing = s.get(DocumentRow, doc.id)
            if existing:
                existing.title, existing.text, existing.source = doc.title, doc.text, doc.source
            else:
                s.add(DocumentRow(id=doc.id, title=doc.title, text=doc.text, source=doc.source))

    def upsert_entities(self, entities: list[Entity]) -> None:
        with self.Session.begin() as s:
            for entity in entities:
                existing = s.get(EntityRow, entity.id)
                if existing:
                    existing.name, existing.entity_type = entity.name, entity.entity_type
                    existing.description = entity.description or existing.description
                else:
                    s.add(EntityRow(id=entity.id, name=entity.name, entity_type=entity.entity_type, description=entity.description))

    def add_relations(self, relations: list[Relation]) -> None:
        with self.Session.begin() as s:
            for rel in relations:
                duplicate = s.scalar(select(RelationRow).where(
                    RelationRow.subject_id == rel.subject_id,
                    RelationRow.predicate == rel.predicate,
                    RelationRow.object_id == rel.object_id,
                    RelationRow.document_id == rel.document_id,
                ))
                if not duplicate:
                    s.add(RelationRow(subject_id=rel.subject_id, predicate=rel.predicate, object_id=rel.object_id, evidence=rel.evidence, document_id=rel.document_id, confidence=rel.confidence))

    def search(self, query: str, limit: int = 10) -> list[SearchResult]:
        q = f"%{query.lower()}%"
        with self.Session() as s:
            rows = s.scalars(select(EntityRow).where(or_(func.lower(EntityRow.name).like(q), func.lower(EntityRow.entity_type).like(q))).limit(limit)).all()
            results = []
            for row in rows:
                connected = self._neighbors(s, row.id)
                score = 1.0 if row.name.lower() == query.lower() else 0.7
                results.append(SearchResult(entity=self._entity(row), score=score, connected_entities=connected[:10]))
            return results

    def _neighbors(self, s, entity_id: str) -> list[Entity]:
        rels = s.scalars(select(RelationRow).where(or_(RelationRow.subject_id == entity_id, RelationRow.object_id == entity_id))).all()
        ids = {r.object_id if r.subject_id == entity_id else r.subject_id for r in rels}
        return [self._entity(row) for row in s.scalars(select(EntityRow).where(EntityRow.id.in_(ids))).all()]

    def neighborhood(self, entity_id: str, depth: int = 1) -> Neighborhood | None:
        with self.Session() as s:
            center = s.get(EntityRow, entity_id)
            if not center:
                return None
            seen = {entity_id}
            frontier = {entity_id}
            all_relations: list[Relation] = []
            for _ in range(max(1, min(depth, 3))):
                rel_rows = s.scalars(select(RelationRow).where(or_(RelationRow.subject_id.in_(frontier), RelationRow.object_id.in_(frontier)))).all()
                frontier = set()
                for r in rel_rows:
                    all_relations.append(Relation(subject_id=r.subject_id, predicate=r.predicate, object_id=r.object_id, evidence=r.evidence, document_id=r.document_id, confidence=r.confidence))
                    other = r.object_id if r.subject_id in seen else r.subject_id
                    if other not in seen:
                        seen.add(other); frontier.add(other)
            entities = [self._entity(row) for row in s.scalars(select(EntityRow).where(EntityRow.id.in_(seen))).all()]
            unique = {(r.subject_id, r.predicate, r.object_id): r for r in all_relations}
            return Neighborhood(center=self._entity(center), entities=entities, relations=list(unique.values()))

    def stats(self) -> GraphStats:
        with self.Session() as s:
            return GraphStats(entities=s.scalar(select(func.count()).select_from(EntityRow)) or 0, relations=s.scalar(select(func.count()).select_from(RelationRow)) or 0, documents=s.scalar(select(func.count()).select_from(DocumentRow)) or 0, last_ingested_at=s.scalar(select(func.max(DocumentRow.ingested_at))))

    def all_entities(self) -> list[Entity]:
        with self.Session() as s:
            return [self._entity(r) for r in s.scalars(select(EntityRow).order_by(EntityRow.name)).all()]
