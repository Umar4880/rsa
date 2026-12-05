"""Tests for template resolution, Typst PDF export, DOCX export, and automated audits."""

import json
from pathlib import Path

import docx
import pymupdf
import pytest

from tools.export_docs import export_program_docs, resolve_template


def _sample_cv_data(slug: str = "erasmus-mundus-ediss", style: str = "europass") -> dict:
    return {
        "schema_version": "1.0",
        "program_slug": slug,
        "style": style,
        "page_limit": 2,
        "personal": {
            "full_name": "Amina Noor",
            "headline": "Computer Science Graduate | Distributed Systems & ML",
            "email": "amina.noor@example.edu",
            "phone": "+92-300-0000000",
            "location": "Islamabad, Pakistan",
            "nationality": "Pakistani",
            "github": "github.com/amina-noor",
            "orcid": "0000-0002-1825-0097",
        },
        "summary": (
            "Computer science graduate specializing in distributed machine learning systems, "
            "edge inference optimization, and reproducible software engineering."
        ),
        "education": [
            {
                "degree": "B.Sc. in Computer Science",
                "institution": "National University of Sciences and Technology (NUST)",
                "location": "Islamabad, Pakistan",
                "start_date": "2021-09",
                "end_date": "2025-06",
                "gpa": "3.84 / 4.00 (Bavarian 1.24)",
                "thesis": "Federated Distillation for Resource-Constrained Edge Clusters",
                "highlights": [
                    "Completed 136 credit hours (~240 ECTS equivalent) with Dean's Honor List in 6 semesters."
                ],
            }
        ],
        "research_experience": [
            {
                "role": "Undergraduate Research Assistant",
                "institution": "Systems & Edge Intelligence Lab, NUST",
                "lab": "SEIL",
                "supervisor": "Dr. Tariq Mahmood",
                "location": "Islamabad",
                "start_date": "2024-02",
                "end_date": "2025-05",
                "bullets": [
                    "Designed asynchronous gradient compression reducing WAN traffic by 41% across 8 Raspberry Pi nodes.",
                    "Authored reproducible PyTorch benchmark suite and telemetry pipeline.",
                ],
            }
        ],
        "work_experience": [
            {
                "role": "Software Engineering Intern",
                "organization": "CloudMesh Analytics",
                "location": "Remote",
                "start_date": "2023-06",
                "end_date": "2023-09",
                "bullets": [
                    "Built Python FastAPI telemetry ingestion service handling 1,200 events/sec with PostgreSQL.",
                ],
            }
        ],
        "publications": [
            {
                "citation": "Noor, A., & Mahmood, T. Bandwidth-Aware Federated Distillation on Heterogeneous Edge Nodes. Under Review, IEEE IoT Journal.",
                "year": 2025,
                "status": "under_review",
            }
        ],
        "projects": [
            {
                "name": "TinySched: Deterministic Edge Task Scheduler",
                "context": "Senior Capstone",
                "date": "2024-09 - 2025-05",
                "bullets": [
                    "Implemented container-aware energy scheduler in Python and Rust achieving 19% lower tail latency.",
                ],
            }
        ],
        "skills": [
            {"category": "Languages", "items": ["Python", "C++", "Rust", "SQL"]},
            {"category": "ML & Systems", "items": ["PyTorch", "ONNX", "Docker", "Linux", "Git"]},
        ],
        "languages": [
            {"language": "English", "cefr_level": "C1", "certificate": "IELTS", "score": "7.5"},
            {"language": "Urdu", "cefr_level": "C2"},
        ],
        "honors_awards": [
            {
                "title": "Rector's Gold Medal Nominee",
                "issuer": "NUST SEECS",
                "date": "2025-06",
                "details": "Top 2% of graduating cohort.",
            }
        ],
    }


@pytest.mark.parametrize("style", ["europass", "academic_research", "tabular"])
def test_export_cv_typst_styles_and_audits(tmp_path: Path, style: str):
    ws = tmp_path / "workspace"
    slug = "erasmus-mundus-ediss"
    prog_dir = ws / "programs" / slug
    prog_dir.mkdir(parents=True)
    (prog_dir / "cv_data.json").write_text(
        json.dumps(_sample_cv_data(slug=slug, style=style), indent=2),
        encoding="utf-8",
    )

    report = export_program_docs(slug, doc="cv", workspace_dir=ws)
    assert report["exported_count"] == 1
    res = report["results"][0]
    assert res["passed"] is True, f"Audit failed for {style}: {res}"
    pdf_path = Path(res["output"])
    assert pdf_path.exists()
    with pymupdf.open(pdf_path) as pdf:
        assert 1 <= pdf.page_count <= 2


