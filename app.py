import streamlit as st

from src.db import fetch_benchmarks, fetch_events

st.set_page_config(page_title="SafetyRAG-Eval", page_icon="🛡️", layout="wide")

st.title("🛡️ SafetyRAG-Eval")
st.caption("AI Trust & Safety and Specification-Drift Auditor for Embedded Systems")

docs = st.session_state.get("docs", {})
try:
    runs = fetch_benchmarks()
    events = fetch_events(1000)
except Exception:
    runs, events = [], []

try:
    from src.llm import _secret
    key_ok = bool(_secret("GROQ_API_KEY"))
except Exception:
    key_ok = False

c1, c2, c3, c4 = st.columns(4)
c1.metric("Documents loaded", len(docs))
c2.metric("Chunks indexed", sum(len(v) for v in docs.values()))
c3.metric("Claims verified", sum(e["kind"] == "verify" for e in events))
c4.metric("Latest benchmark accuracy", f"{runs[0]['accuracy']:.0%}" if runs else "n/a")

if key_ok:
    st.success("Groq API key configured.")
else:
    st.error("Groq API key missing. Add GROQ_API_KEY in the app's Settings → Secrets.")

st.subheader("Audit workflow")
a, b, c = st.columns(3)
with a:
    st.page_link("pages/1_Documents.py", label="1. Documents", icon="📄")
    st.caption("Upload datasheets; PDFs are parsed and indexed with page-level provenance.")
    st.page_link("pages/2_Ask.py", label="2. Ask", icon="💬")
    st.caption("Evidence-grounded answers with inline citations.")
with b:
    st.page_link("pages/3_Verify.py", label="3. Verify", icon="✅")
    st.caption("Check a claim; numbers are re-audited by code, not just the LLM.")
    st.page_link("pages/4_Drift.py", label="4. Drift", icon="🔀")
    st.caption("Compare two revisions and flag changed parameters by severity.")
with c:
    st.page_link("pages/5_Benchmark.py", label="5. Benchmark", icon="📊")
    st.caption("Labelled claims measure how reliably unsupported claims are caught.")
    st.page_link("pages/6_Dashboard.py", label="6. Dashboard", icon="📈")
    st.caption("Verdicts, risk levels, confusion matrix and the audit log.")

with st.expander("How it works"):
    st.markdown(
        """
- **Retrieval:** PyMuPDF → overlapping chunks → Sentence Transformers embeddings → ChromaDB.
- **Generation:** Groq (`openai/gpt-oss-20b`) answers only from retrieved passages and cites them.
- **Guardrail:** every number and unit in a claim is checked against the evidence by deterministic code.
  If the model says *supported* but a value is missing, the claim is raised to **HIGH** risk.
- **Audit trail:** verifications and benchmark runs are stored in SQLite and charted with Plotly.
"""
    )
