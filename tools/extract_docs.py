"""PyMuPDF + python-docx extractor for student transcripts, CVs, and score reports."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import docx
import pymupdf

SUPPORTED_EXTENSIONS = frozenset({".pdf", ".docx", ".txt", ".md"})

_IELTS_RE = re.compile(
    r"\b(?:IELTS\b.{0,120}?|Overall\s+Band(?:\s+Score)?\s*[:=]?\s*)([4-9](?:\.[05])?)\b(?!\s*[-/]\s*\d)",
    re.IGNORECASE | re.DOTALL,
)
_TOEFL_RE = re.compile(
    r"\bTOEFL(?:\s*iBT)?\b.{0,120}?\b(\d{2,3})\b(?!\s*[-/]\s*\d)",
    re.IGNORECASE | re.DOTALL,
)
_GRE_RE = re.compile(
    r"\bGRE\b.{0,120}?\b(1[3-7]\d)\b(?!\s*[-/]\s*\d)",
    re.IGNORECASE | re.DOTALL,
)
_GPA_RE = re.compile(r"\b(?:CGPA|GPA)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
_ECTS_RE = re.compile(r"\b(\d{2,3}(?:\.\d+)?)\s*ECTS\b", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def extract_pdf_text(path: Path) -> str:
    """Extract text page-by-page from a PDF using PyMuPDF (no Poppler needed)."""
    chunks: list[str] = []
    with pymupdf.open(path) as doc:
        for idx, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            chunks.append(f"--- Page {idx} ---\n{text}")
    return "\n\n".join(chunks).strip()


def extract_docx_text(path: Path) -> str:
    """Extract paragraph and table text from a DOCX document."""
    document = docx.Document(str(path))
    parts: list[str] = []
    for para in document.paragraphs:
        txt = para.text.strip()
        if txt:
            parts.append(txt)
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))
    return "\n".join(parts).strip()


def extract_file_text(path: Path) -> str:
    """Dispatch extraction based on file suffix."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_pdf_text(path)
    if ext == ".docx":
        return extract_docx_text(path)
    if ext in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    raise ValueError(f"Unsupported file extension '{ext}' for {path}")


def classify_document(filename: str, text: str) -> str:
    """Heuristically classify document type to guide document-parser SKILL.md."""
    low_name = filename.lower()
    low_text = text.lower()
    if any(k in low_name for k in ("transcript", "grade", "marksheet", "dmc")) or (
        "credit" in low_text and ("grade" in low_text or "gpa" in low_text or "ects" in low_text)
    ):
        return "transcript"
    if (
        any(k in low_name for k in ("ielts", "toefl", "gre", "gmat", "cambridge", "duolingo", "score"))
        or low_name.startswith("sat_")
        or "ielts" in low_text
        or "toefl" in low_text
    ):
        return "score_report"
    if any(k in low_name for k in ("cv", "resume", "curriculum")) or (
        "education" in low_text and "experience" in low_text
    ):
        return "cv"
    if low_name.startswith(("sop_", "lom_", "lor_", "ps_")) or any(
        k in low_name for k in ("motivation", "recommendation", "statement_of_purpose", "personal_statement")
    ):
        return "letter_or_essay"
    if any(k in low_name for k in ("project", "thesis", "preprint")):
        return "project_or_thesis"
    if any(
        k in low_name
        for k in ("award", "certificate", "honor", "diploma", "degree", "matric", "hssc", "ssc")
    ):
        return "certificate_or_award"
    return "other"


def extract_candidate_signals(text: str) -> dict[str, Any]:
    """Pull obvious deterministic numeric signals without guessing or normalizing."""
    return {
        "emails": sorted(set(_EMAIL_RE.findall(text))),
        "gpa_mentions": [f"{m.group(1)}/{m.group(2)}" for m in _GPA_RE.finditer(text)],
        "ielts_mentions": [m.group(1) for m in _IELTS_RE.finditer(text)],
        "toefl_mentions": [m.group(1) for m in _TOEFL_RE.finditer(text)],
        "gre_mentions": [m.group(1) for m in _GRE_RE.finditer(text)],
        "ects_mentions": [m.group(1) for m in _ECTS_RE.finditer(text)],
    }


def extract_documents_from_path(target: Path) -> list[dict[str, Any]]:
    """Extract text and candidate signals from a single file or directory."""
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = sorted(
            p
            for p in target.rglob("*")
            if p.is_file()
            and p.suffix.lower() in SUPPORTED_EXTENSIONS
            and p.name.lower() not in {"readme.md", "readme.txt"}
        )
    else:
        raise FileNotFoundError(f"Input path does not exist: {target}")

    results: list[dict[str, Any]] = []
    for path in files:
        text = extract_file_text(path)
        results.append(
            {
                "file": str(path),
                "filename": path.name,
                "doc_type": classify_document(path.name, text),
                "char_count": len(text),
                "signals": extract_candidate_signals(text),
                "text": text,
            }
        )
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract text and signals from student documents.")
    parser.add_argument("--input", type=Path, required=True, help="File or workspace/documents/ directory.")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON output path (outside documents/).")
    args = parser.parse_args(argv)

    docs = extract_documents_from_path(args.input)
    payload = {"count": len(docs), "documents": docs}
    rendered = json.dumps(payload, indent=2, ensure_ascii=False)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
