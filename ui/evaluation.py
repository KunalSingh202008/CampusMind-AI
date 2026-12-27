"""Evaluation Lab page displaying real measured RAG benchmarks and failure analysis."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.rag_pipeline import CampusMindPipeline


def _load_json(path: Path) -> dict | list | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def render_evaluation(pipeline: CampusMindPipeline) -> None:
    """Render Page 4: Evaluation Lab."""
    st.header("Evaluation Lab")
    st.caption(
        "Reproducible 25-question benchmark (10 Easy, 10 Hard, 5 Unanswerable) — Baseline (500 tokens) vs. Experiment (800 tokens)."
    )

    results_dir = pipeline.config.project_root / "evaluation" / "results"
    comparison = _load_json(results_dir / "comparison.json")
    baseline_raw = _load_json(results_dir / "baseline_results.json")
    experiment_raw = _load_json(results_dir / "experiment_results.json")
    failures = _load_json(results_dir / "failure_analysis.json")

    if not comparison or not baseline_raw:
        st.info(
            "No measured evaluation results found yet in `evaluation/results/`.\n\n"
            "Run the reproducible evaluation pipeline from the terminal:\n"
            "```bash\npython -m evaluation.compare\n```"
        )
        return

    b = comparison["baseline"]
    e = comparison.get("experiment")

    # Top KPI cards (Baseline)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Overall Accuracy", f"{b['overall_accuracy_pct']:.1f}%")
    c2.metric("Easy Accuracy", f"{b['easy_accuracy_pct']:.1f}%")
    c3.metric("Hard Accuracy", f"{b['hard_accuracy_pct']:.1f}%")
    c4.metric("Refusal Accuracy", f"{b['unanswerable_refusal_accuracy_pct']:.1f}%")
    c5.metric("Hallucination Rate", f"{b['hallucination_rate_pct']:.1f}%")

    c6, c7, c8, c9 = st.columns(4)
    c6.metric("Citation Accuracy", f"{b['citation_accuracy_pct']:.1f}%")
    c7.metric("Mean Response Time", f"{b['avg_response_time_s']:.2f}s")
    c8.metric("Mean RAM", f"{b['avg_memory_mb']:.1f} MB")
    c9.metric("Peak RAM", f"{b['peak_memory_mb']:.1f} MB")

    st.divider()
    st.subheader("Before-and-After Experiment Comparison (Chunk Size 500 vs. 800)")

    comp_rows = [
        {
            "Metric": "Overall Accuracy (%)",
            "Baseline (500 tok)": b["overall_accuracy_pct"],
            "Experiment (800 tok)": e["overall_accuracy_pct"] if e else None,
        },
        {
            "Metric": "Easy Accuracy (%)",
            "Baseline (500 tok)": b["easy_accuracy_pct"],
            "Experiment (800 tok)": e["easy_accuracy_pct"] if e else None,
        },
        {
            "Metric": "Hard Accuracy (%)",
            "Baseline (500 tok)": b["hard_accuracy_pct"],
            "Experiment (800 tok)": e["hard_accuracy_pct"] if e else None,
        },
        {
            "Metric": "Unanswerable Refusal (%)",
            "Baseline (500 tok)": b["unanswerable_refusal_accuracy_pct"],
            "Experiment (800 tok)": e["unanswerable_refusal_accuracy_pct"] if e else None,
        },
        {
            "Metric": "Citation Accuracy (%)",
            "Baseline (500 tok)": b["citation_accuracy_pct"],
            "Experiment (800 tok)": e["citation_accuracy_pct"] if e else None,
        },
        {
            "Metric": "Hallucination Rate (%)",
            "Baseline (500 tok)": b["hallucination_rate_pct"],
            "Experiment (800 tok)": e["hallucination_rate_pct"] if e else None,
        },
        {
            "Metric": "Avg Response Time (s)",
            "Baseline (500 tok)": b["avg_response_time_s"],
            "Experiment (800 tok)": e["avg_response_time_s"] if e else None,
        },
        {
            "Metric": "Peak RAM (MB)",
            "Baseline (500 tok)": b["peak_memory_mb"],
            "Experiment (800 tok)": e["peak_memory_mb"] if e else None,
        },
    ]
    df_comp = pd.DataFrame(comp_rows)
    st.dataframe(df_comp, use_container_width=True, hide_index=True)

    # Plotly bar chart for accuracy metrics
    acc_metrics = [
        "Overall Accuracy (%)",
        "Easy Accuracy (%)",
        "Hard Accuracy (%)",
        "Unanswerable Refusal (%)",
        "Citation Accuracy (%)",
    ]
    df_acc = df_comp[df_comp["Metric"].isin(acc_metrics)].melt(
        id_vars="Metric", var_name="Configuration", value_name="Score (%)"
    )
    fig = px.bar(
        df_acc,
        x="Metric",
        y="Score (%)",
        color="Configuration",
        barmode="group",
        title="Accuracy & Citation Comparison: Baseline (500) vs. Experiment (800)",
        range_y=[0, 105],
    )
    fig.update_layout(template="plotly_dark", legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)

    # Latency distribution
    if isinstance(baseline_raw, list) and baseline_raw:
        df_b = pd.DataFrame(baseline_raw)
        fig_lat = px.box(
            df_b,
            x="difficulty",
            y="response_time_seconds",
            color="difficulty",
            title="Baseline Response Latency by Question Difficulty (seconds)",
        )
        fig_lat.update_layout(template="plotly_dark", showlegend=False)
        st.plotly_chart(fig_lat, use_container_width=True)

    # Failure analysis
    if failures and isinstance(failures, list):
        st.divider()
        st.subheader("Three Worst Failures Analysis")
        for idx, item in enumerate(failures[:3], start=1):
            with st.expander(f"Failure {idx}: {item.get('question', '')}", expanded=(idx == 1)):
                st.markdown(f"**Question ID:** `{item.get('question_id')}` ({item.get('difficulty', '').upper()})")
                st.markdown(f"**Root Cause Category:** `{item.get('failure_category', '')}`")
                st.markdown(f"**Expected Answer:** {item.get('expected_answer', '')}")
                st.markdown(f"**Actual Answer:** {item.get('actual_answer', '')}")
                st.markdown(f"**Why It Failed:** {item.get('why_failed', '')}")
                st.markdown(f"**Proposed Fix:** {item.get('proposed_fix', '')}")
                st.markdown(f"**Verification Plan:** {item.get('test_plan', '')}")
