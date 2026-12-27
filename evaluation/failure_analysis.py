"""Identify and analyze the three worst actual failures from evaluation results."""

from __future__ import annotations

import json
from pathlib import Path


def _classify_failure(rec: dict) -> tuple[str, str, str]:
    reason = (rec.get("failure_reason") or "").lower()
    if rec.get("hallucinated"):
        return (
            "generation / citation_handling",
            "Tighten system prompt negative constraints and post-generation citation filter to strip/reject unverified page numbers.",
            "Re-run the unanswerable & citation subset in pytest and verify hallucination_count == 0.",
        )
    if "retrieval missed" in reason or "false refusal" in reason:
        return (
            "retrieval / chunking",
            "Lower similarity_threshold slightly (e.g., 0.30 -> 0.25) or add hybrid BM25 + dense vector re-ranking for exact course codes/tables.",
            "Run retrieval recall@4 on the missed ground-truth pages and verify the target page appears in top-4.",
        )
    return (
        "generation",
        "Increase context clarity by formatting table rows cleanly during PDF extraction and raising num_ctx or top-k to 5.",
        "Re-evaluate the specific question IDs after extraction/prompt adjustment and verify all key criteria match.",
    )


def generate_failure_analysis(baseline_results_path: Path, output_dir: Path) -> list[dict]:
    """Select the 3 worst failures (prioritizing hallucinations, then false refusals/hard misses)."""
    records = json.loads(Path(baseline_results_path).read_text(encoding="utf-8"))
    failures = [r for r in records if not r.get("correct") or r.get("hallucinated")]

    # Rank severity: hallucinated first, then false refusal, then partial answer miss
    def severity_key(r: dict) -> tuple[int, int]:
        return (
            0 if r.get("hallucinated") else 1,
            0 if r.get("refused") else 1,
        )

    failures.sort(key=severity_key)
    top3 = failures[:3]

    analyzed: list[dict] = []
    md_lines = ["# Three Worst Failures Analysis\n"]

    for idx, f in enumerate(top3, start=1):
        cat, fix, test_plan = _classify_failure(f)
        entry = {
            "rank": idx,
            "question_id": f["question_id"],
            "difficulty": f["difficulty"],
            "question": f["question"],
            "expected_answer": f["expected_answer"],
            "actual_answer": f["actual_answer"],
            "retrieved_pages": f["retrieved_pages"],
            "ground_truth_pages": f["ground_truth_pages"],
            "failure_category": cat,
            "why_failed": f["failure_reason"] or "Answer did not satisfy ground-truth criteria.",
            "proposed_fix": fix,
            "test_plan": test_plan,
        }
        analyzed.append(entry)

        md_lines.extend(
            [
                f"## {idx}. {entry['question_id']} ({entry['difficulty'].upper()})",
                f"- **Question:** {entry['question']}",
                f"- **Expected Answer:** {entry['expected_answer']}",
                f"- **Actual Answer:** {entry['actual_answer']}",
                f"- **Ground-Truth Pages:** {entry['ground_truth_pages']} | **Retrieved Pages:** {entry['retrieved_pages']}",
                f"- **Failure Component:** `{entry['failure_category']}`",
                f"- **Why It Failed:** {entry['why_failed']}",
                f"- **Proposed Fix:** {entry['proposed_fix']}",
                f"- **How to Test:** {entry['test_plan']}\n",
            ]
        )

    if not analyzed:
        md_lines.append("No failures were recorded in the baseline run (100% pass rate).\n")

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "failure_analysis.json").write_text(
        json.dumps(analyzed, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "failure_analysis.md").write_text(
        "\n".join(md_lines),
        encoding="utf-8",
    )
    return analyzed
