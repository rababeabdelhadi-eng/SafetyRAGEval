import streamlit as st

from src.qa import answer_question

st.set_page_config(
    page_title="Evidence Q&A | SafetyRAG-Eval",
    page_icon="💬",
    layout="wide"
)

st.title("💬 Evidence Intelligence")
st.caption(
    "Ask engineering questions and receive answers grounded in "
    "retrieved datasheet passages with traceable source citations."
)

st.divider()

store = st.session_state.get("store")
if not store or not st.session_state.get("docs"):
    st.warning("Upload a document on the **Documents** page first.")
    st.stop()

st.subheader("Ask an engineering question")

st.markdown(
    """
    <div style="
        background: #FFFFFF;
        border: 1px solid #DCE5EC;
        border-left: 5px solid #087F8C;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 14px;
    ">
        <div style="font-size: 14px; font-weight: 700; color: #172B3A;">
            Evidence-grounded answers
        </div>
        <div style="font-size: 13px; color: #526575; margin-top: 5px;">
            Ask about operating limits, electrical characteristics,
            memory specifications or safety requirements.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

question = st.text_input(
    "Your question",
    placeholder="e.g. What is the maximum operating temperature?",
    help="Answers are generated using retrieved passages from your indexed documents."
)

if st.button("Ask", type="primary") and question:
    with st.spinner("Retrieving evidence and generating answer..."):
        try:
            result = answer_question(store, question)
        except Exception as e:
            st.error(f"Error: {e}")
            st.stop()

    st.subheader("Answer")

    if result["sources"]:
        st.success("Evidence retrieved from your documents.")
    else:
        st.warning("No sufficiently relevant evidence was found.")
    
    st.markdown(result["answer"])

    evidence = result.get("evidence", [])

    if evidence:
        st.subheader("Retrieved evidence")
        st.caption(
            "Source passages used to support the generated answer. "
            "Passages marked with a star are cited in the answer. "
            "Expand a citation to inspect the original extracted text."
        )

        for e in evidence:
            score = f"{e['score']:.3f}" if e["score"] is not None else "n/a"
            cited_label = " ⭐ Cited in answer" if e["cited"] else ""

            with st.expander(
                f"Evidence [{e['index']}] · {e['citation']} · "
                f"Similarity {score}{cited_label}"
            ):
                if e["cited"]:
                    st.success("This passage is cited in the answer.")

                st.markdown("**Source document:**")
                st.code(e["doc_id"])

                if e["chunk_id"]:
                    st.markdown("**Chunk ID:**")
                    st.code(e["chunk_id"])

                st.markdown("**Extracted passage:**")
                st.write(e["text"])
