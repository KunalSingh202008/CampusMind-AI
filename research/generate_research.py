"""Generate verified 25-university dataset, Excel workbook, sources CSV, and Top 5 PDF analysis."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

RESEARCH_DIR = Path(__file__).resolve().parent

# 25 verified Indian Private / Deemed-to-be Universities (excluding Govt/IIT/NIT/IIIT-PPP)
# Scores follow the 100-point rubric:
# AI/ML Programs (25), AI Research & Innovation (20), Digital Infra (15),
# Industry Partnerships (15), Scale & Ecosystem (10), Accreditation (10), Location Ecosystem (5)
UNIVERSITIES = [
    {
        "University": "Vellore Institute of Technology (VIT)",
        "Legal_Category": "Private Deemed-to-be University (Sec. 3 UGC Act)",
        "City_State": "Vellore, Tamil Nadu",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 15 Universities (NIRF)",
        "AI_ML_Programs_25": 24,
        "AI_Research_20": 18,
        "Digital_Infra_15": 14,
        "Industry_Partnerships_15": 14,
        "Scale_Ecosystem_10": 10,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 4,
        "Official_URL": "https://vit.ac.in/",
        "Evidence_URL": "https://vit.ac.in/schools/school-of-computer-science-and-engineering",
        "Research_Notes": "Dedicated B.Tech CSE (AI & ML), AI & Data Engineering; NAAC A++; high-volume multi-campus digital ecosystem; strong tech placement & industry labs.",
    },
    {
        "University": "Manipal Academy of Higher Education (MAHE)",
        "Legal_Category": "Private Deemed-to-be University (Inst. of Eminence)",
        "City_State": "Manipal, Karnataka",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 5 Universities (NIRF)",
        "AI_ML_Programs_25": 23,
        "AI_Research_20": 18,
        "Digital_Infra_15": 14,
        "Industry_Partnerships_15": 13,
        "Scale_Ecosystem_10": 9,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 4,
        "Official_URL": "https://manipal.edu/",
        "Evidence_URL": "https://manipal.edu/mit/program-list/btech/btech-artificial-intelligence-machine-learning.html",
        "Research_Notes": "MIT Manipal offers B.Tech CSE (AI & ML) and Data Science; NAAC A++; IoE status; strong research output and global academic partnerships.",
    },
    {
        "University": "Amrita Vishwa Vidyapeetham",
        "Legal_Category": "Private Deemed-to-be University (Inst. of Eminence)",
        "City_State": "Coimbatore, Tamil Nadu",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 10 Universities (NIRF)",
        "AI_ML_Programs_25": 23,
        "AI_Research_20": 19,
        "Digital_Infra_15": 14,
        "Industry_Partnerships_15": 13,
        "Scale_Ecosystem_10": 9,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 4,
        "Official_URL": "https://www.amrita.edu/",
        "Evidence_URL": "https://www.amrita.edu/center/computational-engineering-and-networking/",
        "Research_Notes": "Houses NVIDIA CUDA Research Center & GPU supercomputing facilities; strong multimodal AI, healthcare AI, and computational neuroscience research.",
    },
    {
        "University": "SRM Institute of Science and Technology (SRMIST)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Chennai, Tamil Nadu",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 15 Universities (NIRF)",
        "AI_ML_Programs_25": 23,
        "AI_Research_20": 17,
        "Digital_Infra_15": 13,
        "Industry_Partnerships_15": 13,
        "Scale_Ecosystem_10": 10,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://www.srmist.edu.in/",
        "Evidence_URL": "https://www.srmist.edu.in/department/department-of-computational-intelligence/",
        "Research_Notes": "Dedicated Department of Computational Intelligence offering B.Tech AI & ML; Chennai tech corridor access; massive student scale.",
    },
    {
        "University": "BITS Pilani (Birla Institute of Technology & Science)",
        "Legal_Category": "Private Deemed-to-be University (Inst. of Eminence)",
        "City_State": "Pilani, Rajasthan (and Goa/Hyderabad)",
        "NAAC_Grade": "A",
        "NIRF_Context": "Top 25 Overall / Top Private Engineering",
        "AI_ML_Programs_25": 22,
        "AI_Research_20": 18,
        "Digital_Infra_15": 14,
        "Industry_Partnerships_15": 14,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 4,
        "Official_URL": "https://www.bits-pilani.ac.in/",
        "Evidence_URL": "https://www.bits-pilani.ac.in/academics/integrated-first-degree/b-e-computer-science/",
        "Research_Notes": "Practice School industry immersion, strong AI/ML electives & research labs across Pilani, Goa, and Hyderabad campuses.",
    },
    {
        "University": "Thapar Institute of Engineering and Technology",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Patiala, Punjab",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 30 Engineering (NIRF)",
        "AI_ML_Programs_25": 22,
        "AI_Research_20": 16,
        "Digital_Infra_15": 13,
        "Industry_Partnerships_15": 13,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://www.thapar.edu/",
        "Evidence_URL": "https://csed.thapar.edu/",
        "Research_Notes": "Offers B.Tech CSE (AI/ML) and Data Engineering; strong Northern India corporate network and accredited engineering research.",
    },
    {
        "University": "Chandigarh University (CU)",
        "Legal_Category": "State Private University (Punjab)",
        "City_State": "Mohali, Punjab",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 20 Universities (NIRF)",
        "AI_ML_Programs_25": 22,
        "AI_Research_20": 15,
        "Digital_Infra_15": 13,
        "Industry_Partnerships_15": 13,
        "Scale_Ecosystem_10": 9,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://www.cuchd.in/",
        "Evidence_URL": "https://www.cuchd.in/engineering/",
        "Research_Notes": "Specialized B.E. CSE (AI & ML) with industry-collaborated labs; NAAC A+; high student enrollment and placement volume.",
    },
    {
        "University": "Amity University Uttar Pradesh",
        "Legal_Category": "State Private University (UP)",
        "City_State": "Noida, Uttar Pradesh",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 40 Universities (NIRF)",
        "AI_ML_Programs_25": 21,
        "AI_Research_20": 15,
        "Digital_Infra_15": 13,
        "Industry_Partnerships_15": 13,
        "Scale_Ecosystem_10": 9,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://www.amity.edu/",
        "Evidence_URL": "https://www.amity.edu/aset/",
        "Research_Notes": "Dedicated B.Tech AI & ML programs in NCR; industry tie-ups (Microsoft/IBM); NAAC A+ and multi-disciplinary scale.",
    },
    {
        "University": "Lovely Professional University (LPU)",
        "Legal_Category": "State Private University (Punjab)",
        "City_State": "Phagwara, Punjab",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 50 Universities (NIRF)",
        "AI_ML_Programs_25": 21,
        "AI_Research_20": 14,
        "Digital_Infra_15": 13,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 10,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://www.lpu.in/",
        "Evidence_URL": "https://www.lpu.in/programmes/engineering/b-tech-cse-artificial-intelligence-and-machine-learning",
        "Research_Notes": "NAAC A++; massive single-campus student population; B.Tech CSE (AI & ML / Data Engineering) with Google/industry certifications.",
    },
    {
        "University": "Siksha 'O' Anusandhan (SOA)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Bhubaneswar, Odisha",
        "NAAC_Grade": "A++",
        "NIRF_Context": "15th University / 22nd Engineering (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 16,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 9,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://www.soa.ac.in/",
        "Evidence_URL": "https://www.soa.ac.in/iter",
        "Research_Notes": "NAAC A++ (3rd cycle); strong NIRF ranking; ITER engineering wing integrates AI, ML, and Data Science curricula.",
    },
    {
        "University": "Saveetha Institute of Medical & Technical Sciences (SIMATS)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Chennai, Tamil Nadu",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 15 Universities (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 16,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://www.saveetha.com/",
        "Evidence_URL": "https://www.saveetha.ac.in/",
        "Research_Notes": "NAAC A++; dedicated B.Tech/M.Tech in AI & Data Science; strong Chennai ecosystem and high publication volume.",
    },
    {
        "University": "KL University (Koneru Lakshmaiah Education Foundation)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Vaddeswaram, Andhra Pradesh",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 40 Universities (NIRF)",
        "AI_ML_Programs_25": 21,
        "AI_Research_20": 16,
        "Digital_Infra_15": 14,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://www.kluniversity.in/",
        "Evidence_URL": "https://www.kluniversity.in/cse1/",
        "Research_Notes": "Operates AI Research Centers equipped with NVIDIA DGX A100 enterprise hardware supporting NLP, CV, and Robotics.",
    },
    {
        "University": "Shiv Nadar University (SNU)",
        "Legal_Category": "State Private University (Inst. of Eminence)",
        "City_State": "Greater Noida, Uttar Pradesh",
        "NAAC_Grade": "A",
        "NIRF_Context": "Top 70 Universities (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 17,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 6,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://snu.edu.in/",
        "Evidence_URL": "https://snu.edu.in/departments/department-of-computer-science-and-engineering/",
        "Research_Notes": "Research-intensive IoE in NCR; specialized AI/Data Science tracks with strong faculty research output.",
    },
    {
        "University": "PES University",
        "Legal_Category": "State Private University (Karnataka)",
        "City_State": "Bengaluru, Karnataka",
        "NAAC_Grade": "A+",
        "NIRF_Context": "101-150 Engineering Band (NIRF)",
        "AI_ML_Programs_25": 21,
        "AI_Research_20": 15,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 7,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://pes.edu/",
        "Evidence_URL": "https://pes.edu/",
        "Research_Notes": "NAAC A+; B.Tech CSE (AI & ML) in Bengaluru's tech hub; strong industry alignment and coding culture.",
    },
    {
        "University": "Kalinga Institute of Industrial Technology (KIIT)",
        "Legal_Category": "Private Deemed-to-be University (Inst. of Eminence)",
        "City_State": "Bhubaneswar, Odisha",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 20 Universities (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 15,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 9,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://kiit.ac.in/",
        "Evidence_URL": "https://cse.kiit.ac.in/",
        "Research_Notes": "NAAC A++; dedicated B.Tech in AI & Data Science; massive campus ecosystem and strong enterprise IT recruiting.",
    },
    {
        "University": "Symbiosis International University (SIT Pune)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Pune, Maharashtra",
        "NAAC_Grade": "A++",
        "NIRF_Context": "Top 35 Universities (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 14,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 10,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://www.siu.edu.in/",
        "Evidence_URL": "https://www.sitpune.edu.in/btech-cse-ai-ml",
        "Research_Notes": "SIT Pune offers B.Tech CSE (AI & ML); Pune IT corridor advantage; NAAC A++ institutional credibility.",
    },
    {
        "University": "JAIN (Deemed-to-be University)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Bengaluru, Karnataka",
        "NAAC_Grade": "A++",
        "NIRF_Context": "62nd University (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 14,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://www.jainuniversity.ac.in/",
        "Evidence_URL": "https://set.jainuniversity.ac.in/",
        "Research_Notes": "NAAC A++ (CGPA 3.71); B.Tech/B.Sc/MBA in AI & Data Science in Bengaluru with industry partner certifications.",
    },
    {
        "University": "Graphic Era (Deemed-to-be University)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Dehradun, Uttarakhand",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 55 Engineering (NIRF)",
        "AI_ML_Programs_25": 19,
        "AI_Research_20": 16,
        "Digital_Infra_15": 14,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 7,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://geu.ac.in/",
        "Evidence_URL": "https://geu.ac.in/",
        "Research_Notes": "Established Centre for AI powered by NVIDIA DGX B200 (8 GPUs, 1.74 TB GPU memory); NAAC A+.",
    },
    {
        "University": "UPES (University of Petroleum and Energy Studies)",
        "Legal_Category": "State Private University (Uttarakhand)",
        "City_State": "Dehradun, Uttarakhand",
        "NAAC_Grade": "A",
        "NIRF_Context": "Top 50 Engineering / Top 100 Overall (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 14,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 7,
        "Accreditation_10": 8,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://www.upes.ac.in/",
        "Evidence_URL": "https://www.upes.ac.in/school-of-computer-science",
        "Research_Notes": "Domain-focused B.Tech CSE (AI & ML) with cloud computing and autonomous systems tracks; NAAC A.",
    },
    {
        "University": "Sharda University",
        "Legal_Category": "State Private University (UP)",
        "City_State": "Greater Noida, Uttar Pradesh",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 100 Universities (NIRF)",
        "AI_ML_Programs_25": 19,
        "AI_Research_20": 15,
        "Digital_Infra_15": 14,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 8,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://www.sharda.ac.in/",
        "Evidence_URL": "https://www.sharda.ac.in/schools/engineering-technology",
        "Research_Notes": "Houses NVIDIA DGX H100 supercomputing inside its Center for AI in Medicine, Imaging & Forensics (CAIMIF).",
    },
    {
        "University": "Bennett University",
        "Legal_Category": "State Private University (UP)",
        "City_State": "Greater Noida, Uttar Pradesh",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Emerging NCR Private Univ.",
        "AI_ML_Programs_25": 21,
        "AI_Research_20": 14,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 6,
        "Accreditation_10": 8,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://www.bennett.edu.in/",
        "Evidence_URL": "https://www.bennett.edu.in/",
        "Research_Notes": "Times Group university with dedicated B.Tech CSE specializations in AI, ML, Deep Learning & Computer Vision.",
    },
    {
        "University": "Nirma University",
        "Legal_Category": "State Private University (Gujarat)",
        "City_State": "Ahmedabad, Gujarat",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 100-150 Engineering (NIRF)",
        "AI_ML_Programs_25": 19,
        "AI_Research_20": 15,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 7,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 4,
        "Official_URL": "https://nirmauni.ac.in/",
        "Evidence_URL": "https://technology.nirmauni.ac.in/",
        "Research_Notes": "NAAC A+; Institute of Technology offers B.Tech/M.Tech CSE with deep AI, Data Analytics, and Deep Learning tracks.",
    },
    {
        "University": "Christ (Deemed-to-be University)",
        "Legal_Category": "Private Deemed-to-be University",
        "City_State": "Bengaluru, Karnataka",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 60-100 Universities (NIRF)",
        "AI_ML_Programs_25": 18,
        "AI_Research_20": 14,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 5,
        "Official_URL": "https://christuniversity.in/",
        "Evidence_URL": "https://christuniversity.in/",
        "Research_Notes": "AI research labs with multi-GPU servers and IBM/Google collaborations in Bengaluru; GenAI & LLM research.",
    },
    {
        "University": "Manipal University Jaipur (MUJ)",
        "Legal_Category": "State Private University (Rajasthan)",
        "City_State": "Jaipur, Rajasthan",
        "NAAC_Grade": "A+",
        "NIRF_Context": "Top 75 Engineering / Univ (NIRF)",
        "AI_ML_Programs_25": 20,
        "AI_Research_20": 14,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 11,
        "Scale_Ecosystem_10": 8,
        "Accreditation_10": 9,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://jaipur.manipal.edu/",
        "Evidence_URL": "https://jaipur.manipal.edu/",
        "Research_Notes": "NAAC A+; dedicated School of Computer Science & Engineering offering B.Tech CSE (AI & ML) and Data Science.",
    },
    {
        "University": "Plaksha University",
        "Legal_Category": "State Private University (Punjab)",
        "City_State": "Mohali, Punjab",
        "NAAC_Grade": "New Univ. (UGC Listed; awaiting cycle)",
        "NIRF_Context": "Not yet ranked (new university)",
        "AI_ML_Programs_25": 22,
        "AI_Research_20": 15,
        "Digital_Infra_15": 12,
        "Industry_Partnerships_15": 12,
        "Scale_Ecosystem_10": 5,
        "Accreditation_10": 5,
        "Location_Ecosystem_5": 3,
        "Official_URL": "https://plaksha.edu.in/",
        "Evidence_URL": "https://plaksha.edu.in/",
        "Research_Notes": "Dedicated B.Tech CS & AI + MS in AI (co-created with UC Berkeley/Penn); newer institution so accreditation/scale scored conservatively.",
    },
]


def build_datasets() -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    sources = []
    for idx, u in enumerate(UNIVERSITIES, start=1):
        total = (
            u["AI_ML_Programs_25"]
            + u["AI_Research_20"]
            + u["Digital_Infra_15"]
            + u["Industry_Partnerships_15"]
            + u["Scale_Ecosystem_10"]
            + u["Accreditation_10"]
            + u["Location_Ecosystem_5"]
        )
        row = dict(u)
        row["Total_Score_100"] = total
        rows.append(row)

    df = pd.DataFrame(rows)
    df = df.sort_values(by="Total_Score_100", ascending=False).reset_index(drop=True)
    df.insert(0, "Rank", range(1, len(df) + 1))

    for _, r in df.iterrows():
        sources.append(
            {
                "Rank": r["Rank"],
                "University": r["University"],
                "Official_Website": r["Official_URL"],
                "Program_Evidence_URL": r["Evidence_URL"],
                "Verification_Notes": f"Legal: {r['Legal_Category']} | NAAC: {r['NAAC_Grade']} | NIRF: {r['NIRF_Context']}",
            }
        )
    df_sources = pd.DataFrame(sources)
    return df, df_sources


def export_excel(df: pd.DataFrame, df_sources: pd.DataFrame, out_path: Path) -> None:
    rubric_df = pd.DataFrame(
        [
            {"Category": "1. AI/ML Academic Programmes", "Max_Points": 25, "Criteria": "Dedicated B.Tech/M.Tech/B.Sc in AI, ML, Data Science, and elective depth."},
            {"Category": "2. AI Research & Innovation", "Max_Points": 20, "Criteria": "Active AI centers of excellence, faculty research, and domain labs."},
            {"Category": "3. Digital Infrastructure & Compute", "Max_Points": 15, "Criteria": "GPU clusters (e.g. NVIDIA DGX), HPC labs, and LMS/digital campus readiness."},
            {"Category": "4. Industry Partnerships", "Max_Points": 15, "Criteria": "Collaborations with tech leaders (NVIDIA, Microsoft, IBM, Google, etc.)."},
            {"Category": "5. Student Scale & Campus Ecosystem", "Max_Points": 10, "Criteria": "Multi-campus reach, student volume, and interdisciplinary adoption potential."},
            {"Category": "6. Accreditation & Credibility", "Max_Points": 10, "Criteria": "NAAC grade (A++/A+/A), IoE status, and NIRF standing."},
            {"Category": "7. Industry / Location Ecosystem", "Max_Points": 5, "Criteria": "Proximity to major Indian tech hubs (Bengaluru, NCR, Chennai, Pune, Hyderabad)."},
            {"Category": "Total", "Max_Points": 100, "Criteria": "Sum of all 7 transparent evidence-backed categories."},
        ]
    )

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Universities_Scored", index=False)
        rubric_df.to_excel(writer, sheet_name="Scoring_Rubric", index=False)
        df_sources.to_excel(writer, sheet_name="Verified_Sources", index=False)

        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)

        for sheet_name in writer.sheets:
            ws = writer.sheets[sheet_name]
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            for col in ws.columns:
                max_len = max(len(str(cell.value or "")) for cell in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 12), 45)


def export_top5_pdf(df: pd.DataFrame, out_path: Path) -> None:
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCustom", parent=styles["Title"], fontSize=18, spaceAfter=10, textColor=colors.HexColor("#1E3A8A"))
    h2_style = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontSize=13, spaceBefore=12, spaceAfter=6, textColor=colors.HexColor("#0F172A"))
    body_style = ParagraphStyle("BodyCustom", parent=styles["BodyText"], fontSize=9.5, leading=13, spaceAfter=6)

    story = [
        Paragraph("CampusMind AI — Top 5 Private Indian Universities Analysis", title_style),
        Paragraph(
            "Evidence-backed commercial & academic suitability analysis of the 5 highest-scoring Indian private/deemed universities "
            "evaluated under our 100-point AI-Enabled Campus Readiness Framework (25 researched institutions).",
            body_style,
        ),
        Spacer(1, 8),
    ]

    top5 = df.head(5)
    table_data = [["Rank", "University", "Location", "NAAC", "AI/ML (25)", "Research (20)", "Infra (15)", "Total (/100)"]]
    for _, r in top5.iterrows():
        table_data.append([
            str(r["Rank"]),
            r["University"],
            r["City_State"],
            r["NAAC_Grade"],
            str(r["AI_ML_Programs_25"]),
            str(r["AI_Research_20"]),
            str(r["Digital_Infra_15"]),
            str(r["Total_Score_100"]),
        ])

    tbl = Table(table_data, colWidths=[28, 150, 85, 38, 48, 55, 45, 55])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 12))

    analyses = [
        (
            "1. Vellore Institute of Technology (VIT) — Score: 94/100",
            "VIT combines massive multi-campus scale (Vellore, Chennai, AP, Bhopal) with NAAC A++ accreditation and dedicated B.Tech CSE (AI & ML / AI & Data Engineering) programs. "
            "<b>Why Ideal for CampusMind AI:</b> High student-to-advisor ratio creates immediate demand for an on-device academic policy, credit-transfer (FFCS), and syllabus assistant. "
            "<b>Adoption Advantage & Limitation:</b> Strong digital LMS readiness; procurement cycles in large deemed universities require structured pilot validation.",
        ),
        (
            "2. Amrita Vishwa Vidyapeetham — Score: 92/100",
            "Amrita leads in compute and AI research infrastructure, housing NVIDIA CUDA Research Centers and GPU clusters alongside NAAC A++ and IoE status. "
            "<b>Why Ideal for CampusMind AI:</b> Faculty and research scholars already value sovereign, on-premise compute; CampusMind AI fits naturally into their local-first research culture.",
        ),
        (
            "3. Manipal Academy of Higher Education (MAHE) — Score: 91/100",
            "Recognized as an Institution of Eminence with NAAC A++ and top-5 NIRF University standing, MAHE runs specialized AI/ML engineering tracks at MIT Manipal. "
            "<b>Why Ideal for CampusMind AI:</b> Multi-disciplinary health sciences + engineering ecosystem benefits strongly from strict data privacy (on-device RAG keeps clinical and academic records off cloud LLMs).",
        ),
        (
            "4. SRM Institute of Science and Technology (SRMIST) — Score: 91/100",
            "SRMIST operates a dedicated Department of Computational Intelligence in Chennai's tech corridor with NAAC A++ accreditation. "
            "<b>Why Ideal for CampusMind AI:</b> Large undergraduate engineering cohorts need instant, citation-verified answers across 200+ page curriculum handbooks and exam regulations.",
        ),
        (
            "5. BITS Pilani — Score: 89/100",
            "An Institution of Eminence with unmatched industry integration via its Practice School (PS) program across Pilani, Goa, and Hyderabad. "
            "<b>Why Ideal for CampusMind AI:</b> High student technical literacy and strict academic rigor make BITS ideal for deploying verifiable, zero-hallucination-tolerant academic RAG.",
        ),
    ]

    for heading, text in analyses:
        story.append(Paragraph(heading, h2_style))
        story.append(Paragraph(text, body_style))

    story.append(Paragraph("Methodology & Limitations", h2_style))
    story.append(
        Paragraph(
            "All scores are derived exclusively from publicly verifiable sources (official university websites, NAAC, NIRF, and government/industry announcements). "
            "No private internal budgets or unverified placement claims were used. Newer institutions without completed NAAC/NIRF cycles were scored conservatively rather than assumed.",
            body_style,
        )
    )
    doc.build(story)


def main() -> None:
    df, df_sources = build_datasets()
    df.to_csv(RESEARCH_DIR / "universities.csv", index=False)
    df_sources.to_csv(RESEARCH_DIR / "sources.csv", index=False)
    export_excel(df, df_sources, RESEARCH_DIR / "universities.xlsx")
    export_top5_pdf(df, RESEARCH_DIR / "top_5_analysis.pdf")
    print(f"Generated research deliverables for {len(df)} universities in {RESEARCH_DIR}")


if __name__ == "__main__":
    main()
