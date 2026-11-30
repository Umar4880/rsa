# Student Workspace (`workspace/`)

This directory holds your **private application state** and **uploaded source documents**. Everything in `workspace/` is gitignored except this guide and [`documents/README.md`](documents/README.md).

---

## 1. Where You Upload Your Own Files (Read-Only Input)

Drop your raw files (CV, transcripts, diplomas, score reports, certificates) inside:

- **`workspace/documents/`** — Read [`documents/README.md`](documents/README.md) for supported formats, subfolder layout, and file-naming constraints.

The documents folder is organised into category subfolders:

```text
workspace/documents/
├── language/      ← IELTS, TOEFL, Duolingo, GRE score reports
├── letters/       ← your OWN existing SOP/LOM/LOR drafts (reference only)
├── cv/            ← existing CV or LinkedIn export
├── diplomas/      ← degree certs, transcripts, matric, secondary school
├── awards/        ← honours, Dean's lists, scholarships, fellowships
├── certificates/  ← course certs, training, professional certifications
└── projects/      ← project reports, thesis abstracts, preprints
```

> [!IMPORTANT]
> `workspace/documents/` is **strictly read-only** to RSA. The agent reads from `workspace/documents/` via `tools/extract_docs.py` and never modifies, renames, or deletes your uploaded files.

---

## 2. Where AI-Generated & Tracked Files Live

Everything RSA extracts, scores, drafts, or compiles goes **outside** `documents/` into the folders below:

| Path                               | Created By                                                 | Purpose                                                                                                                                                                                                                       |
| ---------------------------------- | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `student_profile.yaml`           | `/interview`                                             | Structured demographics, citizenship, education, GPA, and language/GRE scores                                                                                                                                                 |
| `master_cv.md`                   | `/interview`                                             | Unabridged master repository of all projects, research, jobs, coursework, and awards                                                                                                                                          |
| `seen_programs.json`             | `/explore`                                               | Deduplication and fetch-health ledger (`tools/scrape_state.py`)                                                                                                                                                             |
| `shortlist.json`                 | `/explore`, `/deep-dive`, `/evaluate`                | System of record for tracked programs, hard gates, `Fraction` scores, and dual deadlines                                                                                                                                    |
| `recommenders.json`              | `/lor`                                                   | Global referee workload, evidentiary angles, and upload deadline ledger                                                                                                                                                       |
| `shortlist.md` & `tracker.csv` | `tools/render_dashboard.py` (`/tracker`)               | **Auto-generated read-only views** (never edit manually)                                                                                                                                                                |
| `evaluations/`                   | `/evaluate`, `/pivot`                                  | `global-profile-eval.md` and `pivot-plan.md`                                                                                                                                                                              |
| `institution_research/`          | `/deep-dive`, `/supervisor`                            | 30-day TTL cached JSON notes on consortia, departments, and labs                                                                                                                                                              |
| `custom_templates/`              | `/add-template`                                          | Optional user `.typ`, `.tex`, or `.docx` overrides + `ACTIVE-TEMPLATE`                                                                                                                                                |
| `programs/<program-slug>/`       | `/deep-dive`, `/cv`, `/draft`, `/lor`, `/export` | Per-program `overview.md`, `checklist.md`, `evaluation.md`, `cv_data.json`, `cv.md`, `sop.md`, `lom.md`, `study_plan.md`, `lor_brief.md`, `supervisors.md`, `interview_prep.md`, and `final_exports/` |
