"""Generate company_product_alignment.pdf and one_page_work_report.pdf using ReportLab."""

from __future__ import annotations

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DOC_DIR = Path(__file__).resolve().parent


def build_alignment_pdf(out_path: Path) -> None:
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, rightMargin=42, leftMargin=42, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("T", parent=styles["Title"], fontSize=17, textColor=colors.HexColor("#1E3A8A"), spaceAfter=8)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12.5, textColor=colors.HexColor("#0F172A"), spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("B", parent=styles["BodyText"], fontSize=9.5, leading=13, spaceAfter=5)

    story = [
        Paragraph("CampusMind AI — Product-Market Fit & Alignment Report", title),
        Paragraph("Prepared for REDUCATE.AI & PLANTO.AI | Based on Verified Public Website Research", body),
        Spacer(1, 6),
        Paragraph("1. Verified Product Research Summary", h2),
        Paragraph(
            "<b>REDUCATE.AI (https://reducate.ai/):</b> Headquartered in Varanasi, India, Reducate.ai transforms K-12 schools, "
            "universities, and corporate institutions into AI-enabled smart campuses. Its verified ecosystem includes structured coding/AI "
            "curricula (CodingJr for schools, CodingPro/Pratham AI for B.Tech/BCA universities), localized AI tutors, virtual coding labs, "
            "agentic AI workflows, automated assessments, custom LMS dashboards, token-free localized AI systems keeping institutional data "
            "on local servers, and blockchain-backed certifications.",
            body,
        ),
        Paragraph(
            "<b>PLANTO.AI (https://planto.ai/):</b> An enterprise and edge-AI platform built around <b>PlantoOS</b>—an 'Agent Operating System' "
            "for autonomous/semi-autonomous operational agents across verticals (such as healthcare/Medhara, enterprise knowledge management, "
            "and industrial edge deployments). Notably, Planto.ai also partners with hardware leaders (e.g., HP) to establish on-device AI "
            "Centres of Excellence at universities and colleges.",
            body,
        ),
        Paragraph("2. Alignment with REDUCATE.AI", h2),
        Paragraph(
            "&bull; <b>Academic Document & Curriculum Intelligence:</b> CampusMind AI directly complements CodingPro/Pratham AI and Reducate's "
            "university LMS by turning 200+ page AICTE/university syllabi, exam rules, and lab manuals into an instant, page-cited Q&A assistant.<br/>"
            "&bull; <b>Token-Free Local AI Alignment:</b> Reducate emphasizes localized AI systems without per-token cloud costs. CampusMind AI "
            "demonstrates this exact architecture using Qwen3 1.7B (<4B) + Nomic Embed Text + ChromaDB running 100% locally.<br/>"
            "&bull; <b>Proposed Future Integration (Not Yet Built):</b> Expose CampusMind AI's retrieval and citation-verification endpoints as a "
            "widget inside Reducate's custom LMS and Pratham AI student portal, scoped per department/semester.",
            body,
        ),
        Paragraph("3. Alignment with PLANTO.AI", h2),
        Paragraph(
            "&bull; <b>On-Device Inference & Edge Sovereignty:</b> CampusMind AI proves that <4B open-weight models can run reliably on standard "
            "6 GB VRAM laptops/campus workstations with zero cloud API calls—aligning with Planto.ai's edge/on-device CoE initiatives.<br/>"
            "&bull; <b>Evidence-Backed & Traceable AI:</b> Enterprise and campus agents require auditability. CampusMind AI's programmatic citation "
            "verifier (confirming every [Page X] reference against original PDF text) and similarity-threshold refusal prevent silent hallucinations.<br/>"
            "&bull; <b>Proposed Future Integration (Not Yet Built):</b> Package CampusMind AI's RAG pipeline as a PlantoOS Knowledge Skill with "
            "role-based access control (RBAC) separating student-facing handbooks from faculty/admin-only policy documents.",
            body,
        ),
    ]
    doc.build(story)


