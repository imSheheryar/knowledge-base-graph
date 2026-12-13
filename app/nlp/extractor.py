from __future__ import annotations

import hashlib
import re
from app.schemas.models import Document, Entity, Relation

STOP = {"The", "This", "It", "Data", "Product", "Applied", "AI"}
KNOWN_TYPES = {"PostgreSQL": "Technology", "Redis": "Technology", "Apache Airflow": "Technology", "Apache Kafka": "Technology", "Acme Search": "Product", "Acme Knowledge Assistant": "Product", "Acme Data Platform": "Product", "Acme Labs": "Organization", "Applied AI": "Team", "Product": "Team"}


def slug(value: str) -> str:
    return hashlib.sha1(value.lower().encode()).hexdigest()[:12]


def entity_for(name: str) -> Entity:
    clean = re.sub(r"\s+", " ", name.strip(" .,;:()"))
    clean = re.sub(r"^(?:the|a|an)\s+", "", clean, flags=re.IGNORECASE)
    return Entity(id=f"ent-{slug(clean)}", name=clean, entity_type=KNOWN_TYPES.get(clean, "Concept"))


def extract(document: Document) -> tuple[list[Entity], list[Relation]]:
    text = document.text
    candidates = set(re.findall(r"\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3}|[A-Z]{2,})\b", text))
    candidates.update(name for name in KNOWN_TYPES if name in text)
    candidates = {c for c in candidates if c not in STOP and len(c) > 2}
    entities = {e.name: e for e in (entity_for(c) for c in candidates)}
    relations: list[Relation] = []
    patterns = [
        (r"(?P<s>.+?) is (?:a|an) (?P<o>.+?)(?:\.|,)", "IS_A"),
        (r"(?P<s>.+?) (?:uses|utilizes|depends on) (?P<o>.+?)(?:\.|,)", "USES"),
        (r"(?P<s>.+?) (?:built by|maintained by|powered by) (?P<o>.+?)(?:\.|,)", "OWNED_BY"),
        (r"(?P<s>.+?) combines (?P<o>.+?)(?:\.|,)", "COMBINES"),
    ]
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        for pattern, predicate in patterns:
            match = re.search(pattern, sentence, flags=re.IGNORECASE)
            if not match:
                continue
            subject = next((entities[name] for name in entities if name.lower() in match.group("s").lower()), None)
            object_name = next((name for name in entities if name.lower() in match.group("o").lower()), None)
            if subject and object_name and subject.id != entities[object_name].id:
                relations.append(Relation(subject_id=subject.id, predicate=predicate, object_id=entities[object_name].id, evidence=sentence.strip(), document_id=document.id, confidence=0.86))
    # Add co-occurrence links for important concepts when a sentence explicitly mentions both.
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        mentioned = [e for e in entities.values() if e.name.lower() in sentence.lower()]
        if len(mentioned) >= 2:
            for left, right in zip(mentioned, mentioned[1:]):
                if not any(r.subject_id == left.id and r.object_id == right.id for r in relations):
                    relations.append(Relation(subject_id=left.id, predicate="MENTIONS", object_id=right.id, evidence=sentence.strip(), document_id=document.id, confidence=0.62))
    return list(entities.values()), relations
