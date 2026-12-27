"""Run the 25-question evaluation pipeline for a specific chunking configuration."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

from core.config import AppConfig
from core.rag_pipeline import CampusMindPipeline
from evaluation.metrics import (
    QuestionEvalRecord,
    compute_aggregate_metrics,
    records_to_dicts,
    score_question_response,
)


def run_evaluation(
    run_name: str,
    chunk_size_tokens: int = 500,
    chunk_overlap_tokens: int = 100,
    top_k: int = 4,
    similarity_threshold: float = 0.30,
) -> tuple[list[QuestionEvalRecord], dict]:
    """Index the official AICTE PDF in an isolated collection and evaluate all 25 questions."""
    cfg = AppConfig()
    cfg.chunk_size_tokens = chunk_size_tokens
    cfg.chunk_overlap_tokens = chunk_overlap_tokens
    cfg.retrieval_top_k = top_k
    cfg.similarity_threshold = similarity_threshold
    cfg.chroma_collection_name = f"eval_{run_name}_{chunk_size_tokens}"
    cfg.ensure_directories()

    pipeline = CampusMindPipeline(config=cfg)
    # Reset isolated eval collection so chunking changes are cleanly measured
    pipeline.vector_store.reset_collection()

    sample_pdf = cfg.project_root / "documents" / "sample" / "AICTE_UG_CSE.pdf"
    if not sample_pdf.exists():
        raise FileNotFoundError(f"Official sample PDF not found at {sample_pdf}")

    print(f"[{run_name}] Indexing {sample_pdf.name} (chunk_size={chunk_size_tokens}, overlap={chunk_overlap_tokens})...")
    doc_rec = pipeline.ingest_pdf(
        sample_pdf,
        chunk_size_tokens=chunk_size_tokens,
        chunk_overlap_tokens=chunk_overlap_tokens,
        replace_existing=True,
    )
    print(f"[{run_name}] Indexed {doc_rec.chunk_count} chunks across {doc_rec.page_count} pages.")

    questions_path = cfg.project_root / "evaluation" / "questions.json"
    questions = json.loads(questions_path.read_text(encoding="utf-8"))

    records: list[QuestionEvalRecord] = []
    for idx, q_item in enumerate(questions, start=1):
        q_text = q_item["question"]
        print(f"[{run_name}] ({idx}/{len(questions)}) {q_item['question_id']} [{q_item['difficulty']}]: {q_text[:65]}...")

        resp = pipeline.answer_question(
            question=q_text,
            doc_id=doc_rec.doc_id,
            chat_history=None,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
        )

        retrieved_pages = [c.page_number for c in resp.retrieval.relevant_chunks]
        passages = [f"[P.{c.page_number} | sim={c.similarity:.3f}] {c.text[:300]}" for c in resp.retrieval.relevant_chunks]

        correct, cit_ok, hallucinated, fail_reason = score_question_response(
            q_item=q_item,
            actual_answer=resp.answer,
            refused=resp.refused,
            retrieved_pages=retrieved_pages,
            claimed_pages=resp.citation_report.claimed_pages,
            unverified_claimed_pages=resp.citation_report.unverified_claimed_pages,
        )

        records.append(
            QuestionEvalRecord(
                question_id=q_item["question_id"],
                difficulty=q_item["difficulty"],
                question=q_text,
                expected_answer=q_item["expected_answer"],
                actual_answer=resp.answer,
                answerable=bool(q_item["answerable"]),
                refused=resp.refused,
                retrieved_pages=retrieved_pages,
                ground_truth_pages=q_item.get("ground_truth_pages", []),
                generated_citations=resp.citation_report.claimed_pages,
                retrieved_passages=passages,
                response_time_seconds=round(resp.response_time_seconds, 3),
                generation_time_seconds=round(resp.generation_time_seconds, 3),
                memory_mb=round(resp.memory_mb, 2),
                correct=correct,
                citation_correct=cit_ok,
                hallucinated=hallucinated,
                failure_reason=fail_reason,
            )
        )

    metrics = compute_aggregate_metrics(records)
    metrics["config"] = {
        "run_name": run_name,
        "chunk_size_tokens": chunk_size_tokens,
        "chunk_overlap_tokens": chunk_overlap_tokens,
        "top_k": top_k,
        "similarity_threshold": similarity_threshold,
        "llm_model": cfg.llm_model,
        "embedding_model": cfg.embedding_model,
        "total_chunks": doc_rec.chunk_count,
    }

    results_dir = cfg.project_root / "evaluation" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / f"{run_name}_results.json").write_text(
        json.dumps(records_to_dicts(records), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (results_dir / f"{run_name}_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[{run_name}] Done. Accuracy={metrics['overall_accuracy_pct']}%, Citation={metrics['citation_accuracy_pct']}%, Hallucination={metrics['hallucination_rate_pct']}%")
    return records, metrics


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "baseline"
    c_size = int(sys.argv[2]) if len(sys.argv) > 2 else 500
    run_evaluation(run_name=name, chunk_size_tokens=c_size)
