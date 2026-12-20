import pandas as pd
import streamlit as st

from src.drift import PARAMS, detect_drift
from src.ingest import load_document
from src.store import VectorStore

st.set_page_config(
    page_title="Specification Drift | SafetyRAG-Eval",
    page_icon="🔀",
    layout="wide"
)

st.title("🔀 Specification Change Intelligence")

st.caption(
    "Compare engineering specifications across revisions, identify "
    "changed parameters and prioritize safety-critical differences."
)

st.divider()

if "docs" not in st.session_state:
    st.session_state["docs"] = {}
if "store" not in st.session_state:
    st.session_state["store"] = VectorStore()
docs, store = st.session_state["docs"], st.session_state["store"]

st.subheader("1. Upload specification revisions")
st.caption(
    "Select the older specification first and the newer specification second. "
    "The uploaded files will automatically be assigned to Revision A and Revision B."
)

st.markdown(
    """
    <div style="
        background: #FFFFFF;
        border: 1px solid #DCE5EC;
        border-left: 5px solid #087F8C;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 16px;
    ">
        <div style="font-size: 14px; font-weight: 700; color: #172B3A;">
            Revision comparison workspace
        </div>
        <div style="font-size: 13px; color: #526575; margin-top: 5px;">
            Upload an older and newer specification to detect parameter
            changes, missing values and potential engineering risks.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

old_file = st.file_uploader(
    "Upload old specification (Revision A)",
    type=["pdf", "txt"],
    key="drift_old_upload",
)

new_file = st.file_uploader(
    "Upload new specification (Revision B)",
    type=["pdf", "txt"],
    key="drift_new_upload",
)

if st.button("Prepare revisions", type="primary"):
    if old_file is None or new_file is None:
        st.warning("Please upload both revisions.")
    elif old_file.name == new_file.name:
        st.warning("Please use different filenames for the two revisions.")
    else:
        try:
            old_chunks = load_document(
                old_file.name,
                old_file.getvalue()
            )

            new_chunks = load_document(
                new_file.name,
                new_file.getvalue()
            )

            store.add(old_chunks)
            store.add(new_chunks)

            docs[old_file.name] = old_chunks
            docs[new_file.name] = new_chunks

            st.session_state["drift_pair"] = {
                "old": old_file.name,
                "new": new_file.name,
            }

            st.success("Both revisions are ready for automatic comparison.")

        except Exception as e:
            st.error(f"Could not prepare revisions: {e}")

pair = st.session_state.get("drift_pair")

if not pair:
    st.info("Upload both revisions above and click Prepare revisions.")
    st.stop()

old_name = pair["old"]
new_name = pair["new"]

if old_name not in docs or new_name not in docs:
    st.warning("Please prepare both revisions again.")
    st.stop()

st.divider()
st.subheader("2. Configure comparison")

c1, c2 = st.columns(2)

with c1:
    st.info(f"**Revision A — Older**\n\n{old_name}")

with c2:
    st.success(f"**Revision B — Newer**\n\n{new_name}")

selected = st.multiselect(
    "Engineering parameters to compare",
    list(PARAMS),
    default=list(PARAMS),
    help="Select the specification parameters you want to audit."
)

if st.button("🔍 Analyze specification changes", type="primary"):
    if old_name == new_name:
        st.warning("Choose two different documents.")
        st.stop()

    st.divider()
    st.subheader("3. Drift analysis results")

    rows = detect_drift(
        store,
        docs[old_name][0].doc_id,
        docs[new_name][0].doc_id,
        selected
    )
    changed = [r for r in rows if r["status"] in ("CHANGED", "ONLY IN ONE REVISION")]
    m1, m2, m3 = st.columns(3)

    with m1:
        st.metric("Parameters analyzed", len(rows))
    
    with m2:
        st.metric("Detected changes", len(changed))
    
    with m3:
        high_count = sum(r["severity"] == "HIGH" for r in changed)
        st.metric("High-risk changes", high_count)
    high_changes = [
    r for r in changed
    if r["severity"] == "HIGH"
    ]
    
    if high_changes:
        st.error(
            f"⚠️ SAFETY ALERT: {len(high_changes)} high-severity "
            "specification change(s) detected. "
            "Engineering review is required."
        )
    else:
        st.success("No high-severity specification changes detected.")

    icon = {"HIGH": "🔴 HIGH", "MEDIUM": "🟠 MEDIUM", "-": "-"}
    df = pd.DataFrame([{
        "Parameter": r["parameter"],
        "Status": r["status"],
        "Severity": icon[r["severity"]],
        "Removed / old": r["removed"],
        "Added / new": r["added"],
        "Old pages": r["old_pages"],
        "New pages": r["new_pages"],
    } for r in rows])
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Parameter": st.column_config.TextColumn(
                "Engineering parameter",
                width="medium"
            ),
            "Status": st.column_config.TextColumn("Change status"),
            "Severity": st.column_config.TextColumn("Risk severity"),
            "Removed / old": st.column_config.TextColumn(
                "Previous value",
                width="large"
            ),
            "Added / new": st.column_config.TextColumn(
                "Updated value",
                width="large"
            ),
            "Old pages": st.column_config.TextColumn("Revision A pages"),
            "New pages": st.column_config.TextColumn("Revision B pages"),
        },
    )

    if not changed:
        st.success("No specification changes detected in the selected parameters.")

    if changed:
        st.divider()
        st.subheader("4. Supporting evidence")
        st.caption(
            "Review the extracted source passages from both revisions "
            "to understand exactly what changed."
        )
        for r in changed:
            with st.expander(f"{r['parameter']}: {r['status']}"):
                left, right = st.columns(2)
                left.markdown(f"**{old_name}**")
                for h in r["old_hits"]:
                    left.text(f"[page {h['page']}, similarity {h['score']}]\n{h['text']}")
                right.markdown(f"**{new_name}**")
                for h in r["new_hits"]:
                    right.text(f"[page {h['page']}, similarity {h['score']}]\n{h['text']}")
