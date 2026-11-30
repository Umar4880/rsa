"""Verify PDF page caps, literal extractable text layer, and ASCII date dashes via PyMuPDF."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import pymupdf

# Detect non-ASCII dashes (figure dash, en-dash, em-dash, minus sign) in date ranges
_NON_ASCII_DATE_DASH_RE = re.compile(
    r"(?:\b\d{4}(?:-\d{2})?\s*[\u2012\u2013\u2014\u2212]\s*(?:\d{4}(?:-\d{2})?|present|current|now|ongoing))"
    r"|(?:\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{4}\s*[\u2012\u2013\u2014\u2212]\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{4}|present|current|now))",
    re.IGNORECASE,
)


def verify_pdf(pdf_path: Path, max_pages: int = 2, min_chars_per_page: int = 20) -> dict[str, Any]:
    """Audit PDF page limit, selectable text layer, and ASCII date hyphens."""
    if not pdf_path.exists():
        return {
            "passed": False,
            "pdf": str(pdf_path),
            "page_count": 0,
            "errors": [f"PDF file not found: {pdf_path}"],
            "warnings": [],
        }

    errors: list[str] = []
    warnings: list[str] = []
    non_ascii_matches: list[dict[str, Any]] = []

    with pymupdf.open(pdf_path) as doc:
        page_count = doc.page_count
        if page_count == 0:
            errors.append("PDF has 0 pages")
        elif page_count > max_pages:
            errors.append(f"PDF has {page_count} pages, exceeding max_pages={max_pages}")

        for page_idx, page in enumerate(doc, start=1):
            text = page.get_text("text") or ""
            stripped = text.strip()
            if len(stripped) < min_chars_per_page:
                errors.append(
                    f"Page {page_idx} lacks sufficient literal text layer ({len(stripped)} chars < {min_chars_per_page})"
                )
            for m in _NON_ASCII_DATE_DASH_RE.finditer(text):
                snippet = m.group(0).replace("\n", " ")
                non_ascii_matches.append({"page": page_idx, "snippet": snippet})
                errors.append(
                    f"Page {page_idx} contains non-ASCII dash in date range: '{snippet}' (use ASCII '-' instead)"
                )

    return {
        "passed": len(errors) == 0,
        "pdf": str(pdf_path),
        "page_count": page_count,
        "max_pages": max_pages,
        "non_ascii_date_dashes": non_ascii_matches,
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify PDF page limits, text layer, and ASCII date dashes.")
    parser.add_argument("--pdf", type=Path, required=True, help="Path to rendered PDF.")
    parser.add_argument("--max-pages", type=int, default=2, help="Maximum allowed page count.")
    parser.add_argument("--min-chars", type=int, default=20, help="Minimum text chars per page.")
    args = parser.parse_args(argv)

    report = verify_pdf(args.pdf, max_pages=args.max_pages, min_chars_per_page=args.min_chars)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
