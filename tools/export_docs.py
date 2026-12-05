"""Resolve custom_templates/ overrides; render Typst, LaTeX & docxtpl; run PDF/layout audits."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import typst
import yaml
from docxtpl import DocxTemplate

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.validate_workspace import validate_data
from tools.verify_layout import verify_layout
from tools.verify_pdf import verify_pdf

ROOT_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT_DIR / "templates"

_UNICODE_DASHES_RE = re.compile(r"[\u2012\u2013\u2014\u2212]")
_DATE_FIELD_KEYS = frozenset(
    {"start_date", "end_date", "date", "graduation_date", "last_verified_date"}
)


def _sanitize_ascii_dates(obj: Any) -> Any:
    """Recursively replace Unicode dashes in date fields with ASCII '-'."""
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if k in _DATE_FIELD_KEYS and isinstance(v, str):
                out[k] = _UNICODE_DASHES_RE.sub("-", v)
            else:
                out[k] = _sanitize_ascii_dates(v)
        return out
    if isinstance(obj, list):
        return [_sanitize_ascii_dates(item) for item in obj]
    return obj


def _parse_active_template(active_file: Path) -> dict[str, str]:
    """Parse workspace/custom_templates/ACTIVE-TEMPLATE mapping or single filename."""
    raw = active_file.read_text(encoding="utf-8").strip()
    if not raw:
        return {}
    try:
        parsed = yaml.safe_load(raw)
        if isinstance(parsed, dict):
            return {str(k).strip().lower(): str(v).strip() for k, v in parsed.items() if v}
        if isinstance(parsed, str):
            val = parsed.strip()
            ext = Path(val).suffix.lower()
            if ext == ".docx":
                return {"lor": val}
            return {"cv": val}
    except yaml.YAMLError:
        pass
    first_line = raw.splitlines()[0].strip()
    return {"cv": first_line}


def resolve_template(
    doc_kind: str,
    style: str = "academic_research",
    workspace_dir: Path | None = None,
    templates_dir: Path | None = None,
) -> tuple[Path, bool]:
    """Resolve template path, checking workspace/custom_templates/ACTIVE-TEMPLATE first.

    Returns (template_path, is_custom).
    """
    ws = workspace_dir or (ROOT_DIR / "workspace")
    tpl_root = templates_dir or TEMPLATES_DIR
    custom_dir = (ws / "custom_templates").resolve()
    active_file = custom_dir / "ACTIVE-TEMPLATE"

    if active_file.exists():
        mapping = _parse_active_template(active_file)
        rel_name = mapping.get(doc_kind.lower())
        if rel_name:
            candidate = (custom_dir / rel_name).resolve()
            try:
                candidate.relative_to(custom_dir)
            except ValueError as exc:
                raise ValueError(
                    f"Custom template path '{rel_name}' escapes '{custom_dir}'"
                ) from exc
            if not candidate.exists():
                raise FileNotFoundError(f"Custom template listed in ACTIVE-TEMPLATE not found: {candidate}")
            return candidate, True

    if doc_kind == "cv":
        builtin = tpl_root / "cv" / f"{style}.typ"
    elif doc_kind == "essay":
        builtin = tpl_root / "essays" / "academic_essay.typ"
    elif doc_kind == "lor":
        builtin = tpl_root / "lor" / "institutional_lor.docx"
    else:
        raise ValueError(f"Unknown doc_kind '{doc_kind}'")

    if not builtin.exists():
        raise FileNotFoundError(f"Built-in template not found: {builtin}")
    return builtin, False


_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp"})


def _compile_typst(template_path: Path, data: dict[str, Any], out_pdf: Path) -> None:
    """Compile a Typst template against JSON data inside an isolated temp root."""
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rsa_typst_") as tmp_str:
        tmp_dir = Path(tmp_str)
        # Copy template dir assets if any exist alongside template, plus main template
        tpl_copy = tmp_dir / template_path.name
        shutil.copy2(template_path, tpl_copy)

        compiled_data = json.loads(json.dumps(data))
        personal = compiled_data.get("personal")
        if isinstance(personal, dict) and personal.get("photo_path"):
            raw_photo = Path(str(personal["photo_path"]))
            photo_src = raw_photo if raw_photo.is_absolute() else (ROOT_DIR / raw_photo)
            photo_src = photo_src.resolve()
            if not photo_src.exists():
                raise FileNotFoundError(f"CV photo_path not found: {personal['photo_path']}")
            if photo_src.suffix.lower() not in _IMAGE_EXTENSIONS:
                raise ValueError(
                    f"Unsupported CV photo format '{photo_src.suffix}'; use .png, .jpg, .jpeg, or .webp"
                )
            photo_name = f"profile_photo{photo_src.suffix.lower()}"
            shutil.copy2(photo_src, tmp_dir / photo_name)
            personal["photo_file"] = photo_name

        data_file = tmp_dir / "data.json"
        data_file.write_text(json.dumps(compiled_data, indent=2, ensure_ascii=False), encoding="utf-8")

        typst.compile(
            str(tpl_copy),
            output=str(out_pdf),
            root=str(tmp_dir),
            sys_inputs={"data_file": "data.json"},
        )


def _escape_latex(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def _compile_latex(template_path: Path, data: dict[str, Any], out_pdf: Path) -> None:
    """Compile a custom .tex template using xelatex or lualatex (only triggered for custom .tex)."""
    engine = shutil.which("xelatex") or shutil.which("lualatex")
    if not engine:
        raise RuntimeError(
            "Custom .tex template requested, but neither xelatex nor lualatex is installed on PATH."
        )

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rsa_latex_") as tmp_str:
        tmp_dir = Path(tmp_str)
        tex_copy = tmp_dir / template_path.name
        raw_tex = template_path.read_text(encoding="utf-8")
        # Support simple {{ KEY }} placeholders for custom LaTeX templates
        personal = data.get("personal", {})
        substitutions = {
            "{{FULL_NAME}}": _escape_latex(str(personal.get("full_name", ""))),
            "{{EMAIL}}": _escape_latex(str(personal.get("email", ""))),
            "{{HEADLINE}}": _escape_latex(str(personal.get("headline", ""))),
            "{{SUMMARY}}": _escape_latex(str(data.get("summary", ""))),
            "{{TITLE}}": _escape_latex(str(data.get("title", ""))),
            "{{BODY}}": _escape_latex(str(data.get("plain_body", ""))),
        }
        for placeholder, val in substitutions.items():
            raw_tex = raw_tex.replace(placeholder, val)
        tex_copy.write_text(raw_tex, encoding="utf-8")
        (tmp_dir / "data.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

        cmd = [engine, "-interaction=nonstopmode", "-halt-on-error", tex_copy.name]
        proc = subprocess.run(cmd, cwd=str(tmp_dir), capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            raise RuntimeError(f"LaTeX compilation failed ({engine}):\n{proc.stdout}\n{proc.stderr}")

        compiled_pdf = tmp_dir / f"{tex_copy.stem}.pdf"
        if not compiled_pdf.exists():
            raise RuntimeError(f"LaTeX finished without producing {compiled_pdf.name}")
        shutil.copy2(compiled_pdf, out_pdf)


def _render_docx(template_path: Path, context: dict[str, Any], out_docx: Path) -> None:
    """Render a DOCX template via docxtpl Jinja2 context."""
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    tpl = DocxTemplate(str(template_path))
    tpl.render(context)
    tpl.save(str(out_docx))


def parse_markdown_essay(md_path: Path, doc_label: str, program_name: str = "", applicant_name: str = "") -> dict[str, Any]:
    """Convert Markdown essay (SOP/LOM/Study Plan) into structured JSON blocks for Typst."""
    raw = md_path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    title = doc_label
    blocks: list[dict[str, str]] = []
    para_buf: list[str] = []

    def _flush_para() -> None:
        nonlocal para_buf
        if para_buf:
            text = " ".join(part.strip() for part in para_buf).strip()
            if text:
                blocks.append({"kind": "paragraph", "text": text})
            para_buf = []

    for line in lines:
        s = line.strip()
        if not s:
            _flush_para()
            continue
        if s.startswith("# ") and title == doc_label:
            _flush_para()
            title = s[2:].strip()
            continue
        if s.startswith("## "):
            _flush_para()
            blocks.append({"kind": "heading", "text": s[3:].strip()})
            continue
        if s.startswith("### "):
            _flush_para()
            blocks.append({"kind": "subheading", "text": s[4:].strip()})
            continue
        if s.startswith("- ") or s.startswith("* "):
            _flush_para()
            blocks.append({"kind": "bullet", "text": s[2:].strip()})
            continue
        if s.startswith("<!--"):
            continue
        para_buf.append(s)
    _flush_para()

    plain_body = "\n\n".join(b["text"] for b in blocks if b["kind"] != "heading")
    word_count = len(plain_body.split())
    return {
        "title": title,
        "doc_label": doc_label,
        "program_name": program_name or md_path.parent.name,
        "applicant_name": applicant_name,
        "word_count": word_count,
        "blocks": blocks,
        "plain_body": plain_body,
    }


def parse_lor_brief_context(lor_md_path: Path, program_slug: str) -> dict[str, Any]:
    """Parse structured LOR draft/brief metadata or Markdown body into docxtpl context."""
    raw = lor_md_path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    body_lines: list[str] = []
    for line in raw.splitlines():
        m = re.match(r"^-\s*\*\*([^*]+):\*\*\s*(.+)$", line.strip())
        if m:
            meta[m.group(1).strip().lower().replace(" ", "_")] = m.group(2).strip()
        elif not line.strip().startswith("#"):
            body_lines.append(line.strip())

    # Split body into clean paragraphs
    paragraphs: list[str] = []
    buf: list[str] = []
    for ln in body_lines:
        if not ln:
            if buf:
                paragraphs.append(" ".join(buf))
                buf = []
        elif not ln.startswith("---"):
            buf.append(ln)
    if buf:
        paragraphs.append(" ".join(buf))

    if not paragraphs:
        paragraphs = ["[Draft recommendation letter paragraphs to be inserted here.]"]

    return {
        "date": meta.get("date", "2026-11-30"),
        "institution_header": meta.get("institution", "University Department"),
        "recommender_name": meta.get("recommender_name", "Referee Name"),
        "recommender_title": meta.get("recommender_title", "Professor"),
        "recommender_department": meta.get("department", "Department of Computer Science"),
        "recommender_institution": meta.get("institution", "Home University"),
        "recommender_email": meta.get("email", "referee@university.edu"),
        "applicant_name": meta.get("applicant_name", "Applicant Name"),
        "program_name": meta.get("program_name", program_slug),
        "salutation": meta.get("salutation", "Dear Members of the Selection Committee,"),
        "paragraphs": paragraphs,
        "closing": meta.get("closing", "Sincerely,"),
    }


def export_cv(
    program_dir: Path,
    workspace_dir: Path | None = None,
    templates_dir: Path | None = None,
    max_pages: int | None = None,
) -> dict[str, Any]:
    """Validate cv_data.json, render CV via resolved template, and audit PDF/layout."""
    cv_json_path = program_dir / "cv_data.json"
    if not cv_json_path.exists():
        raise FileNotFoundError(f"Missing {cv_json_path}")

    cv_data = json.loads(cv_json_path.read_text(encoding="utf-8"))
    errors = validate_data(cv_data, "cv_data")
    if errors:
        raise ValueError(f"cv_data.json schema validation failed: {errors}")

    cv_data = _sanitize_ascii_dates(cv_data)
    style = cv_data.get("style", "academic_research")
    page_limit = max_pages or int(cv_data.get("page_limit", 2))
    template_path, is_custom = resolve_template(
        "cv",
        style=style,
        workspace_dir=workspace_dir,
        templates_dir=templates_dir,
    )

    exports_dir = program_dir / "final_exports"
    slug = program_dir.name
    ext = template_path.suffix.lower()

    if ext == ".typ":
        out_path = exports_dir / f"{slug}_cv.pdf"
        _compile_typst(template_path, cv_data, out_path)
    elif ext == ".tex":
        out_path = exports_dir / f"{slug}_cv.pdf"
        _compile_latex(template_path, cv_data, out_path)
    elif ext == ".docx":
        out_path = exports_dir / f"{slug}_cv.docx"
        _render_docx(template_path, cv_data, out_path)
        return {
            "doc_type": "cv",
            "output": str(out_path),
            "template": str(template_path),
            "is_custom_template": is_custom,
            "passed": True,
            "verify_pdf": None,
            "verify_layout": None,
        }
    else:
        raise ValueError(f"Unsupported CV template extension '{ext}'")

    pdf_audit = verify_pdf(out_path, max_pages=page_limit)
    layout_audit = verify_layout(out_path)
    return {
        "doc_type": "cv",
        "output": str(out_path),
        "template": str(template_path),
        "is_custom_template": is_custom,
        "passed": pdf_audit["passed"] and layout_audit["passed"],
        "verify_pdf": pdf_audit,
        "verify_layout": layout_audit,
    }


def export_essay(
    program_dir: Path,
    essay_filename: str,
    doc_label: str,
    workspace_dir: Path | None = None,
    templates_dir: Path | None = None,
    max_pages: int = 2,
    program_name: str = "",
    applicant_name: str = "",
) -> dict[str, Any]:
    """Render SOP, LOM, or Study Plan Markdown to audited PDF."""
    md_path = program_dir / essay_filename
    if not md_path.exists():
        raise FileNotFoundError(f"Missing {md_path}")

    essay_data = parse_markdown_essay(
        md_path,
        doc_label=doc_label,
        program_name=program_name,
        applicant_name=applicant_name,
    )
    essay_data = _sanitize_ascii_dates(essay_data)
    template_path, is_custom = resolve_template(
        "essay",
        workspace_dir=workspace_dir,
        templates_dir=templates_dir,
    )

    exports_dir = program_dir / "final_exports"
    slug = program_dir.name
    stem = Path(essay_filename).stem
    ext = template_path.suffix.lower()

    if ext == ".typ":
        out_path = exports_dir / f"{slug}_{stem}.pdf"
        _compile_typst(template_path, essay_data, out_path)
    elif ext == ".tex":
        out_path = exports_dir / f"{slug}_{stem}.pdf"
        _compile_latex(template_path, essay_data, out_path)
    else:
        raise ValueError(f"Unsupported essay template extension '{ext}'")

    pdf_audit = verify_pdf(out_path, max_pages=max_pages)
    layout_audit = verify_layout(out_path)
    return {
        "doc_type": stem,
        "output": str(out_path),
        "template": str(template_path),
        "is_custom_template": is_custom,
        "word_count": essay_data["word_count"],
        "passed": pdf_audit["passed"] and layout_audit["passed"],
        "verify_pdf": pdf_audit,
        "verify_layout": layout_audit,
    }


def export_lor_docx(
    program_dir: Path,
    workspace_dir: Path | None = None,
    templates_dir: Path | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Render institutional_lor.docx (or custom .docx override) via docxtpl."""
    template_path, is_custom = resolve_template(
        "lor",
        workspace_dir=workspace_dir,
        templates_dir=templates_dir,
    )
    if context is None:
        lor_json = program_dir / "lor_data.json"
        lor_md = program_dir / "lor_brief.md"
        if lor_json.exists():
            context = json.loads(lor_json.read_text(encoding="utf-8"))
        elif lor_md.exists():
            context = parse_lor_brief_context(lor_md, program_dir.name)
        else:
            raise FileNotFoundError(f"Neither lor_data.json nor lor_brief.md found in {program_dir}")

    out_path = program_dir / "final_exports" / f"{program_dir.name}_lor_draft.docx"
    _render_docx(template_path, context, out_path)
    return {
        "doc_type": "lor",
        "output": str(out_path),
        "template": str(template_path),
        "is_custom_template": is_custom,
        "passed": out_path.exists() and out_path.stat().st_size > 0,
        "verify_pdf": None,
        "verify_layout": None,
    }


