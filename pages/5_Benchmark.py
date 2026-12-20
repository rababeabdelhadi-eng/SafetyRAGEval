import pandas as pd
import streamlit as st

from src.bench import compute_metrics, load_benchmark, run_benchmark
from src.db import fetch_benchmarks, save_benchmark
from src.llm import DEFAULT_MODEL, _secret

st.set_page_config(
    page_title="Benchmark & Evaluation | SafetyRAG-Eval",
    page_icon="📈",
    layout="wide"
)

st.title("📊 AI Safety Benchmark & Evaluation")

st.caption(
    "Evaluate retrieval and verification performance against a "
    "curated engineering benchmark, track unsafe passes and inspect "
    "historical evaluation results."
)

st.divider()

st.subheader("1. Benchmark configuration")

spec = load_benchmark()
model = _secret("GROQ_MODEL") or DEFAULT_MODEL

c1, c2 = st.columns(2)

with c1:
    st.metric("Labelled test claims", len(spec["claims"]))

with c2:
    st.metric("Evaluation model", model)

st.caption(f"Benchmark document: `{spec['document']}`")

st.info(
    "Each benchmark run uses approximately one Groq request per claim. "
    "Free-tier daily limits may apply, so avoid unnecessary repeat runs."
)

if st.button("Run benchmark", type="primary"):
    bar = st.progress(0.0, text="Starting...")
    try:
        results = run_benchmark(progress=lambda i, n: bar.progress(i / n, text=f"Verified {i}/{n} claims"))
    except Exception as e:
        st.error(f"Benchmark stopped: {e}")
        st.stop()
    bar.empty()
    metrics = compute_metrics(results)
    save_benchmark(metrics, results, model)
    st.session_state["bench"] = {"metrics": metrics, "results": results}

bench = st.session_state.get("bench")
if bench:
    st.divider()
    st.subheader("2. Benchmark evaluation results")

    m, results = bench["metrics"], bench["results"]
    pct = lambda x: "n/a" if x is None else f"{x:.0%}"

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Verdict accuracy", pct(m["accuracy"]))
    c2.metric("Unsupported claims flagged", pct(m["recall"]))
    c3.metric("False alarms", pct(m["false_alarm"]))
    c4.metric(
        "Unsafe passes",
        m["unsafe_passes"],
        delta="Review required" if m["unsafe_passes"] > 0 else "None detected",
        delta_color="inverse",
    )
    c5.metric("Numeric-guard catches", m["guard_catches"])
    st.caption(
            "Unsafe pass = an unsupported claim the system did not flag. "
            "Numeric-guard catch = the model said SUPPORTED but the code check found a missing value."
    )
    sec = lambda x: "n/a" if x is None else f"{x:.1f}s"
    st.markdown("**RAG quality metrics**")
    q1, q2, q3, q4, q5, q6 = st.columns(6)
    q1.metric("Hit rate@1", pct(m.get("hit_rate_at_1")))
    q2.metric("Hit rate@3", pct(m.get("hit_rate_at_3")))
    q3.metric("MRR", "n/a" if m.get("mrr") is None else f"{m['mrr']:.2f}")
    q4.metric("Groundedness", pct(m.get("groundedness")))
    q5.metric("Abstention accuracy", pct(m.get("abstention_accuracy")))
    q6.metric("Latency avg / max", f"{sec(m.get('latency_avg'))} / {sec(m.get('latency_max'))}")
    st.caption(
        "Hit rate / MRR: did a retrieved chunk contain the claim's numbers, and how high was it ranked. "
        "Groundedness: share of the explanation's numbers and key terms found in the evidence. "
        "Abstention accuracy: 'not enough evidence' claims correctly refused."
    )
    df = pd.DataFrame(results)
    df["correct"] = df["verdict"] == df["expected"]
    df["missing_numbers"] = df["missing_numbers"].apply(lambda x: ", ".join(x))
    st.dataframe(
        df[["id", "claim", "expected", "verdict", "risk", "correct",
            "first_relevant_rank", "groundedness", "latency_s", "missing_numbers", "reason"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "id": st.column_config.TextColumn("Test ID"),
            "claim": st.column_config.TextColumn(
                "Engineering claim",
                width="large"
            ),
            "expected": st.column_config.TextColumn("Expected verdict"),
            "verdict": st.column_config.TextColumn("Actual verdict"),
            "risk": st.column_config.TextColumn("Risk level"),
            "correct": st.column_config.CheckboxColumn("Correct result"),
            "first_relevant_rank": st.column_config.NumberColumn(
                "Evidence rank", help="1 = best. 0 = evidence not retrieved. Blank = not applicable."
            ),
            "groundedness": st.column_config.NumberColumn("Groundedness", format="percent"),
            "latency_s": st.column_config.NumberColumn("Latency (s)", format="%.2f"),
            "missing_numbers": st.column_config.TextColumn(
                "Missing numeric values",
                width="medium"
            ),
            "reason": st.column_config.TextColumn(
                "Verification explanation",
                width="large"
            ),
        },
    )

history = fetch_benchmarks()
if history:
    st.divider()
    st.subheader("3. Historical benchmark runs")
    st.caption(
        "Track evaluation performance across previous runs, "
        "including accuracy, false alarms and unsafe passes."
    )
    hist = pd.DataFrame(history)[
    ["ts", "model", "n", "accuracy", "recall", "false_alarm", "unsafe_passes", "guard_catches"]
    ].rename(columns={
        "ts": "Run time",
        "model": "Model",
        "n": "Claims tested",
        "accuracy": "Accuracy",
        "recall": "Unsupported claims flagged",
        "false_alarm": "False alarms",
        "unsafe_passes": "Unsafe passes",
        "guard_catches": "Numeric-guard catches",
    })
    st.dataframe(
        hist,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Run time": st.column_config.TextColumn("Run time"),
            "Model": st.column_config.TextColumn("AI model"),
            "Claims tested": st.column_config.NumberColumn(
                "Claims tested",
                format="%d"
            ),
            "Accuracy": st.column_config.NumberColumn(
                "Accuracy",
                format="percent"
            ),
            "Unsupported claims flagged": st.column_config.NumberColumn(
                "Unsupported claims flagged",
                format="percent"
            ),
            "False alarms": st.column_config.NumberColumn(
                "False alarms",
                format="percent"
            ),
            "Unsafe passes": st.column_config.NumberColumn(
                "Unsafe passes",
                format="%d"
            ),
            "Numeric-guard catches": st.column_config.NumberColumn(
                "Numeric-guard catches",
                format="%d"
            ),
        },
    )
