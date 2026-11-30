---
description: Renders submission-ready PDFs/DOCX for a target program via tools/export_docs.py and runs automated page-cap, text-layer, and bounding-box layout audits.
argument-hint: "<program> [doc]"
---

# /export `<program>` — Render & Audit Submission Artifacts

## Steps
1. **Pre-Flight Schema Check:**
   - Ensure `workspace/programs/<program-slug>/cv_data.json` (and/or `sop.md`, `lom.md`, `study_plan.md`, `lor_brief.md`) exists and passes `tools/validate_workspace.py`.
2. **Run Deterministic Export Pipeline:**
   ```bash
   uv run python tools/export_docs.py --program <program-slug> --doc all
   ```
   (Or pass `--doc cv|sop|lom|study_plan|lor` when exporting a single artifact.)
   - `export_docs.py` resolves `workspace/custom_templates/ACTIVE-TEMPLATE` first, falls back to built-in `templates/`, compiles via Typst (or XeLaTeX/LuaLaTeX for custom `.tex`, or `docxtpl` for `.docx`), and automatically runs:
     - `tools/verify_pdf.py` (page cap, selectable literal text layer, ASCII date dashes)
     - `tools/verify_layout.py` (>100pt whitespace holes, orphaned headings, page overflow)
3. **Resolve Any Audit Failures:**
   - If `verify_pdf` or `verify_layout` fails, trim content in `cv_data.json` or Markdown essay (never edit generated PDFs or hand-write Typst/LaTeX markup) and re-run `tools/export_docs.py` until `all_passed: true`.
4. **Update Checklist:**
   - Mark verified artifacts as `ready` in `workspace/programs/<program-slug>/checklist.md` and report output paths under `workspace/programs/<program-slug>/final_exports/`.
