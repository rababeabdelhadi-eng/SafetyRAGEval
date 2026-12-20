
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
        <div style="
            padding: 22px 14px 24px 14px;
            margin-bottom: 10px;
            border-radius: 12px;
            background: linear-gradient(145deg, #102A43 0%, #087F8C 65%, #12A6A0 100%);
        ">
            <div style="
                font-size: 24px;
                font-weight: 800;
                color: #FFFFFF;
                letter-spacing: -0.5px;
            ">
                🛡️ SafetyRAG-Eval
            </div>
            <div style="
                font-size: 10px;
                color: #D8F3F0;
                letter-spacing: 1.5px;
                margin-top: 7px;
            ">
                ENGINEERING AI TRUST PLATFORM
            </div>
            <div style="
                font-size: 11px;
                color: #FFFFFF;
                opacity: 0.85;
                margin-top: 12px;
            ">
                AI Verification · Risk Analysis · Drift Detection
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

# ---- Custom navigation
pages = [
    st.Page("pages/6_Dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("pages/1_Documents.py", title="Document Library", icon="📁"),
    st.Page("pages/2_Ask.py", title="Evidence Q&A", icon="💬"),
    st.Page("pages/3_Verify.py", title="Claim Verification", icon="🛡️"),
    st.Page("pages/4_Drift.py", title="Specification Drift", icon="🔀"),
    st.Page("pages/5_Benchmark.py", title="Benchmark & Evaluation", icon="📈"),
]

navigation = st.navigation(pages, position="hidden")

# ---- Sidebar links
st.markdown(
    """
    <style>
    [data-testid="stSidebar"] [data-testid="stPageLink"] a {
        border-radius: 9px;
        padding: 10px 12px;
        margin: 3px 0;
        transition: background 0.2s ease;
    }

    [data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
        background-color: #E3F3F2;
        color: #087F8C;
    }

    [data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {
        background-color: #E3F3F2;
        color: #087F8C;
        font-weight: 700;
        border-left: 3px solid #087F8C;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown(
        """
        <div style="
            font-size: 11px;
            font-weight: 800;
            letter-spacing: 1.8px;
            color: #718494;
            margin: 8px 0 12px 4px;
        ">
            WORKSPACE
        </div>
        """,
        unsafe_allow_html=True,
    )

    for page in pages:
        st.page_link(
            page,
            label=page.title,
            icon=page.icon,
            use_container_width=True,
        )
        st.write("")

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
