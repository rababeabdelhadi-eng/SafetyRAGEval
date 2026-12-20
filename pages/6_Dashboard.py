import json

import pandas as pd
import plotly.express as px
import streamlit as st
from src.db import fetch_benchmarks, fetch_events
from src.report import build_report
from src.metrics import summarize
from src.db import fetch_benchmarks, fetch_events

st.set_page_config(page_title="Dashboard | SafetyRAG-Eval", page_icon="📈", layout="wide")
st.title("🛡️ Engineering Trust Dashboard")
st.caption(
    "Monitor verification activity, engineering risk, benchmark quality, "
    "and audit history across your AI safety evaluation workflow."
)
st.divider()

COLS = ["id", "ts", "kind", "subject", "verdict", "risk"]
events = pd.DataFrame(fetch_events(1000), columns=COLS)
runs = fetch_benchmarks()
verifs = events[events["kind"] == "verify"]

VERDICT_COLORS = {"SUPPORTED": "#00C2A8", "CONTRADICTED": "#FF4B4B", "NOT_ENOUGH_EVIDENCE": "#FFA62B"}
RISK_COLORS = {"LOW": "#00C2A8", "MEDIUM": "#FFA62B", "HIGH": "#FF4B4B"}
LABELS = ["SUPPORTED", "CONTRADICTED", "NOT_ENOUGH_EVIDENCE"]

# ---- KPIs
st.subheader("System overview")

high_risk_count = int((verifs["risk"] == "HIGH").sum())

k1, k2, k3, k4, k5 = st.columns(5)

with k1:
    st.metric("Audit events", len(events))

with k2:
    st.metric("Claims verified", len(verifs))

with k3:
    st.metric("High-risk claims", high_risk_count, delta=None)

with k4:
    st.metric(
        "Benchmark accuracy",
        f"{runs[0]['accuracy']:.0%}" if runs else "n/a"
    )

with k5:
    st.metric(
        "Unsafe benchmark passes",
        runs[0]["unsafe_passes"] if runs else "n/a"
    )

st.divider()

if high_risk_count:
    st.error(
        f"🚨 Audit alert: {high_risk_count} high-risk claim(s) "
        "recorded. Manual engineering review is recommended."
    )
else:
    st.success("No high-risk claims recorded in the current audit log.")

if events.empty and not runs:
    st.info("No data yet. Verify a few claims on the **Verify** page and run the **Benchmark**.")
    st.stop()

# ---- Verification activity
st.subheader("Verification activity")
left, right = st.columns(2)

if verifs.empty:
    left.info("No verified claims yet.")
else:
    vc = verifs["verdict"].value_counts().reset_index()
    vc.columns = ["verdict", "count"]
    fig = px.pie(vc, names="verdict", values="count", hole=0.55, title="Verdicts",
                 color="verdict", color_discrete_map=VERDICT_COLORS, template="plotly_white")
    left.plotly_chart(fig, use_container_width=True)

    rc = verifs["risk"].value_counts().reindex(["LOW", "MEDIUM", "HIGH"], fill_value=0).reset_index()
    rc.columns = ["risk", "count"]
    fig = px.bar(rc, x="risk", y="count", title="Risk levels", color="risk",
                 color_discrete_map=RISK_COLORS, template="plotly_white")
    fig.update_layout(showlegend=False)
    right.plotly_chart(fig, use_container_width=True)

# ---- Benchmark quality
st.subheader("Benchmark quality")
if not runs:
    st.info("No benchmark runs yet. Open the **Benchmark** page and run it.")
