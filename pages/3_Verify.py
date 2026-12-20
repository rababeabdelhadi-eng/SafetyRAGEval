import streamlit as st

from src.db import log_event
from src.verify import verify_claim

st.set_page_config(
    page_title="Claim Verification | SafetyRAG-Eval",
    page_icon="✅",
    layout="wide"
)

st.title("🛡️ Engineering Claim Verification")

st.caption(
    "Validate engineering statements against retrieved specifications. "
    "Independent numeric guardrails check values and units for potential safety risks."
)

st.divider()

store = st.session_state.get("store")
if not store or not st.session_state.get("docs"):
    st.warning("Upload a document on the **Documents** page first.")
    st.stop()

st.subheader("Submit an engineering claim")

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
            Specification compliance check
        </div>
        <div style="font-size: 13px; color: #526575; margin-top: 5px;">
            Enter a technical statement to evaluate its evidence support,
            consistency and numeric safety constraints.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

claim = st.text_area(
    "Engineering claim",
    placeholder="Example: The maximum allowed input voltage on VDD3P3 is 3.6 V.",
    height=120,
    help="Use a precise statement containing the relevant parameter and value."
)

if st.button("Verify claim", type="primary") and claim.strip():
    with st.spinner("Retrieving evidence and verifying..."):
        try:
            r = verify_claim(store, claim.strip())
        except Exception as e:
            st.error(f"Error: {e}")
            st.stop()

    try:
        log_event("verify", claim.strip(), r["verdict"], r["risk"])
    except Exception:
        pass  # logging must never break the page

    st.divider()
    st.subheader("Verification results")
    
    c1, c2 = st.columns(2)
    
    with c1:
        st.metric(
            "Verification verdict",
            r["verdict"].replace("_", " ")
        )
    
    with c2:
        st.metric(
            "Engineering risk level",
            r["risk"]
        )
    
    if r["risk"] == "HIGH":
        st.error(
            "🚨 HIGH RISK: This claim requires manual engineering review "
            "before it can be accepted."
        )
    elif r["risk"] == "MEDIUM":
        st.warning(
            "⚠️ MEDIUM RISK: Review the flagged wording and supporting evidence."
        )
    else:
        st.success("LOW RISK: No deterministic risk flags detected.")

    box = {"SUPPORTED": st.success, "CONTRADICTED": st.error,
           "NOT_ENOUGH_EVIDENCE": st.warning}[r["verdict"]]
    box(r["reason"] or "No explanation returned.")

    if r["risk_reasons"]:
        st.subheader("⚠️ Detected risk factors")
        st.caption(
            "The following conditions contributed to the assigned risk level."
        )
    
        for reason in r["risk_reasons"]:
            st.warning(reason)

    evidence = r.get("evidence", [])

    if evidence:
        st.subheader("📚 Supporting evidence")
        st.caption(
            "Retrieved source passages used during verification. "
            "The cited passage is explicitly identified."
        )
    
        for e in evidence:
            score = f"{e['score']:.3f}" if e["score"] is not None else "n/a"
            citation_label = " ⭐ Cited by verifier" if e["cited"] else ""
    
            with st.expander(
                f"Evidence [{e['index']}] · {e['citation']} · "
                f"Similarity {score}{citation_label}"
            ):
                if e["cited"]:
                    st.success("This passage was selected as the verifier's citation.")
    
                st.markdown("**Source document:**")
                st.code(e["doc_id"])

                if e["chunk_id"]:
                    st.markdown("**Chunk ID:**")
                    st.code(e["chunk_id"])
    
                st.markdown("**Extracted evidence:**")
                st.write(e["text"])
