"""PyMuPDF bounding-box layout auditor detecting >100pt whitespace holes and orphaned headings."""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pymupdf

DEFAULT_HOLE_THRESHOLD_PT = 100.0
DEFAULT_BOTTOM_MARGIN_PT = 72.0
_DATE_ONLY_RE = re.compile(r"^\d{4}(?:-\d{2})?(?:\s*-\s*(?:\d{4}(?:-\d{2})?|present|current|now))?$", re.IGNORECASE)


@dataclass(frozen=True)
class TextBlockInfo:
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    max_font_size: float
    is_bold: bool


def _extract_text_blocks(page: pymupdf.Page, page_num: int) -> list[TextBlockInfo]:
    """Extract non-empty text blocks with bounding boxes and font metrics."""
    page_dict = page.get_text("dict")
    blocks: list[TextBlockInfo] = []
    for raw_block in page_dict.get("blocks", []):
        if raw_block.get("type", 0) != 0:
            continue
        lines = raw_block.get("lines", [])
        texts: list[str] = []
        max_size = 0.0
        bold_chars = 0
        total_chars = 0
        for line in lines:
            line_parts: list[str] = []
            for span in line.get("spans", []):
                stext = span.get("text", "")
                if stext.strip():
                    line_parts.append(stext)
                    size = float(span.get("size", 0.0))
                    if size > max_size:
                        max_size = size
                    flags = int(span.get("flags", 0))
                    font_name = str(span.get("font", "")).lower()
                    is_span_bold = bool(flags & 16) or ("bold" in font_name) or ("semibold" in font_name)
                    char_len = len(stext.strip())
                    total_chars += char_len
                    if is_span_bold:
                        bold_chars += char_len
            if line_parts:
                texts.append(" ".join(line_parts).strip())
        full_text = " ".join(texts).strip()
        if not full_text:
            continue
        x0, y0, x1, y1 = (float(v) for v in raw_block["bbox"])
        is_bold = total_chars > 0 and (bold_chars / total_chars) >= 0.7
        blocks.append(
            TextBlockInfo(
                page=page_num,
                x0=x0,
                y0=y0,
                x1=x1,
                y1=y1,
                text=full_text,
                max_font_size=max_size,
                is_bold=is_bold,
            )
        )
    return blocks


def _is_running_header_or_footer(block: TextBlockInfo, page_height: float, body_size: float) -> bool:
    """Ignore small running headers/footers sitting inside the top/bottom 45pt margin bands."""
    if block.max_font_size > body_size - 0.4:
        return False
    return block.y1 <= 45.0 or block.y0 >= page_height - 45.0


def _merge_vertical_bands(blocks: list[TextBlockInfo]) -> list[tuple[float, float, TextBlockInfo, TextBlockInfo]]:
    """Merge vertically overlapping blocks into horizontal content bands.

    Returns tuples of (band_y0, band_y1, first_block, last_block) ordered top-to-bottom.
    """
    ordered = sorted(blocks, key=lambda b: (b.y0, b.x0))
    bands: list[list[Any]] = []
    for blk in ordered:
        if not bands or blk.y0 > bands[-1][1]:
            bands.append([blk.y0, blk.y1, blk, blk])
        else:
            if blk.y1 > bands[-1][1]:
                bands[-1][1] = blk.y1
                bands[-1][3] = blk
    return [(b[0], b[1], b[2], b[3]) for b in bands]


def _partition_true_two_column(blocks: list[TextBlockInfo], page_width: float) -> list[list[TextBlockInfo]] | None:
    """Return two column lists only if page uses an independent side-by-side 2-column layout."""
    split_x = page_width * 0.48
    left = [b for b in blocks if b.x1 <= split_x + 12.0]
    right = [b for b in blocks if b.x0 >= split_x - 12.0 and b not in left]
    spanning = [b for b in blocks if b not in left and b not in right]
    if len(left) >= 2 and len(right) >= 2 and not spanning:
        return [sorted(left, key=lambda b: b.y0), sorted(right, key=lambda b: b.y0)]
    return None


def _looks_like_heading(block: TextBlockInfo, body_font_size: float) -> bool:
    """Heuristic identifying section headings for orphan detection."""
    text = block.text.strip()
    if len(text) > 85 or text.endswith(".") or "\n" in text:
        return False
    if _DATE_ONLY_RE.match(text):
        return False
    if block.max_font_size >= body_font_size + 1.2:
        return True
    if block.max_font_size >= body_font_size - 0.2:
        if block.is_bold and len(text.split()) <= 8:
            return True
        if text.isupper() and len(text) >= 4 and len(text.split()) <= 6:
            return True
    return False


