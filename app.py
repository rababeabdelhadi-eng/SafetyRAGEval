
import streamlit as st

from src.db import fetch_benchmarks, fetch_events

st.set_page_config(
    page_title="SafetyRAG-Eval",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---- Custom sidebar branding
with st.sidebar:
    st.markdown(
        """
        <div style="padding: 12px 0 20px 0;">
            <div style="font-size: 25px; font-weight: 700;">
                🛡️ SafetyRAG-Eval
            </div>
            <div style="font-size: 11px; color: #8B9BAE;
                        letter-spacing: 1px;">
                ENGINEERING TRUST PLATFORM
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

# ---- Custom navigation
pages = [
    st.Page("pages/6_Dashboard.py", title="Dashboard", icon=":material/dashboard:", default=True),
    st.Page("pages/1_Documents.py", title="Document Library", icon=":material/folder_open:"),
    st.Page("pages/2_Ask.py", title="Evidence Q&A", icon=":material/chat:"),
    st.Page("pages/3_Verify.py", title="Claim Verification", icon=":material/shield_check:"),
    st.Page("pages/4_Drift.py", title="Specification Drift", icon=":material/compare_arrows:"),
    st.Page("pages/5_Benchmark.py", title="Benchmark & Evaluation", icon=":material/analytics:"),
]

navigation = st.navigation(pages)

with st.sidebar:
    st.divider()
    st.caption("SYSTEM STATUS")

    try:
        from src.llm import _secret
        key_ok = bool(_secret("GROQ_API_KEY"))
    except Exception:
        key_ok = False

    if key_ok:
        st.success("AI service configured")
    else:
        st.warning("AI service not configured")

navigation.run()
