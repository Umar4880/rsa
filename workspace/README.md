# Student Workspace (`workspace/`)

This directory holds your **private application state** and **uploaded source documents**. Everything in `workspace/` is gitignored except this guide, [`documents/README.md`](documents/README.md), and `.gitkeep` folder placeholders.

The workspace is organised into **5 clean folders**:

```text
workspace/
├── documents/                  ← [YOU] Raw read-only uploads
├── profile/                    ← [/interview, /evaluate, /pivot]
├── tracking/                   ← [/explore, /tracker, /lor global state]
├── programs/<program-slug>/    ← [/deep-dive, /evaluate <p>, /supervisor, /cv, /draft, /lor, /export, /mock-interview]
└── custom_templates/           ← [/add-template]
```

---

## 1. Where You Upload Your Own Files (`documents/` — Read-Only Input)

Drop your raw files (CV, portrait photo, transcripts, diplomas, score reports, certificates) inside **`workspace/documents/`**. Read [`documents/README.md`](documents/README.md) for supported formats, subfolder layout, and file-naming constraints.

```text
workspace/documents/
├── language/      ← IELTS, TOEFL, Duolingo, GRE score reports
├── letters/       ← your OWN existing SOP/LOM/LOR drafts (reference only)
├── cv/            ← existing CV/LinkedIn export + portrait photo for Europass CV
├── diplomas/      ← degree certs, transcripts, matric / secondary school
├── awards/        ← honours, Dean's lists, scholarships, fellowships
├── certificates/  ← course certs, training, professional certifications
└── projects/      ← project reports, thesis abstracts, preprints
```

> [!IMPORTANT]
> `workspace/documents/` is **strictly read-only** to RSA. The agent reads from `workspace/documents/` via `tools/extract_docs.py` and never modifies, renames, or deletes your uploaded files.

---

## 2. Where AI-Generated & Tracked Files Live

| Path | Created By | Purpose |
|---|---|---|
| `profile/student_profile.yaml` | `/interview` | Structured demographics, citizenship, education, GPA, and language/GRE scores |
| `profile/master_cv.md` | `/interview` | Unabridged master repository of all projects, research, jobs, coursework, and awards |
| `profile/global-profile-eval.md` | `/evaluate` | Global GPA, ECTS, and 2-year language-test readiness audit |
| `profile/pivot-plan.md` | `/pivot` | Contingency & fallback track plan after rejections or expired scores |
| `tracking/seen_programs.json` | `/explore` | Deduplication and fetch-health ledger (`tools/scrape_state.py`) |
| `tracking/shortlist.json` | `/explore`, `/deep-dive`, `/evaluate` | System of record for tracked programs, hard gates, `Fraction` scores, and dual deadlines |
| `tracking/recommenders.json` | `/lor` | Global referee workload, evidentiary angles, and upload deadline ledger |
| `tracking/shortlist.md` & `tracking/tracker.csv` | `tools/render_dashboard.py` (`/tracker`) | **Auto-generated read-only views** (never edit manually) |
| `tracking/institution_research/` | `/deep-dive`, `/supervisor` | 30-day TTL cached JSON notes on consortia, departments, and labs |
| `programs/<program-slug>/` | `/deep-dive`, `/cv`, `/draft`, `/lor`, `/export` | Per-program `overview.md`, `checklist.md`, `evaluation.md`, `supervisors.md`, `cv_data.json`, `cv.md`, `sop.md`, `lom.md`, `study_plan.md`, `lor_brief.md`, `interview_prep.md`, and `final_exports/` |
| `custom_templates/` | `/add-template` | Optional user `.typ`, `.tex`, or `.docx` overrides (`cv/`, `essay/`, `lor/`) + `ACTIVE-TEMPLATE` |