def build_one_page_report(out_path: Path) -> None:
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, rightMargin=36, leftMargin=36, topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("T1", parent=styles["Title"], fontSize=15, textColor=colors.HexColor("#1E3A8A"), spaceAfter=4)
    h2 = ParagraphStyle("H21", parent=styles["Heading2"], fontSize=10.5, textColor=colors.HexColor("#0F172A"), spaceBefore=6, spaceAfter=2)
    body = ParagraphStyle("B1", parent=styles["BodyText"], fontSize=8.5, leading=11, spaceAfter=3)

    story = [
        Paragraph("One-Page Work Report — CampusMind AI", title),
        Paragraph(
            "<b>Project:</b> CampusMind AI (REDUCATE.AI | PLANTO.AI AI & Data Science Internship Assignment) &nbsp;|&nbsp; "
            "<b>Date:</b> 27 December 2026 &nbsp;|&nbsp; <b>Environment:</b> Windows 11, Ryzen 7 7735HS, 16 GB RAM, RTX 3050 6 GB",
            body,
        ),
        Paragraph("Tools & Stack Used", h2),
        Paragraph(
            "Python 3.12 (uv venv), Ollama (qwen3:1.7b <4B LLM & nomic-embed-text), PyMuPDF, ChromaDB, Streamlit, Plotly, Pandas, NumPy, psutil, OpenPyXL, ReportLab, pytest.",
            body,
        ),
        Paragraph("Architecture & Work Completed", h2),
        Paragraph(
            "&bull; <b>Modular RAG Core (`core/`):</b> Page-preserving PDF extraction, sentence-aware configurable chunking, SQLite-cached local embeddings, deduplicated ChromaDB storage, similarity-threshold retrieval, strict-prompt Qwen3 1.7B generation, and programmatic citation verification.<br/>"
            "&bull; <b>5-Page Streamlit SaaS UI (`app.py`, `ui/`):</b> Main Dashboard, Document Library, AI Knowledge Assistant, Evaluation Lab (Plotly), and System & Privacy.<br/>"
            "&bull; <b>Reproducible Evaluation (`evaluation/`):</b> 25 ground-truth questions (10 Easy, 10 Hard, 5 Unanswerable) on the official 218-page AICTE UG CSE Curriculum PDF, comparing Baseline (500 tok) vs. Experiment (800 tok) + 3-worst-failure analysis.<br/>"
            "&bull; <b>Research, Alignment & Pitch (`research/`, `documentation/`, `pitch/`):</b> 25 verified Indian private universities scored on a 100-point rubric (CSV/XLSX/PDF), live website alignment report for REDUCATE.AI & PLANTO.AI, 3-minute executive pitch script & storyboard.",
            body,
        ),
        Paragraph("Actual Time Spent & Challenges Resolved", h2),
        Paragraph(
            "&bull; <b>Recorded Development Session:</b> ~1.5 hours of focused end-to-end engineering, benchmarking, research, and QA.<br/>"
            "&bull; <b>Challenges & Fixes:</b> (1) Python 3.14 lacked prebuilt `chroma-hnswlib` wheels without MSVC Build Tools; resolved cleanly by provisioning Python 3.12 with `chromadb 1.5.9` prebuilt wheels. (2) Cold-start batch embedding of 32 chunks timed out at 60s on Ollama; resolved by reducing batch size to 8, raising timeout to 180s, and persisting each batch to SQLite cache immediately.",
            body,
        ),
        Paragraph("Key Learnings & Week-One Plan with REDUCATE.AI / PLANTO.AI", h2),
        Paragraph(
            "&bull; <b>Learned:</b> Small (<4B) local models achieve high reliability only when paired with strict similarity thresholds and programmatic citation verification rather than trusting raw LLM page claims.<br/>"
            "&bull; <b>Week 1 Plan:</b> (Day 1-2) Integrate CampusMind's retrieval/citation module with Reducate's LMS / PlantoOS skill interface; (Day 3-4) Add hybrid BM25 + dense retrieval for dense syllabus tables and RBAC document scoping; (Day 5) Pilot on a partner university handbook with automated regression tests.",
            body,
        ),
    ]
    doc.build(story)


def main() -> None:
    build_alignment_pdf(DOC_DIR / "company_product_alignment.pdf")
    build_one_page_report(DOC_DIR / "one_page_work_report.pdf")
    print("Generated company_product_alignment.pdf and one_page_work_report.pdf")


if __name__ == "__main__":
    main()
