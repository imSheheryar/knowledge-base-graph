from __future__ import annotations

import argparse
import json
from pathlib import Path
from app.config import settings
from app.graph.store import GraphStore
from app.nlp.extractor import extract
from app.schemas.models import Document


def ingest_file(path: str | Path, store: GraphStore | None = None) -> dict:
    store = store or GraphStore()
    documents = entities = relations = 0
    with Path(path).open() as f:
        for line in f:
            if not line.strip():
                continue
            doc = Document.model_validate(json.loads(line))
            found_entities, found_relations = extract(doc)
            store.upsert_document(doc)
            store.upsert_entities(found_entities)
            store.add_relations(found_relations)
            documents += 1; entities += len(found_entities); relations += len(found_relations)
    return {"documents": documents, "entities_seen": entities, "relations_seen": relations, "stats": store.stats().model_dump(mode="json")}


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest JSONL documents into the knowledge graph")
    parser.add_argument("path", nargs="?", default=str(settings.data_dir / "raw" / "sample_docs.jsonl"))
    args = parser.parse_args()
    print(json.dumps(ingest_file(args.path), indent=2, default=str))


if __name__ == "__main__":
    main()
