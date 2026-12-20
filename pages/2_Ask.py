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

question = st.text_input(
    "Engineering question",
    placeholder="e.g. What is the operating temperature range?",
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

    if result["sources"]:
        st.subheader("Evidence")
        for i, h in enumerate(result["sources"], 1):
            with st.expander(f"[{i}] {h['doc_id']} · page {h['page']} · similarity {h['score']}"):
                st.text(h["text"])