def test_export_essay_and_lor_docx(tmp_path: Path):
    ws = tmp_path / "workspace"
    slug = "erasmus-mundus-ediss"
    prog_dir = ws / "programs" / slug
    prog_dir.mkdir(parents=True)

    (prog_dir / "sop.md").write_text(
        "# Statement of Purpose — EDISS\n\n"
        "## Motivation & Technical Foundation\n\n"
        "During my undergraduate thesis at NUST, I investigated federated distillation on edge clusters.\n\n"
        "## Mobility & Program Alignment\n\n"
        "EDISS bridges software engineering at Abo Akademi with machine learning systems in partner universities.\n",
        encoding="utf-8",
    )
    (prog_dir / "lor_brief.md").write_text(
        "# LOR Draft\n\n"
        "- **Recommender Name:** Dr. Tariq Mahmood\n"
        "- **Recommender Title:** Associate Professor\n"
        "- **Institution:** NUST\n"
        "- **Applicant Name:** Amina Noor\n"
        "- **Program Name:** EDISS Erasmus Mundus\n\n"
        "I am pleased to strongly recommend Amina Noor for admission to the EDISS programme.\n\n"
        "As her thesis advisor, I observed her technical independence across two semesters of systems experimentation.\n",
        encoding="utf-8",
    )

    report = export_program_docs(slug, doc="all", workspace_dir=ws)
    assert report["exported_count"] == 2
    assert report["all_passed"] is True

    lor_docx = prog_dir / "final_exports" / f"{slug}_lor_draft.docx"
    assert lor_docx.exists()
    loaded = docx.Document(str(lor_docx))
    full_text = "\n".join(p.text for p in loaded.paragraphs)
    assert "Amina Noor" in full_text
    assert "Dr. Tariq Mahmood" in full_text


def test_custom_template_resolution_and_traversal_guard(tmp_path: Path):
    ws = tmp_path / "workspace"
    ct = ws / "custom_templates"
    ct.mkdir(parents=True)
    custom_typ = ct / "my_cv.typ"
    custom_typ.write_text("// custom", encoding="utf-8")
    (ct / "ACTIVE-TEMPLATE").write_text("cv: my_cv.typ\n", encoding="utf-8")

    tpl, is_custom = resolve_template("cv", style="europass", workspace_dir=ws)
    assert is_custom is True
    assert tpl == custom_typ.resolve()

    (ct / "ACTIVE-TEMPLATE").write_text("cv: ../../AGENTS.md\n", encoding="utf-8")
    with pytest.raises(ValueError, match="escapes"):
        resolve_template("cv", style="europass", workspace_dir=ws)


def test_europass_export_with_portrait_photo_and_cefr_grid(tmp_path: Path):
    ws = tmp_path / "workspace"
    slug = "erasmus-mundus-ediss"
    prog_dir = ws / "programs" / slug
    cv_docs = ws / "documents" / "cv"
    prog_dir.mkdir(parents=True)
    cv_docs.mkdir(parents=True)

    # Create a small valid white-background PNG portrait via PyMuPDF Pixmap
    photo_file = cv_docs / "photo_amina_noor.png"
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 120, 120), False)
    pix.clear_with(255)
    pix.save(str(photo_file))

    cv_data = _sample_cv_data(slug=slug, style="europass")
    cv_data["personal"]["photo_path"] = str(photo_file)
    cv_data["languages"] = [
        {"language": "Urdu", "mother_tongue": True, "cefr_level": "C2"},
        {
            "language": "English",
            "mother_tongue": False,
            "cefr_level": "C1",
            "listening": "C1",
            "reading": "C1",
            "spoken_production": "B2",
            "spoken_interaction": "B2",
            "writing": "C1",
            "certificate": "IELTS",
            "score": "7.5",
        },
    ]
    (prog_dir / "cv_data.json").write_text(json.dumps(cv_data, indent=2), encoding="utf-8")

    report = export_program_docs(slug, doc="cv", workspace_dir=ws)
    assert report["exported_count"] == 1
    res = report["results"][0]
    assert res["passed"] is True, f"Europass portrait export failed audits: {res}"
    pdf_path = Path(res["output"])
    with pymupdf.open(pdf_path) as pdf:
        assert 1 <= pdf.page_count <= 2
        text = "\n".join(page.get_text("text") for page in pdf)
        assert "europass" in text.lower()
        assert "Mother tongue(s):" in text
        assert "UNDERSTANDING" in text
