# Knowledge Base Graph

An end-to-end, recruiter-ready knowledge graph project that turns semi-structured documents into an evidence-backed graph and exposes it through a FastAPI service and Streamlit explorer.

## Why this project is portfolio-worthy

This repository demonstrates data ingestion, NLP extraction, entity normalization, graph persistence, evidence tracking, API design, testing, Dockerization, and an interactive product surface. The graph is deliberately queryable and explainable: every relation retains the source document and sentence that produced it.

## Architecture

```text
JSONL documents -> ingestion pipeline -> entity/relation extraction -> normalized graph store
                                                                    |-> FastAPI search/neighborhood API
                                                                    |-> Streamlit explorer
                                                                    |-> optional Neo4j deployment
```

The default local store is SQLite so the project runs without cloud credentials. The Docker Compose file also starts Neo4j for the next iteration of the project; the storage interface is isolated in `app/graph/store.py` so a Neo4j adapter can be added without changing the API or extraction contract.

## Quickstart

```bash
cd knowledge-base-graph
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
kbg-ingest data/raw/sample_docs.jsonl
uvicorn app.api.main:app --reload
# In another terminal:
streamlit run app/ui.py
```

Then open `http://localhost:8000/docs` for Swagger UI or `http://localhost:8501` for the explorer.

## API examples

```bash
curl http://localhost:8000/stats
curl 'http://localhost:8000/search?q=Acme%20Search'
curl 'http://localhost:8000/entities/<entity-id>/neighborhood?depth=2'
curl -X POST http://localhost:8000/ingest
```

## Data contract

Input is JSONL with `id`, `title`, `text`, and optional `source`. Relations contain `subject_id`, `predicate`, `object_id`, `evidence`, `document_id`, and `confidence`. This makes model output auditable and suitable for human review.

## Quality checks

```bash
pytest -q
```

## Docker

```bash
docker compose up --build
```

## Suggested production upgrades

1. Replace the deterministic extractor with a constrained LLM or spaCy/transformer model and keep the same Pydantic relation contract.
2. Add embeddings and hybrid vector + graph retrieval.
3. Implement the Neo4j adapter and Cypher-based neighborhood queries.
4. Add document chunking, source URLs, incremental change detection, and dead-letter handling.
5. Add MLflow or Weights & Biases for extraction evaluation and confidence calibration.
6. Add CI with linting, tests, Docker builds, and security scanning.

## License

MIT
