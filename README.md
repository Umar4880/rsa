<h1 align="center">RSA: Research Scholarship Assistant</h1>
<p align="center">
  <strong>An AI-powered local framework and plugin to evaluate student profiles, discover global scholarships, and craft tailored SOPs, LOMs, LORs, and Europass CVs.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-2A9D8F?style=flat" alt="Python 3.11+" height="20">
   
  <img src="https://img.shields.io/badge/runtime-uv_%2B_Typst_%2B_PyMuPDF-1B4965?style=flat" alt="uv + Typst + PyMuPDF" height="20">
   
  <img src="https://img.shields.io/badge/platform-macOS|Windows|Linux-1B4965?style=flat" alt="Platform: macOS | Windows | Linux" height="20">
   
  <img src="https://img.shields.io/badge/scoring-exact_Fraction-E9C46A?style=flat" alt="Exact Fraction Scoring" height="20">
   
  <a href="SECURITY.md"><img src="https://img.shields.io/badge/firewall-robots_%2B_posting__guard-2A9D8F?style=flat" alt="Prompt-Injection Firewall" height="20"></a>
</p>

A deterministic research-scholarship and graduate-admissions workspace. Extract your transcripts, verify official calls through a prompt-injection firewall, score fit with binary gates and exact fractions, draft with a two-pass committee audit, and export layout-verified Typst PDFs and DOCX recommendation drafts.

<p align="center">
  <img src="assets/readme/hero.svg" alt="Research & Scholarship Assistant (RSA) — Deterministic graduate, Erasmus Mundus, and funded PhD application framework." width="100%">
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a>
     
  <a href="#uploading-your-documents"><b>Documents</b></a>
     
  <a href="#commands"><b>Commands</b></a>
     
  <a href="#how-drafting-scoring--export-work"><b>Architecture</b></a>
     
  <a href="#customization"><b>Customization</b></a>
     
  <a href="SETUP.md"><b>Setup guide</b></a>
     
  <a href="SECURITY.md"><b>Security</b></a>
</p>

> [!NOTE]
> **Zero-Fabrication & Read-Only Input Contract:** RSA never invents grades, dates, publications, test scores, or PI citations. Every claim in your CV, SOP/LOM, LOR brief, and outreach email traces to `workspace/profile/student_profile.yaml`, `workspace/profile/master_cv.md`, immutable files in `workspace/documents/`, or verified Tier-1 official calls.

---

## What RSA Does

RSA guides applicants through the complete lifecycle of **Erasmus Mundus Joint Masters (EMJM)**, **national fellowships** (DAAD, Eiffel, Swiss Excellence, Chevening), and **funded PhD / MSCA positions** with deterministic Python state management and clean separation between structured data and document rendering:

<p align="center">
  <img src="assets/readme/pipeline.svg" alt="RSA Dual-Track Metro Workflow: Taught Masters (EMJM) and Research PhD paths converging to /lor, /export, and /tracker" width="100%">
</p>

- **Pure-Python Single Runtime (`uv`):** Uses bundled `typst` and `pymupdf` (`fitz`) wheels—no Poppler binaries or LaTeX installation required for default PDF compilation and bounding-box layout audits.
- **Dual-Deadline & Track-Aware State:** Every shortlisted program in `workspace/tracking/shortlist.json` tracks both `scholarship_deadline` and `self_funded_deadline`, `degree_track` (`taught_masters` vs. `research_phd`), Tier-1 `source_url`, and `last_verified_date`.
- **Anti-Hallucination & Prompt-Injection Defense:** External web calls flow through `tools/fetch_page.py` (GET-only, SSRF-guarded, RFC 9309 `robots_check.py` per redirect hop, 10 MB cap) and `tools/posting_guard.py` before reaching any agent.

---

## Quick Start

### Prerequisites

