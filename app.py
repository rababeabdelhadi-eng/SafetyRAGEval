import streamlit as st

st.set_page_config(page_title="SafetyRAG-Eval", page_icon="🛡️", layout="wide")

st.title("🛡️ SafetyRAG-Eval")
st.caption("AI Trust & Safety and Specification-Drift Auditor for Embedded Systems")

docs = st.session_state.get("docs", {})
c1, c2, c3 = st.columns(3)
c1.metric("Documents loaded", len(docs))
c2.metric("Total chunks", sum(len(v) for v in docs.values()))
c3.metric("Pages indexed", sum(len({c.page for c in v}) for v in docs.values()))

st.markdown(
    """
**Workflow**
1. **Documents**: upload datasheets and specifications
2. **Ask**: evidence-grounded engineering Q&A
3. **Verify**: check individual claims against the documents
4. **Drift**: compare specification revisions
5. **Benchmark** and **Dashboard**: audit results
"""
)
st.info("Start with the **Documents** page in the sidebar.")
