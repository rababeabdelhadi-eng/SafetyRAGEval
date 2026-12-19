import pandas as pd
import streamlit as st

from src.ingest import load_document

st.set_page_config(page_title="Documents | SafetyRAG-Eval", page_icon="📄", layout="wide")
st.title("📄 Documents")

if "docs" not in st.session_state:
    st.session_state["docs"] = {}

files = st.file_uploader(
    "Upload datasheets / specifications",
    type=["pdf", "txt", "md"],
    accept_multiple_files=True,
)

for f in files or []:
    if f.name not in st.session_state["docs"]:
        with st.spinner(f"Parsing {f.name}..."):
            st.session_state["docs"][f.name] = load_document(f.name, f.getvalue())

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

    pick = st.selectbox("Preview chunks from", list(docs))
    for c in docs[pick][:5]:
        with st.expander(f"Page {c.page} · {c.chunk_id}"):
            st.text(c.text)
