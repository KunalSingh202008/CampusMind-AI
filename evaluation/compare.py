"""Run Baseline (500 tokens) vs. Experiment (800 tokens) comparison."""

from __future__ import annotations

import json
import pandas as pd

from core.config import get_config
from evaluation.evaluate import run_evaluation
from evaluation.failure_analysis import generate_failure_analysis


def run_comparison() -> dict:
    """Execute both Baseline and Experiment on identical 25 questions and save comparison."""
    cfg = get_config()
    results_dir = cfg.project_root / "evaluation" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    baseline_records, baseline_metrics = run_evaluation(
        run_name="baseline",
        chunk_size_tokens=500,
        chunk_overlap_tokens=100,
        top_k=4,
    )
    experiment_records, experiment_metrics = run_evaluation(
        run_name="experiment",
        chunk_size_tokens=800,
        chunk_overlap_tokens=100,
        top_k=4,
    )

    comparison = {
        "baseline": baseline_metrics,
        "experiment": experiment_metrics,
        "delta": {
            "overall_accuracy_pct": round(
                experiment_metrics["overall_accuracy_pct"] - baseline_metrics["overall_accuracy_pct"], 2
            ),
            "citation_accuracy_pct": round(
                experiment_metrics["citation_accuracy_pct"] - baseline_metrics["citation_accuracy_pct"], 2
            ),
            "hallucination_rate_pct": round(
                experiment_metrics["hallucination_rate_pct"] - baseline_metrics["hallucination_rate_pct"], 2
            ),
            "avg_response_time_s": round(
                experiment_metrics["avg_response_time_s"] - baseline_metrics["avg_response_time_s"], 3
            ),
            "peak_memory_mb": round(
                experiment_metrics["peak_memory_mb"] - baseline_metrics["peak_memory_mb"], 2
            ),
        },
    }

    (results_dir / "comparison.json").write_text(
        json.dumps(comparison, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    rows = [
        {
            "Metric": "Overall Accuracy (%)",
            "Baseline (500)": baseline_metrics["overall_accuracy_pct"],
            "Experiment (800)": experiment_metrics["overall_accuracy_pct"],
            "Delta": comparison["delta"]["overall_accuracy_pct"],
        },
        {
            "Metric": "Easy Accuracy (%)",
            "Baseline (500)": baseline_metrics["easy_accuracy_pct"],
            "Experiment (800)": experiment_metrics["easy_accuracy_pct"],
            "Delta": round(experiment_metrics["easy_accuracy_pct"] - baseline_metrics["easy_accuracy_pct"], 2),
        },
        {
            "Metric": "Hard Accuracy (%)",
            "Baseline (500)": baseline_metrics["hard_accuracy_pct"],
            "Experiment (800)": experiment_metrics["hard_accuracy_pct"],
            "Delta": round(experiment_metrics["hard_accuracy_pct"] - baseline_metrics["hard_accuracy_pct"], 2),
        },
        {
            "Metric": "Unanswerable Refusal (%)",
            "Baseline (500)": baseline_metrics["unanswerable_refusal_accuracy_pct"],
            "Experiment (800)": experiment_metrics["unanswerable_refusal_accuracy_pct"],
            "Delta": round(
                experiment_metrics["unanswerable_refusal_accuracy_pct"]
                - baseline_metrics["unanswerable_refusal_accuracy_pct"],
                2,
            ),
        },
        {
            "Metric": "Citation Accuracy (%)",
            "Baseline (500)": baseline_metrics["citation_accuracy_pct"],
            "Experiment (800)": experiment_metrics["citation_accuracy_pct"],
            "Delta": comparison["delta"]["citation_accuracy_pct"],
        },
        {
            "Metric": "Hallucination Rate (%)",
            "Baseline (500)": baseline_metrics["hallucination_rate_pct"],
            "Experiment (800)": experiment_metrics["hallucination_rate_pct"],
            "Delta": comparison["delta"]["hallucination_rate_pct"],
        },
        {
            "Metric": "Avg Response Time (s)",
            "Baseline (500)": baseline_metrics["avg_response_time_s"],
            "Experiment (800)": experiment_metrics["avg_response_time_s"],
            "Delta": comparison["delta"]["avg_response_time_s"],
        },
        {
            "Metric": "Peak RAM (MB)",
            "Baseline (500)": baseline_metrics["peak_memory_mb"],
            "Experiment (800)": experiment_metrics["peak_memory_mb"],
            "Delta": comparison["delta"]["peak_memory_mb"],
        },
    ]
    pd.DataFrame(rows).to_csv(results_dir / "comparison_table.csv", index=False)

    # Generate 3 worst failures report from baseline
    generate_failure_analysis(results_dir / "baseline_results.json", results_dir)
    return comparison


if __name__ == "__main__":
    run_comparison()
