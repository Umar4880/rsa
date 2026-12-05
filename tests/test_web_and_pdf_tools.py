"""Tests for page_decode, robots_check, fetch_page, extract_docs, verify_pdf, verify_layout, and render_dashboard."""

import io
import json
import urllib.error
import urllib.request
from pathlib import Path

import pymupdf
import pytest
import typst

from tools.extract_docs import extract_documents_from_path
from tools.fetch_page import FetchSecurityError, fetch_page, validate_output_path, validate_public_url
from tools.page_decode import UnsupportedCharsetError, decode_bytes
from tools.program_key import make_program_key
from tools.render_dashboard import render_dashboard
from tools.robots_check import check_url_allowed, is_path_allowed
from tools.verify_layout import verify_layout
from tools.verify_pdf import verify_pdf


def test_page_decode_allows_utf8_bom_and_blocks_utf7():
    res = decode_bytes(b"\xef\xbb\xbf<html>Hello \xc3\xa4</html>")
    assert res.encoding == "utf-8"
    assert "Hello ä" in res.text

    with pytest.raises(UnsupportedCharsetError):
        decode_bytes(b"<html>hello</html>", content_type="text/html; charset=utf-7")

    with pytest.raises(UnsupportedCharsetError):
        decode_bytes(b"+/v8-<html>+ADw-script+AD4-</html>")


def test_robots_rfc9309_longest_match_and_tie_break():
    robots_txt = """
    User-agent: *
    Disallow: /private/
    Allow: /private/public-call/
    Disallow: /private/public-call/internal$
    """
    allowed1, _ = is_path_allowed(robots_txt, "/private/secret")
    allowed2, _ = is_path_allowed(robots_txt, "/private/public-call/2027")
    allowed3, _ = is_path_allowed(robots_txt, "/private/public-call/internal")
    assert allowed1 is False
    assert allowed2 is True
    assert allowed3 is False

    # 404 robots.txt -> allowed; 503 robots.txt -> fail closed
    d404 = check_url_allowed("https://example.edu/call", robots_fetcher=lambda u, ua: (404, ""))
    d503 = check_url_allowed("https://example.edu/call", robots_fetcher=lambda u, ua: (503, ""))
    assert d404.allowed is True
    assert d503.allowed is False


class _MockResponse:
    def __init__(self, status: int, body: bytes, headers: dict[str, str]):
        self.status = status
        self._buf = io.BytesIO(body)
        self.headers = headers

    def read(self, n: int = -1) -> bytes:
        return self._buf.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _MockOpener:
    def __init__(self, routes: dict[str, _MockResponse]):
        self.routes = routes

    def open(self, req: urllib.request.Request, timeout: float = 45.0):
        assert req.get_method() == "GET"
        return self.routes[req.full_url]


def test_fetch_page_blocks_ssrf_outside_repo_and_disallowed_redirect_hop(tmp_path: Path):
    with pytest.raises(FetchSecurityError):
        validate_public_url("http://127.0.0.1:8080/admin")
    with pytest.raises(FetchSecurityError):
        validate_public_url("file:///etc/passwd")

    ws = tmp_path / "workspace"
    (ws / "documents").mkdir(parents=True)
    with pytest.raises(FetchSecurityError):
        validate_output_path(tmp_path / "outside.txt", allowed_root=ws)
    with pytest.raises(FetchSecurityError):
        validate_output_path(ws / "documents" / "tamper.txt", allowed_root=ws)

    # Redirect hop to a robots-disallowed path must be blocked
    opener = _MockOpener(
        {
            "https://93.184.216.34/start": _MockResponse(
                302, b"", {"Location": "https://93.184.216.34/blocked/page"}
            ),
            "https://93.184.216.34/blocked/page": _MockResponse(
                200, b"Secret", {"Content-Type": "text/html; charset=utf-8"}
            ),
        }
    )
    robots = lambda u, ua: (200, "User-agent: *\nDisallow: /blocked/\n")
    with pytest.raises(FetchSecurityError, match="Blocked by robots.txt at hop 1"):
        fetch_page(
            "https://93.184.216.34/start",
            robots_fetcher=robots,
            opener=opener,  # type: ignore[arg-type]
        )


