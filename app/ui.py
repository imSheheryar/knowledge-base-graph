import streamlit as st
from app.graph.store import GraphStore
from app.ingestion.pipeline import ingest_file

st.set_page_config(page_title="Knowledge Base Graph", page_icon="KB", layout="wide")
store = GraphStore()
st.title("Knowledge Base Graph Explorer")
st.caption("Evidence-backed entities and relationships from a reproducible ingestion pipeline.")

stats = store.stats()
cols = st.columns(3)
cols[0].metric("Entities", stats.entities)
cols[1].metric("Relations", stats.relations)
cols[2].metric("Documents", stats.documents)

with st.sidebar:
    st.header("Pipeline")
    path = st.text_input("JSONL source", "data/raw/sample_docs.jsonl")
    if st.button("Run ingestion", type="primary"):
        st.json(ingest_file(path, store))
    st.divider()
    query = st.text_input("Search entities", "Acme")

st.subheader("Search results")
results = store.search(query) if query else []
for result in results:
    with st.expander(f"{result.entity.name} · {result.entity.entity_type} · score {result.score:.2f}"):
        st.write(result.entity.description or "No description extracted.")
        st.write("Connected entities:", ", ".join(e.name for e in result.connected_entities) or "None")
        neighborhood = store.neighborhood(result.entity.id, depth=1)
        if neighborhood:
            st.caption("Evidence")
            for relation in neighborhood.relations:
                st.write(f"`{relation.predicate}` — {relation.evidence} (confidence {relation.confidence:.2f})")
