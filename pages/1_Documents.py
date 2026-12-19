import pandas as pd
import streamlit as st

from src.ingest import load_document
from src.store import VectorStore

st.set_page_config(page_title="Documents | SafetyRAG-Eval", page_icon="📄", layout="wide")
st.title("📄 Documents")

if "docs" not in st.session_state:
    st.session_state["docs"] = {}
if "store" not in st.session_state:
    st.session_state["store"] = VectorStore()

files = st.file_uploader(
    "Upload datasheets / specifications",
    type=["pdf", "txt", "md"],
    accept_multiple_files=True,
)

for f in files or []:
    if f.name not in st.session_state["docs"]:
        with st.spinner(f"Parsing and indexing {f.name} (first run downloads the embedding model)..."):
            chunks = load_document(f.name, f.getvalue())
            st.session_state["store"].add(chunks)
            st.session_state["docs"][f.name] = chunks

docs = st.session_state["docs"]
if not docs:
    st.info("No documents yet. Upload a PDF datasheet to begin.")
else:
    rows = [
        {"Document": name, "Pages": len({c.page for c in ch}), "Chunks": len(ch),
         "Characters": sum(len(c.text) for c in ch)}
        for name, ch in docs.items()
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.subheader("🔎 Test retrieval")
    q = st.text_input("Try a query", placeholder="e.g. maximum operating voltage")
    if q:
        for h in st.session_state["store"].query(q, k=3):
            with st.expander(f"{h['doc_id']} · page {h['page']} · similarity {h['score']}"):
                st.text(h["text"])