def export_program_docs(
    program_slug: str,
    doc: str = "all",
    workspace_dir: Path | None = None,
    templates_dir: Path | None = None,
    max_pages: int | None = None,
) -> dict[str, Any]:
    """Export requested documents ('cv', 'sop', 'lom', 'study_plan', 'lor', or 'all') for a program."""
    ws = workspace_dir or (ROOT_DIR / "workspace")
    program_dir = ws / "programs" / program_slug
    if not program_dir.is_dir():
        raise FileNotFoundError(f"Program directory not found: {program_dir}")

    applicant_name = ""
    profile_path = ws / "profile" / "student_profile.yaml"
    if profile_path.exists():
        profile = yaml.safe_load(profile_path.read_text(encoding="utf-8")) or {}
        applicant_name = profile.get("personal", {}).get("full_name", "")

    program_name = program_slug
    shortlist_path = ws / "tracking" / "shortlist.json"
    if shortlist_path.exists():
        sl = json.loads(shortlist_path.read_text(encoding="utf-8"))
        for p in sl.get("programs", []):
            if p.get("program_slug") == program_slug:
                program_name = p.get("program_name", program_slug)
                break

    results: list[dict[str, Any]] = []
    targets = (
        ["cv", "sop", "lom", "study_plan", "lor"]
        if doc == "all"
        else [doc]
    )

    for target in targets:
        if target == "cv":
            if doc != "all" or (program_dir / "cv_data.json").exists():
                results.append(export_cv(program_dir, ws, templates_dir, max_pages=max_pages))
        elif target == "sop":
            if doc != "all" or (program_dir / "sop.md").exists():
                results.append(
                    export_essay(
                        program_dir, "sop.md", "Statement of Purpose", ws, templates_dir,
                        max_pages=max_pages or 2, program_name=program_name, applicant_name=applicant_name,
                    )
                )
        elif target == "lom":
            if doc != "all" or (program_dir / "lom.md").exists():
                results.append(
                    export_essay(
                        program_dir, "lom.md", "Letter of Motivation", ws, templates_dir,
                        max_pages=max_pages or 2, program_name=program_name, applicant_name=applicant_name,
                    )
                )
        elif target == "study_plan":
            if doc != "all" or (program_dir / "study_plan.md").exists():
                results.append(
                    export_essay(
                        program_dir, "study_plan.md", "Study & Research Plan", ws, templates_dir,
                        max_pages=max_pages or 2, program_name=program_name, applicant_name=applicant_name,
                    )
                )
        elif target == "lor":
            if doc != "all" or (program_dir / "lor_data.json").exists() or (program_dir / "lor_brief.md").exists():
                results.append(export_lor_docx(program_dir, ws, templates_dir))
        else:
            raise ValueError(f"Unsupported doc target '{target}'")

    all_passed = bool(results) and all(r["passed"] for r in results)
    return {
        "program_slug": program_slug,
        "exported_count": len(results),
        "all_passed": all_passed,
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export and audit program documents (PDF/DOCX).")
    parser.add_argument("--program", required=True, help="Program slug under workspace/programs/.")
    parser.add_argument(
        "--doc",
        default="all",
        choices=["all", "cv", "sop", "lom", "study_plan", "lor"],
        help="Document type to export.",
    )
    parser.add_argument("--workspace", type=Path, default=ROOT_DIR / "workspace")
    parser.add_argument("--templates", type=Path, default=TEMPLATES_DIR)
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args(argv)

    try:
        report = export_program_docs(
            args.program,
            doc=args.doc,
            workspace_dir=args.workspace,
            templates_dir=args.templates,
            max_pages=args.max_pages,
        )
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
