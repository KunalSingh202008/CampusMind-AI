"""Evaluation scoring and aggregate metric calculations for CampusMind AI."""

from __future__ import annotations

import statistics
from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class QuestionEvalRecord:
    """Measured outcome for a single evaluation question."""

    question_id: str
    difficulty: str
    question: str
    expected_answer: str
    actual_answer: str
    answerable: bool
    refused: bool
    retrieved_pages: list[int]
    ground_truth_pages: list[int]
    generated_citations: list[int]
    retrieved_passages: list[str]
    response_time_seconds: float
    generation_time_seconds: float
    memory_mb: float
    correct: bool
    citation_correct: bool
    hallucinated: bool
    failure_reason: str = ""
    manual_override: bool | None = None


def score_question_response(
    q_item: dict[str, Any],
    actual_answer: str,
    refused: bool,
    retrieved_pages: list[int],
    claimed_pages: list[int],
    unverified_claimed_pages: list[int],
) -> tuple[bool, bool, bool, str]:
    """
    Score correctness, citation correctness, and hallucination deterministically.

    Returns (correct, citation_correct, hallucinated, failure_reason).
    """
    answerable = bool(q_item["answerable"])
    criteria: list[str] = q_item.get("evaluation_criteria", [])
    gt_pages: list[int] = q_item.get("ground_truth_pages", [])
    ans_lower = actual_answer.lower()

    if not answerable:
        # Unanswerable: success requires explicit refusal and zero hallucinated page claims
        if refused and not unverified_claimed_pages:
            return True, True, False, ""
        if not refused:
            return (
                False,
                False,
                True,
                "Failed to refuse unanswerable question; model generated an unsupported answer.",
            )
        return (
            False,
            False,
            True,
            f"Refused but cited unverified pages: {unverified_claimed_pages}.",
        )

    # Answerable question
    if refused:
        return (
            False,
            False,
            False,
            "False refusal on an answerable question (retrieval missed or threshold too high).",
        )

    # Check criteria match (supports single strings or synonym lists)
    matched = 0
    missing_kws: list[str] = []
    for crit in criteria:
        variants = crit if isinstance(crit, list) else [crit]
        if any(v.lower() in ans_lower for v in variants):
            matched += 1
        else:
            missing_kws.append(variants[0])
    required_hits = max(1, (len(criteria) + 1) // 2) if len(criteria) > 2 else len(criteria)
    answer_ok = matched >= required_hits

    # Citation correctness: at least one ground-truth page retrieved (allow +-1 page for boundary tables)
    # and no unverified/hallucinated page numbers claimed by the LLM.
    gt_hit = any(
        any(abs(rp - gp) <= 1 for rp in retrieved_pages)
        for gp in gt_pages
    )
    citation_ok = gt_hit and len(unverified_claimed_pages) == 0

    hallucinated = len(unverified_claimed_pages) > 0

    reasons: list[str] = []
    if not answer_ok:
        reasons.append(f"Missing key facts {missing_kws} ({matched}/{len(criteria)} matched)")
    if not gt_hit:
        reasons.append(f"Retrieval missed ground-truth pages {gt_pages}; got {retrieved_pages}")
    if unverified_claimed_pages:
        reasons.append(f"Hallucinated page citations {unverified_claimed_pages}")

    return answer_ok, citation_ok, hallucinated, "; ".join(reasons)


def compute_aggregate_metrics(records: list[QuestionEvalRecord]) -> dict[str, Any]:
    """Compute all required accuracy, citation, latency, RAM, and hallucination metrics."""
    total = len(records)
    if total == 0:
        return {}

    def effective_correct(r: QuestionEvalRecord) -> bool:
        return r.manual_override if r.manual_override is not None else r.correct

    correct_count = sum(1 for r in records if effective_correct(r))
    easy_recs = [r for r in records if r.difficulty == "easy"]
    hard_recs = [r for r in records if r.difficulty == "hard"]
    unans_recs = [r for r in records if r.difficulty == "unanswerable"]
    ans_recs = [r for r in records if r.answerable]

    times = [r.response_time_seconds for r in records]
    mems = [r.memory_mb for r in records]

    return {
        "total_questions": total,
        "correct_count": correct_count,
        "overall_accuracy_pct": round((correct_count / total) * 100, 2),
        "easy_accuracy_pct": round(
            (sum(1 for r in easy_recs if effective_correct(r)) / max(1, len(easy_recs))) * 100, 2
        ),
        "hard_accuracy_pct": round(
            (sum(1 for r in hard_recs if effective_correct(r)) / max(1, len(hard_recs))) * 100, 2
        ),
        "unanswerable_refusal_accuracy_pct": round(
            (sum(1 for r in unans_recs if effective_correct(r)) / max(1, len(unans_recs))) * 100, 2
        ),
        "citation_accuracy_pct": round(
            (sum(1 for r in ans_recs if r.citation_correct) / max(1, len(ans_recs))) * 100, 2
        ),
        "hallucination_count": sum(1 for r in records if r.hallucinated),
        "hallucination_rate_pct": round(
            (sum(1 for r in records if r.hallucinated) / total) * 100, 2
        ),
        "avg_response_time_s": round(statistics.mean(times), 3),
        "median_response_time_s": round(statistics.median(times), 3),
        "avg_memory_mb": round(statistics.mean(mems), 2),
        "peak_memory_mb": round(max(mems), 2),
    }


def records_to_dicts(records: list[QuestionEvalRecord]) -> list[dict[str, Any]]:
    return [asdict(r) for r in records]
