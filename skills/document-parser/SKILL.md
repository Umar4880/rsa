---
name: document-parser
description: Extracts GPA, credits, IELTS/TOEFL/GRE scores, coursework, projects, and awards from student documents into structured workspace/profile/student_profile.yaml and workspace/profile/master_cv.md without fabricating missing fields.
---

# Document Parser Playbook

Use this playbook during `/interview` (and whenever new transcripts, CVs, or score reports are added to any subfolder inside `workspace/documents/`).

## 1. Strict Input Boundary
- **Never** modify, rename, or delete any file in `workspace/documents/` or its subfolders.
- Run deterministic extraction first:
  ```bash
  uv run python tools/extract_docs.py --input workspace/documents
  ```
- Inspect the extracted text, classified `doc_type`, and deterministic regex `signals` (`gpa_mentions`, `ielts_mentions`, `toefl_mentions`, `gre_mentions`, `ects_mentions`).
- Files in `workspace/documents/letters/` (pre-existing SOP, LOM, LOR drafts the student already wrote) are **reference material only** — extract tone, structure, and factual claims from them, but never copy sentences verbatim into new RSA-generated drafts.

## 2. Grounded Extraction Rules
1. **Transcripts & Marksheets:**
   - Extract `degree_level`, `degree_title`, `field_of_study`, `institution`, `country`, `start_date`, `graduation_date` (or expected date), and `status` (`completed` vs. `in_progress`).
   - Record `gpa_raw` (`value`, `scale`, `grading_system`) **verbatim** from the document.
   - Compute `gpa_normalized` (`scale_4_0`, `bavarian_grade`, `ects_grade`, `percentage`) strictly using `knowledge/gpa_conversion_rules.md`. Always record the institutional passing cutoff `N_min` used for the Bavarian formula; if `N_min` is unverified, ask the student before finalizing.
   - Extract `credits_completed`, `credits_total_required`, `credits_system`, and key technical/prerequisite courses (`relevant_coursework`).
2. **Language & Standardized Test Reports:**
   - Extract `test_type`, `overall_score`, `subscores` (L/R/W/S or Q/V/AWA), `test_date` (`YYYY-MM-DD`), and `cefr_level`.
   - For `IELTS`, `TOEFL_iBT`, and `Duolingo`, note the strict **2-year validity window** (`test_date + 2 years`). Flag tests expiring before target intakes.
3. **Existing CVs, Awards & Certificates:**
   - Populate `workspace/profile/master_cv.md` with **every** verified project, research assistantship, publication/preprint, work role, honor, and technical skill—keeping exact dates (`YYYY-MM` with ASCII `-`), supervisor names, metrics, and DOIs/links.

## 3. Anti-Hallucination & Gap Interview Protocol
- Never infer or guess missing fields (e.g., citizenship, dual nationality, 12-month residency history, expected graduation date, target intake, budget/funding constraints).
- List every missing required field from `schemas/student_profile.schema.json` and ask targeted, grouped questions to the user.
- After writing `workspace/profile/student_profile.yaml`, validate it immediately:
  ```bash
  uv run python tools/validate_workspace.py --file workspace/profile/student_profile.yaml --schema student_profile
  ```