| Requirement                                   | Role                                                                                    |
| --------------------------------------------- | --------------------------------------------------------------------------------------- |
| **[`uv`](https://docs.astral.sh/uv/)** | Manages Python 3.11+ and `.venv/` from `pyproject.toml`                             |
| **Python 3.11+**                        | Runs deterministic `tools/` scripts and `pytest`                                    |
| **Agent CLI / IDE**                     | Runs `.claude/commands/`, `.claude/agents/`, `skills/`, and `AGENTS.md`         |
| **XeLaTeX / LuaLaTeX** *(optional)*   | Needed **only** when registering a custom `.tex` template via `/add-template` |

### 1. Clone Privately & Sync Dependencies

> [!IMPORTANT]
> `workspace/` is gitignored via [`.gitignore`](.gitignore) so transcripts, test scores, and drafts stay local. If you mirror or push your own application state to GitHub, use a **private repository**. See [SETUP.md](SETUP.md#2-clone-safely-private-workspace-vs-public-fork).

```bash
git clone <repo-url>
cd research-scholarship-agent
uv sync
uv run pytest
```

### 2. Upload Your Raw Documents

Drop your transcripts, CV, language score reports, and certificates into the matching subfolder inside `workspace/documents/` before running `/interview`. RSA scans all subfolders recursively and **only asks interview questions for missing fields** — an empty folder means a full interactive interview.

> [!IMPORTANT]
> `workspace/documents/` is **strictly read-only** to RSA. The agent reads files via `tools/extract_docs.py` and **never modifies, renames, or deletes** anything you place there. AI-generated drafts and exports go into `workspace/programs/<slug>/final_exports/`, never back into `documents/`.

Name your files in lowercase `snake_case` with a recognisable prefix so RSA's parser classifies each document accurately:

```text
workspace/documents/
├── language/
│   ├── ielts_academic_report_2025.pdf          ← IELTS / TOEFL / Duolingo reports
│   └── gre_general_score_2025.pdf              ← GRE / GMAT / SAT reports
│
├── letters/
│   ├── sop_msc_cs_draft_nust_2025.pdf          ← your own existing SOP draft (reference only)
│   └── lor_prof_ali_nust_open_2025.pdf         ← an open reference letter you already hold
│
├── cv/
│   └── cv_master_amina_noor_2026.pdf
│
├── diplomas/
│   ├── matric_certificate_govt_school_2019.pdf
│   ├── hssc_marksheet_fbise_2021.pdf
│   ├── transcript_bsc_cs_nust_2025.pdf
│   └── degree_bsc_cs_nust_2025.pdf
│
├── awards/
│   └── award_deans_honor_nust_2024.pdf
│
├── certificates/
│   └── certificate_deep_learning_coursera_2024.pdf
│
└── projects/
    └── thesis_bsc_traffic_prediction_nust_2025.pdf
```

**Full naming rules, all prefixes, and subfolder guide →** [`workspace/documents/README.md`](workspace/documents/README.md)

### 3. Run the Guided Workflow

```text
/interview                        # Extract documents -> student_profile.yaml & master_cv.md
/evaluate                         # Global readiness, Bavarian/ECTS GPA & 2-year IELTS check
/explore Erasmus Mundus           # Discover & verify Tier-1 calls into seen_programs.json
/deep-dive erasmus-mundus-ediss   # Build overview.md, checklist.md & dual deadlines
/evaluate erasmus-mundus-ediss    # Evaluate 4 hard gates + exact Fraction fit score
/supervisor <program-slug>        # Match verified faculty labs/papers & draft cold emails
/cv erasmus-mundus-ediss          # Generate schema-validated cv_data.json & cv.md
/draft erasmus-mundus-ediss       # Two-pass Drafter + read-only Committee Reviewer audit
/lor erasmus-mundus-ediss         # Differentiated referee brag sheets & recommenders.json sync
/export erasmus-mundus-ediss      # Compile Typst PDFs / DOCX + verify_pdf + verify_layout
/tracker                          # 48h URL TTL sweep & regenerate shortlist.md / tracker.csv
```

---

## Uploading Your Documents

<p align="center">
  <img src="assets/readme/apply_loop.svg" alt="RSA Dual-Zone Verification Architecture: Untrusted Web Firewall and Read-Only Vault feeding Two-Pass Committee Review and Typst/PyMuPDF Audits" width="100%">
</p>

RSA's workspace is split into two clearly separated zones:

| Zone                                     | Path                     | Who Writes    | Purpose                                                                              |
| ---------------------------------------- | ------------------------ | ------------- | ------------------------------------------------------------------------------------ |
| **Your uploads (read-only input)** | `workspace/documents/` | **You** | Raw CV, transcripts, diplomas, score reports, certificates                           |
| **AI-generated state & drafts**    | rest of `workspace/`   | **RSA** | `student_profile.yaml`, `master_cv.md`, `shortlist.json`, `programs/<slug>/` |

### How `/interview` decides what to ask

```
workspace/documents/ has files?
        │
        ├── YES → extract_docs.py scans all subfolders recursively
        │          → RSA builds a draft profile from extracted text
        │          → /interview asks only for fields it cannot find
        │            (e.g. citizenship, 12-month residency history,
        │             target intake, funding constraints)
        │
        └── NO  → /interview runs a full interactive profile session
                   asking all fields from scratch
```

### Subfolder layout

```text
workspace/documents/
├── language/      ← IELTS, TOEFL, Duolingo, Cambridge, GRE/GMAT/SAT reports
├── letters/       ← your OWN existing SOP/LOM/LOR drafts (reference only)
├── cv/            ← existing CV or LinkedIn export
├── diplomas/      ← degree certs, transcripts, matric / secondary school
├── awards/        ← honours, Dean's lists, scholarships
├── certificates/  ← course certs, training, professional certifications
└── projects/      ← project reports, thesis abstracts, preprints
```

### File naming rules (summary)

Use lowercase `snake_case` with no spaces, no special punctuation, and no non-ASCII characters. Always start with a document-type prefix and include institution and year when you have multiple degree levels:

```text
<doc_type>_<level_or_subject>_<institution_or_board>_<year>.<ext>
```

| Prefix                                                      | Subfolder         | Documents it covers                                 |
| ----------------------------------------------------------- | ----------------- | --------------------------------------------------- |
| `ielts_`, `toefl_`, `duolingo_`, `cambridge_`       | `language/`     | Language proficiency score reports                  |
| `gre_`, `gmat_`, `sat_`, `score_`                   | `language/`     | Standardised test score reports                     |
| `sop_`, `lom_`, `ps_`                                 | `letters/`      | Your own existing SOP / LOM drafts (reference only) |
| `lor_`                                                    | `letters/`      | Existing open reference letters you already hold    |
| `cv_`, `resume_`                                        | `cv/`           | Existing CV or LinkedIn PDF export                  |
| `transcript_`, `marksheet_`, `dmc_`                   | `diplomas/`     | Semester or annual grade transcripts                |
| `diploma_`, `degree_`, `matric_`, `hssc_`, `ssc_` | `diplomas/`     | School or university degree certificates            |
| `award_`, `honor_`                                      | `awards/`       | Scholarships, Dean's lists, university honours      |
| `certificate_`                                            | `certificates/` | Course certificates, training, professional certs   |
| `project_`, `thesis_`, `preprint_`                    | `projects/`     | Project reports, thesis abstracts, preprints        |

**Supported formats:** `.pdf` (must have a selectable text layer — run OCR on scanned image-only PDFs), `.docx`, `.txt`, `.md`

> [!TIP]
> The [`workspace/documents/README.md`](workspace/documents/README.md) has the complete naming guide, the full prefix table, valid filename examples, and a list of ambiguous filenames to avoid. Read it once before your first upload.

> [!CAUTION]
> Never place AI-generated files (drafted SOPs, CVs, LOR briefs, or exported PDFs) inside `workspace/documents/`. Those go into `workspace/programs/<slug>/final_exports/` automatically via `/export`. Mixing them in confuses `extract_docs.py` and can contaminate your profile with self-referential content.

---

## Commands

Thirteen slash commands in `.claude/commands/` orchestrate the domain skills (`skills/`), static references (`knowledge/`), read-only subagents (`.claude/agents/`), and deterministic Python scripts (`tools/`):

| Command                                 | Purpose                                                                                                                       |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| **`/interview`**                | Parses `workspace/documents/` via `extract_docs.py` and interviews for missing profile fields                             |
| **`/explore [scope]`**          | Discovers official Tier-1 calls, deduplicates via NFKD + SHA-1 (`scrape_state.py`), updates shortlist                       |
| **`/deep-dive <program>`**      | Builds verified `overview.md` (official deadlines, extracted funding vs. live visa living-cost baseline) & `checklist.md` |
| **`/evaluate [program]`**       | Runs global readiness audit (`global-profile-eval.md`) or 5 binary gates + exact `Fraction` fit                           |
| **`/supervisor <program>`**     | Verifies faculty/lab pages & recent papers; drafts 150–220 word tailored cold emails & follow-ups                            |
| **`/cv <program>`**             | Generates schema-validated `cv_data.json` (`europass` \| `academic_research` \| `tabular`) & `cv.md`                |
| **`/draft <program>`**          | Two-pass Drafter + read-only `committee-reviewer` pass for SOP, LOM, and Study Plan                                         |
| **`/lor <program>`**            | Coordinates `recommenders.json` workload limits, multi-referee angle separation & `lor_brief.md`                          |
| **`/export <program>`**         | Compiles Typst/DOCX/custom-LaTeX outputs and enforces `verify_pdf.py` + `verify_layout.py`                                |
| **`/tracker`**                  | Runs deadline sweep, 48-hour URL freshness check, and regenerates `shortlist.md` & `tracker.csv`                          |
| **`/mock-interview <program>`** | Generates 4-round committee/PI defense prep (`interview_prep.md`) & interactive drill                                       |
| **`/pivot [reason]`**           | Handles rejections, expired test scores, or missed deadlines (`pivot-plan.md` + fallback tracks)                            |
| **`/add-template`**             | Registers user `.typ`, `.tex`, or `.docx` overrides inside `workspace/custom_templates/`                              |

---

## How Drafting, Scoring & Export Work

1. **Veto-First Binary Gates (`tools/rank_state.py`):**
   Evaluates `citizenship_residency`, `graduation_window`, `minimum_gpa`, `language_validity` (strictly enforcing the **2-year IELTS/TOEFL/Duolingo window** against the program deadline), and `funding_coverage` (comparing extracted `coverage_type` against `required_funding_level` and computing `(stipend_monthly - estimated_living_cost_monthly)` directly from live official student-visa baselines). Any `FAIL` vetoes ranking (`priority_tier = "disqualified"`).
2. **Exact `fractions.Fraction` Track Scoring:**
   - **`taught_masters` (e.g., Erasmus Mundus):** Academic Prerequisites `35%`, Mobility & Motivation `30%`, Projects & Experience `20%`, Language Profile `15%`.
   - **`research_phd`:** PI/Lab Alignment `40%`, Publications & Research Execution `30%`, Academic/GPA `20%`, Research Proposal `10%`.
3. **Strict Data vs. Presentation Separation (`tools/export_docs.py`):**
   - Built-in Typst CV layouts (`europass.typ`, `academic_research.typ`, `tabular.typ`), essay layout (`academic_essay.typ`), and editable Word LOR template (`institutional_lor.docx`) consume structured JSON/Markdown—agents never hand-write `.typ` or `.tex` during drafting.
   - Every exported PDF automatically passes `verify_pdf.py` (page cap, selectable literal text layer, ASCII `-` date hyphens) and `verify_layout.py` (PyMuPDF bounding-box scan catching `>100pt` whitespace holes, orphaned headings, and overflow).

---

## Customization

- **Custom Templates (`/add-template`):** Drop your `.typ`, `.tex`, or `.docx` file into `workspace/custom_templates/` and register it in `workspace/custom_templates/ACTIVE-TEMPLATE`. `export_docs.py` checks custom overrides before built-in `templates/`.
- **Static Domain Knowledge (`knowledge/`):** Timeless reference rules (`gpa_conversion_rules.md`, `source_trust_policy.md`) handle Bavarian/ECTS GPA math and official-domain verification; program rules, stipends, umbrella scheme policies, and student-visa living baselines are always fetched live per cycle during `/deep-dive`.
- **Deterministic Schemas (`schemas/`):** All structured workspace state validates against JSON Schema Draft 2020-12 via `tools/validate_workspace.py`.

---

## Repository Structure

<details>
<summary>Show full directory layout</summary>

```text
research-scholarship-agent/
├── .claude-plugin/plugin.json         # Plugin manifest mapping commands, skills & agents
├── .claude/
│   ├── settings.json                  # Pre-approved read/write/uv permissions & safety deny rules
│   ├── agents/                        # Read-only isolated subagents (program-fetcher, scholarship-scorer, committee-reviewer)
│   └── commands/                      # 13 student-facing slash workflows
├── assets/readme/                     # Original SVG hero, pipeline & architecture diagrams
├── skills/                            # 7 portable domain playbooks (document-parser .. academic-outreach)
├── knowledge/                         # GPA/ECTS conversion formulas & source-trust policy
├── schemas/                           # JSON Schemas (student_profile, shortlist, recommenders, cv_data)
├── templates/                         # Decoupled Typst (.typ), Word (.docx) & Markdown templates
├── tools/                             # 13 deterministic Python CLI/library modules
├── tests/                             # pytest suite + end-to-end Erasmus Mundus dry run
├── workspace/
│   ├── README.md                      # Upload system overview & workspace zone guide ← read this first
│   ├── documents/
│   │   ├── README.md                  # Naming constraints, subfolder guide & valid examples ← read before uploading
│   │   ├── language/                  # IELTS, TOEFL, Duolingo, GRE reports (gitignored)
│   │   ├── letters/                   # Your own existing SOP/LOM/LOR reference drafts (gitignored)
│   │   ├── cv/                        # Your CV / LinkedIn export (gitignored)
│   │   ├── diplomas/                  # Degree certs, transcripts, matric (gitignored)
│   │   ├── awards/                    # Honours, Dean's lists (gitignored)
│   │   ├── certificates/              # Course & training certificates (gitignored)
│   │   └── projects/                  # Project reports, thesis (gitignored)
│   ├── profile/                       # /interview, /evaluate, /pivot outputs
│   │   ├── student_profile.yaml       # Ground-truth applicant profile
│   │   ├── master_cv.md               # Master CV repository
│   │   ├── global-profile-eval.md     # Global readiness audit
│   │   └── pivot-plan.md              # Contingency & fallback plans
│   ├── tracking/                      # /explore, /tracker, /lor global state
│   │   ├── seen_programs.json         # Deduplication & fetch-health ledger
│   │   ├── shortlist.json             # Program tracking & scoring ledger
│   │   ├── recommenders.json          # Referee workload & angle ledger
│   │   ├── shortlist.md & tracker.csv # Auto-generated read-only views (never edit manually)
│   │   └── institution_research/      # Cached university & lab research notes
│   ├── programs/<slug>/               # Per-program artifacts: overview.md, cv_data.json, sop.md, lor_brief.md, final_exports/
│   └── custom_templates/              # User .typ/.tex/.docx overrides (cv/, essay/, lor/)
├── AGENTS.md                          # Canonical master instructions & tool contracts
├── CLAUDE.md                          # Thin @AGENTS.md import
├── SETUP.md                           # Detailed installation & onboarding guide
├── SECURITY.md                        # Threat model & private vulnerability reporting
├── CONTRIBUTING.md                    # Contribution rules & PR verification checklist
└── pyproject.toml                     # Single Python runtime manifest (uv)
```

</details>

---

## Contributing & Security

- Found a bug or want to add a built-in template, schema improvement, or test? See [CONTRIBUTING.md](CONTRIBUTING.md).
- Discovered a security vulnerability (SSRF, prompt-injection bypass, path traversal)? Report it **privately** per [SECURITY.md](SECURITY.md) — never open a public issue.

<p align="center">
  <img src="assets/readme/emblem.svg" alt="RSA Compass Emblem" width="110" margin="10">
  <sub><b>Research & Scholarship Agent (RSA)</b> — Verified facts. Zero fabrication. Submission-ready.</sub>
</p>