else:
    left, right = st.columns(2)

    details = pd.DataFrame(json.loads(runs[0]["details"]))
    matrix = (pd.crosstab(details["expected"], details["verdict"])
              .reindex(index=LABELS, columns=LABELS, fill_value=0))
    fig = px.imshow(matrix, text_auto=True, color_continuous_scale="Teal", template="plotly_white",
                    labels=dict(x="Predicted verdict", y="Expected verdict", color="Claims"),
                    title="Latest run: expected vs predicted")
    left.plotly_chart(fig, use_container_width=True)

    hist = pd.DataFrame(runs).sort_values("id")
    hist["run"] = range(1, len(hist) + 1)
    long = hist.melt(id_vars="run", value_vars=["accuracy", "recall", "false_alarm"],
                     var_name="metric", value_name="value")
    fig = px.line(long, x="run", y="value", color="metric", markers=True,
                  title="Metrics across runs", template="plotly_white")
    fig.update_yaxes(range=[0, 1.05], tickformat=".0%")
    fig.update_xaxes(dtick=1)
    right.plotly_chart(fig, use_container_width=True)

    latest = runs[0]
    st.caption(
        f"Latest run: {latest['ts']} UTC · model `{latest['model']}` · "
        f"{latest['unsafe_passes']} unsafe passes · {latest['guard_catches']} numeric-guard catches"
    )
    latest = runs[0]
    st.caption(
        f"Latest run: {latest['ts']} UTC · model `{latest['model']}` · "
        f"{latest['unsafe_passes']} unsafe passes · {latest['guard_catches']} numeric-guard catches"
    )

    # RAG quality metrics for the latest run (older runs may not have them)
    records = json.loads(runs[0]["details"])
    rag = summarize(records)
    st.markdown("**RAG quality metrics (latest run)**")
    if all(v is None for v in rag.values()):
        st.info("The latest run has no RAG metrics yet. Run the benchmark again.")
    else:
        left, right = st.columns(2)

        names = {
            "hit_rate_at_1": "Hit rate@1",
            "hit_rate_at_3": "Hit rate@3",
            "mrr": "MRR",
            "groundedness": "Groundedness",
            "abstention_accuracy": "Abstention accuracy",
        }
        agg = pd.DataFrame(
            [{"metric": label, "value": rag[key]} for key, label in names.items() if rag[key] is not None]
        )
        fig = px.bar(agg, x="metric", y="value", text_auto=".2f",
                     title="Aggregate RAG metrics", template="plotly_white")
        fig.update_yaxes(range=[0, 1.05])
        left.plotly_chart(fig, use_container_width=True)

        per_q = pd.DataFrame(records)
        if "latency_s" in per_q and per_q["latency_s"].notna().any():
            fig = px.bar(per_q, x="id", y="latency_s", title="Latency per question (s)",
                         template="plotly_white")
            right.plotly_chart(fig, use_container_width=True)
            right.caption(f"Average {rag['latency_avg']:.2f}s · max {rag['latency_max']:.2f}s")

        cols = [c for c in ["id", "expected", "verdict", "first_relevant_rank",
                            "groundedness", "latency_s"] if c in per_q]
        st.dataframe(per_q[cols], use_container_width=True, hide_index=True)

# ---- Audit log
st.subheader("Recent audit log")
st.caption("Latest 50 verification and audit events.")

if events.empty:
    st.info("No audit events available yet.")
else:
    audit_view = events[["ts", "kind", "subject", "verdict", "risk"]].head(50).copy()

    audit_view["kind"] = audit_view["kind"].str.title()
    audit_view["verdict"] = audit_view["verdict"].fillna("—")
    audit_view["risk"] = audit_view["risk"].fillna("—")

    st.dataframe(
        audit_view,
        use_container_width=True,
        hide_index=True,
        column_config={
            "ts": st.column_config.TextColumn("Timestamp (UTC)"),
            "kind": st.column_config.TextColumn("Event Type"),
            "subject": st.column_config.TextColumn("Claim / Subject", width="large"),
            "verdict": st.column_config.TextColumn("Verdict"),
            "risk": st.column_config.TextColumn("Risk Level"),
        },
    )
    
# ---- Export
st.divider()
st.subheader("Export")
st.download_button(
    "📄 Download PDF audit report",
    data=build_report(events.to_dict("records"), runs),
    file_name="safetyrag_audit_report.pdf",
    mime="application/pdf",
)
