
import pandas as pd
import streamlit as st

from src.ingest import load_document
from src.security import detect_prompt_injection, redact_secrets, validate_upload
from src.store import VectorStore

st.set_page_config(
    page_title="Documents | SafetyRAG-Eval",
    page_icon="📄",
    layout="wide"
)

# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("📄 Document Intelligence")

st.caption(
    "Upload, process, index and inspect embedded systems "
    "datasheets and technical specifications."
)

st.divider()

# --------------------------------------------------
# SESSION INITIALIZATION
# --------------------------------------------------

if "docs" not in st.session_state:
    st.session_state["docs"] = {}

if "store" not in st.session_state:
    st.session_state["store"] = VectorStore()

docs = st.session_state["docs"]
store = st.session_state["store"]


# --------------------------------------------------
# DOCUMENT UPLOAD
# --------------------------------------------------

st.subheader("1. Upload technical documents")

st.markdown(
    """
    <div style="
        background: #FFFFFF;
        border: 1px solid #DCE5EC;
        border-left: 5px solid #087F8C;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 16px;
    ">
        <div style="font-size: 16px; font-weight: 700; color: #172B3A;">
            Document ingestion
        </div>
        <div style="font-size: 13px; color: #526575; margin-top: 6px;">
            Upload PDF, TXT or Markdown specifications.
            Documents are extracted, split into evidence chunks,
            embedded and indexed for retrieval.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

uploaded_files = st.file_uploader(
    "Select datasheets or specification files",
    type=["pdf", "txt", "md"],
    accept_multiple_files=True,
    help="Upload embedded systems documentation for analysis."
)

if uploaded_files:

    for file in uploaded_files:

        if file.name in docs:
            st.warning(f"{file.name} is already indexed.")
            continue

        with st.spinner(f"Processing {file.name}..."):

            try:
                file_bytes = file.getvalue()

                problem = validate_upload(file.name, file_bytes)
                if problem:
                    st.error(f"{file.name}: {problem}")
                    continue

                chunks = load_document(file.name, file_bytes)

                if not chunks:
                    st.warning(
                        f"{file.name}: No extractable text found. "
                        "The document may contain scanned images."
                    )
                    continue

                store.add(chunks)

                docs[file.name] = chunks
                if detect_prompt_injection(" ".join(c.text for c in chunks)):
                    st.warning(
                        f"{file.name}: contains instruction-like text (for example "
                        "'ignore previous instructions'). It is treated as data, "
                        "but review the document before trusting answers."
                    )

                st.success(
                    f"Successfully indexed {file.name}: "
                    f"{len(chunks)} chunks."
                )

            except Exception as error:
                st.error(
                    f"Could not process {file.name}: {redact_secrets(error)}"
                )


# --------------------------------------------------
# DOCUMENT STATISTICS
# --------------------------------------------------

st.divider()

st.subheader("2. Document statistics")

if not docs:

    st.info("No documents indexed yet. Upload a document above.")

else:

    total_documents = len(docs)

    total_chunks = sum(
        len(chunks) for chunks in docs.values()
    )

    total_pages = sum(
        len(set(chunk.page for chunk in chunks))
        for chunks in docs.values()
    )

    st.markdown("### Library overview")

    c1, c2, c3 = st.columns(3)
    
    with c1:
        st.metric("Indexed documents", total_documents)
    
    with c2:
        st.metric("Evidence chunks", total_chunks)
    
    with c3:
        st.metric("Extracted pages", total_pages)

    # --------------------------------------------------
    # DOCUMENT INVENTORY
    # --------------------------------------------------

    st.subheader("Document inventory")

    rows = []

    for name, chunks in docs.items():

        rows.append({
            "Filename": name,
            "Document ID": chunks[0].doc_id,
            "Pages": len(set(c.page for c in chunks)),
            "Chunks": len(chunks),
            "Characters": sum(len(c.text) for c in chunks)
        })

    df = pd.DataFrame(rows)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Filename": st.column_config.TextColumn(
                "Document name",
                width="large"
            ),
            "Document ID": st.column_config.TextColumn(
                "Document identifier",
                width="medium"
            ),
            "Pages": st.column_config.NumberColumn(
                "Pages",
                format="%d"
            ),
            "Chunks": st.column_config.NumberColumn(
                "Evidence chunks",
                format="%d"
            ),
            "Characters": st.column_config.NumberColumn(
                "Characters",
                format="%d"
            ),
        },
    )

    # --------------------------------------------------
    # DOCUMENT PREVIEW
    # --------------------------------------------------

    st.subheader("3. Evidence explorer")
    st.caption(
        "Inspect extracted specification content by document and page. "
        "Each passage retains its source provenance."
    )

    selected_doc = st.selectbox(
        "Select a document",
        list(docs.keys())
    )

    selected_chunks = docs[selected_doc]

    selected_page = st.selectbox(
        "Select a page",
        sorted(set(c.page for c in selected_chunks))
    )

    page_chunks = [
        c for c in selected_chunks
        if c.page == selected_page
    ]

    for index, chunk in enumerate(page_chunks, 1):

        with st.expander(
            f"Evidence chunk {index} · {len(chunk.text)} characters"
        ):
            st.text(chunk.text)


    # --------------------------------------------------
    # RETRIEVAL TEST
    # --------------------------------------------------

    st.divider()

    st.subheader("4. Semantic evidence search")
    st.caption(
        "Search indexed technical documentation using natural-language "
        "engineering questions. Results include source pages and similarity scores."
    )

    question = st.text_input(
        "Enter an engineering search query",
        placeholder="Example: Maximum recommended operating voltage"
    )

    if st.button("Search documentation", type="primary"):

        if not question.strip():

            st.warning("Please enter a search query.")

        else:

            with st.spinner("Searching indexed documentation..."):

                try:

                    results = store.query(
                        question,
                        k=5,
                        doc_id=docs[selected_doc][0].doc_id
                    )

                    if not results:

                        st.warning("No relevant evidence retrieved.")

                    else:

                        st.success(
                            f"Retrieved {len(results)} evidence passages."
                        )

                        for index, hit in enumerate(results, 1):

                            with st.expander(
                                f"Result {index} | "
                                f"Page {hit['page']} | "
                                f"Similarity {hit['score']:.3f}"
                            ):

                                st.write(hit["text"])

                except Exception as error:

                    st.error(f"Retrieval failed: {redact_secrets(error)}")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "SafetyRAG-Eval | Document Intelligence Module | "
    "Evidence extraction and semantic indexing"
)