def test_verify_pdf_and_verify_layout_detect_defects(tmp_path: Path):
    # 1. Typst-compiled PDF with en-dash (2021--2025 -> 2021\u20132025), >100pt whitespace hole, and orphaned heading
    typ_src = tmp_path / "bad.typ"
    bad_pdf = tmp_path / "bad.pdf"
    typ_src.write_text(
        '#set page(paper: "a4", margin: 36pt)\n'
        '#text(size: 11pt)[Education 2021--2025]\n'
        '#v(140pt)\n'
        '#text(size: 10pt)[Block far below (>100pt gap) with body content.]\n'
        '#v(480pt)\n'
        '#text(size: 14pt, weight: "bold")[ORPHANED SECTION HEADER]\n',
        encoding="utf-8",
    )
    typst.compile(str(typ_src), output=str(bad_pdf))

    pdf_res = verify_pdf(bad_pdf, max_pages=1)
    assert pdf_res["passed"] is False
    assert pdf_res["non_ascii_date_dashes"]

    layout_res = verify_layout(bad_pdf)
    assert layout_res["passed"] is False
    assert layout_res["whitespace_holes"]
    assert layout_res["orphaned_headings"]


def test_render_dashboard_and_extract_docs(tmp_path: Path):
    ws = tmp_path / "workspace"
    docs_dir = ws / "documents"
    docs_dir.mkdir(parents=True)
    (docs_dir / "README.md").write_text("Upload guide example: CGPA 4.00/4.00 IELTS 9.0", encoding="utf-8")
    (docs_dir / "transcript.txt").write_text("CGPA: 3.85/4.00\nCompleted 132 ECTS\nIELTS 7.5", encoding="utf-8")

    extracted = extract_documents_from_path(docs_dir)
    assert len(extracted) == 1
    assert extracted[0]["doc_type"] == "transcript"
    assert "3.85/4.00" in extracted[0]["signals"]["gpa_mentions"]

    shortlist = {
        "schema_version": "1.0",
        "last_updated": "2026-11-30T10:00:00Z",
        "programs": [
            {
                "program_key": make_program_key("Abo Akademi", "EDISS"),
                "program_slug": "erasmus-mundus-ediss",
                "program_name": "EDISS",
                "institution": "Abo Akademi",
                "country": "Finland",
                "degree_track": "taught_masters",
                "source_url": "https://master-ediss.eu/",
                "last_verified_date": "2026-11-30",
                "url_last_checked_at": "2026-11-30T10:00:00Z",
                "deadlines": {"scholarship_deadline": "2027-01-15", "self_funded_deadline": None},
                "funding": {
                    "coverage_type": "full_funding",
                    "stipend_monthly": 1400,
                    "currency": "EUR",
                    "tuition_waived": True,
                    "estimated_living_cost_monthly": 1150,
                },
                "hard_gates": {
                    "citizenship_residency": "PASS",
                    "graduation_window": "PASS",
                    "minimum_gpa": "PASS",
                    "language_validity": "PASS",
                    "overall_gate": "PASS",
                },
                "rubric_scores": {
                    "academic_prerequisites": 90,
                    "mobility_motivation": 85,
                    "projects_experience": 80,
                    "language_profile": 85,
                    "weighted_score": 85.75,
                    "weighted_fraction": "343/4",
                },
                "application_status": "shortlisted",
            }
        ],
    }
    (ws / "tracking").mkdir(parents=True, exist_ok=True)
    (ws / "tracking" / "shortlist.json").write_text(json.dumps(shortlist), encoding="utf-8")
    summary = render_dashboard(ws)
    assert summary["programs_rendered"] == 1
    assert "AUTO-GENERATED BY tools/render_dashboard.py" in (ws / "tracking" / "shortlist.md").read_text(encoding="utf-8")
    assert "erasmus-mundus-ediss" in (ws / "tracking" / "tracker.csv").read_text(encoding="utf-8")
