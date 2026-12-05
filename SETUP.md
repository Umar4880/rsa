# Setup Guide — Research & Scholarship Agent (RSA)

Complete installation, workspace initialization, template customization, and upstream update guide for **RSA (`research-scholarship-agent`)**.

---

## 1. Prerequisites

| Tool | Required? | Purpose |
|---|---|---|
| **[`uv`](https://docs.astral.sh/uv/)** (`>= 0.5`) | Required | Single-runtime dependency manager & virtual environment (`pyproject.toml` + `.venv/`) |
| **Python 3.11+** | Required (managed via `uv`) | Executes all deterministic `tools/` scripts and `pytest` suite |
| **Git & GitHub CLI (`gh`)** | Recommended | Keeps your personal `workspace/` safely in a private repo or gitignored locally |
| **Typst & PyMuPDF** | Auto-installed by `uv sync` | Pure-Python wheels bundle the Typst PDF compiler and PyMuPDF layout auditor — **zero Poppler or LaTeX installation required** |
| **XeLaTeX / LuaLaTeX** | Optional | Triggered **only** if you register a custom `.tex` template via `/add-template` |

---

## 2. Clone Safely (Private Workspace vs. Public Fork)

`workspace/` is explicitly listed in [`.gitignore`](.gitignore) so your transcripts, passport metadata, GPA, test scores, and recommendation drafts are never committed by default. Even so, if you plan to push your customized configuration or logs to GitHub, **use a private copy** for your own applications:

```bash
# For personal scholarship & PhD applications (private repository):
gh repo clone <upstream-owner>/research-scholarship-agent
cd research-scholarship-agent
git remote rename origin upstream
gh repo create research-scholarship-agent --private --source=. --remote=origin --push
```

If you plan to **contribute improvements upstream**, fork publicly and never remove `workspace/` from `.gitignore`:

```bash
gh repo fork <upstream-owner>/research-scholarship-agent --clone
cd research-scholarship-agent
```

---

## 3. Install Dependencies & Verify Environment

RSA enforces a **single-runtime pure Python contract** via `uv`. Never run global `pip install`.

```bash
uv sync
uv run pytest
```

Expected result:
- `uv sync` installs `pymupdf`, `python-docx`, `docxtpl`, `typst`, `pyyaml`, `jsonschema`, and `pytest` into `.venv/`.
- `uv run pytest` passes all deterministic tests (`posting_guard`, `rank_state`, `scrape_state`, `export_docs`, `schemas`, web/PDF tools, and the Erasmus Mundus end-to-end dry run).

---

## 4. Prepare `workspace/documents/`

Drop your raw source files into the matching subfolder inside `workspace/documents/` before running `/interview`. `tools/extract_docs.py` scans all subfolders recursively:

```text
workspace/documents/
├── language/
│   ├── ielts_academic_report_2025.pdf      ← IELTS / TOEFL / Duolingo reports
│   └── gre_general_score_2025.pdf          ← GRE / GMAT / SAT reports
│
├── letters/
│   ├── sop_msc_cs_draft_uni_year.pdf       ← your own existing SOP/LOM draft (reference only)
│   └── lor_prof_name_uni_open_year.pdf     ← open reference letter you already hold
│
├── cv/
│   └── cv_your_name_2026.pdf               ← existing CV or LinkedIn export
│
├── diplomas/
│   ├── matric_certificate_board_year.pdf   ← secondary school certificate
│   ├── hssc_marksheet_board_year.pdf       ← higher secondary transcript
│   ├── transcript_bsc_field_uni_year.pdf   ← bachelor's official transcript
│   └── degree_bsc_field_uni_year.pdf       ← bachelor's degree certificate
│
├── awards/
│   └── award_deans_honor_uni_year.pdf
│
├── certificates/
│   └── certificate_course_provider_year.pdf
│
└── projects/
    └── thesis_bsc_topic_uni_year.pdf
```

> [!IMPORTANT]
> `workspace/documents/` and all its subfolders are **strictly read-only** to all RSA tools, subagents, and slash commands. Never expect RSA to rename, edit, or delete files inside `workspace/documents/`.

See [`workspace/documents/README.md`](workspace/documents/README.md) for the full naming rules, prefix table, and valid filename examples.

---

## 5. Run the First-Time Workflow

1. **Build Your Ground-Truth Profile:**
   Run `/interview` (or extract text directly first with `uv run python tools/extract_docs.py --input workspace/documents`).
   RSA scans `workspace/documents/` and all its subfolders (`language/`, `letters/`, `cv/`, `diplomas/`, `awards/`, `certificates/`, `projects/`), creates `workspace/profile/student_profile.yaml` and `workspace/profile/master_cv.md`, validates against [`schemas/student_profile.schema.json`](schemas/student_profile.schema.json), and computes normalized GPA/ECTS equivalents per [`knowledge/gpa_conversion_rules.md`](knowledge/gpa_conversion_rules.md).
2. **Audit Global Readiness:**
   Run `/evaluate` to generate `workspace/profile/global-profile-eval.md` and catch language-score expiry issues (2-year IELTS/TOEFL rule) early.
3. **Discover & Verify Official Calls:**
   Run `/explore Erasmus Mundus` (or `/explore funded PhD machine learning Europe`), followed by `/deep-dive <program-slug>` on top matches.
4. **Score, Draft & Export:**
   Run `/evaluate <program-slug>`, `/supervisor <program-slug>` (for research tracks), `/cv <program-slug>`, `/draft <program-slug>`, `/lor <program-slug>`, and `/export <program-slug>`.
5. **Track Deadlines:**
   Run `/tracker` to refresh `workspace/tracking/shortlist.md` and `workspace/tracking/tracker.csv`.

---

## 6. Using Custom Templates (`/add-template`)

Built-in templates live in `templates/` (`europass.typ`, `academic_research.typ`, `tabular.typ`, `academic_essay.typ`, `institutional_lor.docx`). To override any of them without modifying tracked repository templates:

1. Place your `.typ`, `.tex`, or `.docx` layout inside `workspace/custom_templates/`.
2. Run `/add-template` or create `workspace/custom_templates/ACTIVE-TEMPLATE`:
   ```yaml
   cv: my_custom_cv.typ
   essay: my_custom_essay.typ
   lor: my_custom_lor.docx
   ```
3. Run `uv run python tools/export_docs.py --program <slug> --doc all`.

> [!NOTE]
> Custom `.tex` templates require `xelatex` or `lualatex` installed on `PATH` (TeX Live, MacTeX, or MiKTeX). Default `.typ` templates need no external LaTeX installation.

---

## 7. Workspace Validation & Troubleshooting

- **Validate all structured state files:**
  ```bash
  uv run python tools/validate_workspace.py --workspace workspace
  ```
- **Regenerate read-only dashboard views (`shortlist.md` & `tracker.csv`):**
  ```bash
  uv run python tools/render_dashboard.py --workspace workspace
  ```
- **PDF layout audit fails with `whitespace_holes` or `orphaned_headings`:**
  Trim verbose bullets in `workspace/programs/<slug>/cv_data.json` or shorten paragraphs in `sop.md` / `lom.md`, then re-run `tools/export_docs.py`. Never hand-edit generated PDFs or bypass `verify_pdf.py` / `verify_layout.py`.
- **URL flagged as stale (`>48h TTL`):**
  Re-run `/deep-dive <program-slug>` or inspect the official page via `tools/fetch_page.py` + `tools/posting_guard.py`.

---

## 8. Pulling Upstream Updates Safely

Because `workspace/` is gitignored and built-in customization overrides live in `workspace/custom_templates/`, pulling upstream updates should never overwrite your personal student data:

```bash
git fetch upstream
git checkout main
git merge upstream/main
uv sync
uv run pytest
```
