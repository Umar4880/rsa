# Student Documents Upload Guide (`workspace/documents/`)

Place your raw academic, language, and career documents in this folder **before running `/interview`**.

- If documents are present here, `/interview` extracts them via `tools/extract_docs.py` and **only asks interview questions for missing fields** (such as citizenship, 12-month residency history, target intakes, or funding constraints).
- If this folder is empty (or only contains these README files), `/interview` runs a full interactive profile interview instead.
- All files inside `workspace/documents/` (except README files) are **gitignored** and **strictly read-only** to RSA. RSA never modifies, renames, or deletes anything here.

---

## 1. Folder Structure

```text
workspace/documents/
├── language/      ← IELTS, TOEFL iBT, Duolingo, Cambridge, GRE/GMAT/SAT reports
├── letters/       ← your OWN existing drafts (SOP, LOM, LOR) for reference only
├── cv/            ← your existing CV or LinkedIn export
├── diplomas/      ← degree certificates, transcripts, matric / secondary school
├── awards/        ← honours, Dean's lists, scholarships, fellowships
├── certificates/  ← course certificates, training, professional certifications
└── projects/      ← project reports, thesis abstracts, preprints
```

> [!IMPORTANT]
> **`letters/` is for your own pre-written drafts only.**
> LOM, SOP, and LOR documents that RSA *generates* are written to
> `workspace/programs/<slug>/sop.md`, `lom.md`, and `lor_brief.md` — never here.
> Place a file in `letters/` only if you already wrote a draft yourself and want
> RSA to use it as reference material when creating a new, tailored version.

---

## 2. Supported File Formats

- `.pdf` — must contain a selectable text layer; run OCR on scanned image-only PDFs first
- `.docx` — paragraphs and grade tables are both extracted
- `.txt` and `.md`
- `.png`, `.jpg`, `.jpeg`, `.webp` — **only** for your portrait photo in `cv/` (`photo_` / `headshot_`, used in `europass` CVs; must be an upper-area portrait on a **white or transparent background** with **clear face visible**)

---

## 3. File Naming Constraints

Use lowercase **`snake_case`** ASCII filenames starting with a clear document-type prefix so RSA's parser classifies every document accurately:

```text
<doc_type>_<level_or_subject>_<institution_or_board>_<year>.<ext>
```

### Rules

1. **Allowed characters only:** lowercase letters `a-z`, digits `0-9`, and underscores `_` — pattern: `^[a-z0-9_]+\.(pdf|docx|txt|md)$`
2. **No spaces, punctuation, or non-ASCII characters.** Use `govt_school` not `Govt. School (Main)`.
3. **Always start with a recognisable document prefix** (see table below).
4. **Include institution and year** when you have multiple degree levels so secondary-school certificates are never confused with university GPA.

### Prefix → Subfolder Reference

| Prefix                                                      | Subfolder         | Documents it covers                                                    |
| ----------------------------------------------------------- | ----------------- | ---------------------------------------------------------------------- |
| `ielts_`, `toefl_`, `duolingo_`, `cambridge_`       | `language/`     | Language proficiency score reports                                     |
| `gre_`, `gmat_`, `sat_`, `score_`                   | `language/`     | Standardised test score reports                                        |
| `sop_`, `lom_`, `ps_`                                 | `letters/`      | Your own existing Statement of Purpose / Letter of Motivation drafts   |
| `lor_`                                                    | `letters/`      | Existing open reference / recommendation letters you already hold      |
| `cv_`, `resume_`                                        | `cv/`           | Existing CV or LinkedIn PDF export                                     |
| `photo_`, `headshot_`                                   | `cv/`           | Upper-area portrait for Europass CV (white/transparent BG, clear face) |
| `transcript_`, `marksheet_`, `dmc_`                   | `diplomas/`     | Semester or annual grade transcripts                                   |
| `diploma_`, `degree_`, `matric_`, `hssc_`, `ssc_` | `diplomas/`     | School or university degree certificates                               |
| `award_`, `honor_`                                      | `awards/`       | Scholarships, Dean's lists, university honours                         |
| `certificate_`                                            | `certificates/` | Course certificates, training, professional certs                      |
| `project_`, `thesis_`, `preprint_`                    | `projects/`     | Project reports, thesis abstracts, preprints                           |

---

## 4. Valid Filename Examples

```text
workspace/documents/
│
├── language/
│   ├── ielts_academic_report_2025.pdf
│   ├── toefl_ibt_score_report_2024.pdf
│   └── gre_general_score_2025.pdf
│
├── letters/
│   ├── sop_msc_cs_draft_nust_2025.pdf          ← your own SOP draft (RSA reads as reference)
│   ├── lom_erasmus_mundus_draft_2025.docx       ← your own LOM draft
│   └── lor_prof_ali_nust_open_2025.pdf          ← an open reference letter you already hold
│
├── cv/
│   └── cv_amina_noor_2026.pdf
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

### Avoid Filenames Like These

- `Scan001.pdf` or `document (1).pdf` — ambiguous type and level
- `My Final CV & Transcript!.pdf` — spaces and punctuation
- `SOP.pdf` — missing institution, program, and year
- `IELTS_REPORT.PDF` — uppercase; always use lowercase
- `certificate.pdf` — missing qualification level, institution, and year