def verify_layout(
    pdf_path: Path,
    hole_threshold_pt: float = DEFAULT_HOLE_THRESHOLD_PT,
    bottom_margin_pt: float = DEFAULT_BOTTOM_MARGIN_PT,
) -> dict[str, Any]:
    """Audit PDF layout bounding boxes for >100pt whitespace holes, orphaned headings, and clipping."""
    if not pdf_path.exists():
        return {
            "passed": False,
            "pdf": str(pdf_path),
            "whitespace_holes": [],
            "orphaned_headings": [],
            "overflows": [],
            "errors": [f"PDF file not found: {pdf_path}"],
        }

    whitespace_holes: list[dict[str, Any]] = []
    orphaned_headings: list[dict[str, Any]] = []
    overflows: list[dict[str, Any]] = []

    with pymupdf.open(pdf_path) as doc:
        total_pages = doc.page_count
        all_pages_blocks = [_extract_text_blocks(doc[i], i + 1) for i in range(total_pages)]
        all_sizes = [b.max_font_size for pblocks in all_pages_blocks for b in pblocks if b.max_font_size > 0]
        body_size = statistics.median(all_sizes) if all_sizes else 10.0

        for page_idx in range(total_pages):
            page = doc[page_idx]
            page_num = page_idx + 1
            rect = page.rect
            raw_blocks = all_pages_blocks[page_idx]
            if not raw_blocks:
                continue

            # 1. Check page clipping / overflow across all blocks
            for b in raw_blocks:
                if b.x0 < -1.0 or b.y0 < -1.0 or b.x1 > rect.width + 1.0 or b.y1 > rect.height + 1.0:
                    overflows.append(
                        {
                            "page": page_num,
                            "bbox": [round(b.x0, 2), round(b.y0, 2), round(b.x1, 2), round(b.y1, 2)],
                            "page_size": [round(rect.width, 2), round(rect.height, 2)],
                            "text_preview": b.text[:60],
                        }
                    )

            blocks = [b for b in raw_blocks if not _is_running_header_or_footer(b, rect.height, body_size)]
            if not blocks:
                continue

            # 2. Check vertical whitespace holes and orphaned headings
            two_cols = _partition_true_two_column(blocks, rect.width)
            if two_cols is not None:
                for col in two_cols:
                    for idx in range(len(col) - 1):
                        curr, nxt = col[idx], col[idx + 1]
                        gap = nxt.y0 - curr.y1
                        if gap > hole_threshold_pt:
                            whitespace_holes.append(
                                {
                                    "page": page_num,
                                    "kind": "inter_block_gap",
                                    "gap_pt": round(gap, 2),
                                    "above_text": curr.text[:60],
                                    "below_text": nxt.text[:60],
                                }
                            )
                        if _looks_like_heading(curr, body_size) and gap > hole_threshold_pt:
                            orphaned_headings.append(
                                {
                                    "page": page_num,
                                    "reason": "heading_followed_by_large_gap",
                                    "gap_pt": round(gap, 2),
                                    "heading": curr.text,
                                }
                            )
                    if _looks_like_heading(col[-1], body_size):
                        orphaned_headings.append(
                            {
                                "page": page_num,
                                "reason": "heading_at_end_of_page_or_column",
                                "heading": col[-1].text,
                            }
                        )
            else:
                bands = _merge_vertical_bands(blocks)
                for idx in range(len(bands) - 1):
                    _, curr_y1, _, curr_blk = bands[idx]
                    nxt_y0, _, nxt_blk, _ = bands[idx + 1]
                    gap = nxt_y0 - curr_y1
                    if gap > hole_threshold_pt:
                        whitespace_holes.append(
                            {
                                "page": page_num,
                                "kind": "inter_block_gap",
                                "gap_pt": round(gap, 2),
                                "above_text": curr_blk.text[:60],
                                "below_text": nxt_blk.text[:60],
                            }
                        )
                        if _looks_like_heading(curr_blk, body_size):
                            orphaned_headings.append(
                                {
                                    "page": page_num,
                                    "reason": "heading_followed_by_large_gap",
                                    "gap_pt": round(gap, 2),
                                    "heading": curr_blk.text,
                                }
                            )

                # Last block on page by y1 (check if a heading sits alone at the very bottom)
                bottom_ordered = sorted(blocks, key=lambda b: (b.y1, b.y0))
                last_blk = bottom_ordered[-1]
                if _looks_like_heading(last_blk, body_size):
                    # Verify no body block starts at or below this heading
                    has_following_body = any(
                        b is not last_blk and b.y0 >= last_blk.y0 and not _looks_like_heading(b, body_size)
                        for b in blocks
                    )
                    if not has_following_body:
                        orphaned_headings.append(
                            {
                                "page": page_num,
                                "reason": "heading_at_end_of_page_or_column",
                                "heading": last_blk.text,
                            }
                        )

            # 3. Check premature page break leaving >100pt empty bottom hole on non-final pages
            if page_num < total_pages:
                max_y1 = max(b.y1 for b in blocks)
                bottom_empty = (rect.height - bottom_margin_pt) - max_y1
                if bottom_empty > hole_threshold_pt:
                    whitespace_holes.append(
                        {
                            "page": page_num,
                            "kind": "premature_page_bottom_hole",
                            "gap_pt": round(bottom_empty, 2),
                            "max_y1": round(max_y1, 2),
                            "page_height": round(rect.height, 2),
                        }
                    )

    errors: list[str] = []
    for hole in whitespace_holes:
        errors.append(
            f"Page {hole['page']} {hole['kind']}: {hole['gap_pt']}pt > {hole_threshold_pt}pt"
        )
    for orph in orphaned_headings:
        errors.append(f"Page {orph['page']} orphaned heading ({orph['reason']}): '{orph['heading']}'")
    for ov in overflows:
        errors.append(f"Page {ov['page']} text overflows bounds: {ov['text_preview']}")

    return {
        "passed": len(errors) == 0,
        "pdf": str(pdf_path),
        "hole_threshold_pt": hole_threshold_pt,
        "whitespace_holes": whitespace_holes,
        "orphaned_headings": orphaned_headings,
        "overflows": overflows,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit PDF bounding-box layout via PyMuPDF.")
    parser.add_argument("--pdf", type=Path, required=True, help="Path to PDF file.")
    parser.add_argument(
        "--hole-threshold",
        type=float,
        default=DEFAULT_HOLE_THRESHOLD_PT,
        help="Vertical gap threshold in points (default 100.0).",
    )
    args = parser.parse_args(argv)

    report = verify_layout(args.pdf, hole_threshold_pt=args.hole_threshold)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
