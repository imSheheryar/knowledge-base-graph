from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from app.graph.store import GraphStore
from app.ingestion.pipeline import ingest_file
from app.config import settings

app = FastAPI(title="Knowledge Base Graph API", version="0.1.0", description="Explore entities and evidence-backed relationships.")
store = GraphStore()

@app.get("/health")
def health():
    return {"status": "ok", "service": "knowledge-base-graph"}

@app.get("/stats")
def stats():
    return store.stats()

@app.get("/entities")
def entities():
    return {"items": store.all_entities()}

@app.get("/search")
def search(q: str = Query(min_length=1), limit: int = Query(default=10, ge=1, le=50)):
    return {"query": q, "items": store.search(q, limit)}

@app.get("/entities/{entity_id}/neighborhood")
def neighborhood(entity_id: str, depth: int = Query(default=1, ge=1, le=3)):
    result = store.neighborhood(entity_id, depth)
    if result is None:
        raise HTTPException(status_code=404, detail="Entity not found")
    return result

@app.post("/ingest")
def ingest(path: str = str(settings.data_dir / "raw" / "sample_docs.jsonl")):
    return ingest_file(path, store)


def run():
    import uvicorn
    uvicorn.run("app.api.main:app", host="0.0.0.0", port=8000, reload=True)
