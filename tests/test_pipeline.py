from pathlib import Path
from app.graph.store import GraphStore
from app.ingestion.pipeline import ingest_file
from app.nlp.extractor import extract
from app.schemas.models import Document


def test_extractor_returns_evidence_backed_graph():
    doc = Document(id="d1", title="Test", text="Acme Search depends on PostgreSQL.")
    entities, relations = extract(doc)
    names = {e.name for e in entities}
    assert {"Acme Search", "PostgreSQL"}.issubset(names)
    assert any(r.predicate == "USES" for r in relations)


def test_ingestion_and_neighborhood(tmp_path: Path):
    db = tmp_path / "test.db"
    source = tmp_path / "docs.jsonl"
    source.write_text('{"id":"d1","title":"Test","text":"Acme Search depends on PostgreSQL."}\n')
    store = GraphStore(f"sqlite:///{db}")
    result = ingest_file(source, store)
    assert result["documents"] == 1
    search = store.search("Acme Search")
    assert search
    neighborhood = store.neighborhood(search[0].entity.id)
    assert neighborhood and any(e.name == "PostgreSQL" for e in neighborhood.entities)
