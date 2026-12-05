---
description: Extracts student documents from workspace/documents/ and conducts a structured interview to populate student_profile.yaml and master_cv.md.
---

# /interview — Student Intake & Document Extraction

Follow `skills/document-parser/SKILL.md`.

## Steps
1. **Extract Raw Documents (Read-Only):**
   - Scan `workspace/documents/` with:
     ```bash
     uv run python tools/extract_docs.py --input workspace/documents
     ```
   - Never modify or delete any file in `workspace/documents/`.
2. **Parse Grounded Evidence:**
   - Extract GPA (`gpa_raw` verbatim + normalized equivalents per `knowledge/gpa_conversion_rules.md`), credits/ECTS, coursework, thesis, projects, work/research history, publications, honors, and language/GRE test scores.
3. **Conduct Targeted Gap Interview:**
   - Group any missing required fields from `schemas/student_profile.schema.json` (citizenship, dual nationality, residency country, Erasmus country category, 12-month residency history, expected graduation date, target degree/track/intakes/fields/regions, `required_funding_level`) and ask the student cleanly in one structured prompt.
4. **Persist & Validate Ground Truth:**
   - Write `workspace/profile/student_profile.yaml` and `workspace/profile/master_cv.md`.
   - Validate immediately:
     ```bash
     uv run python tools/validate_workspace.py --file workspace/profile/student_profile.yaml --schema student_profile
     ```
   - Report extracted summary, normalized GPA/ECTS notes, language test 2-year expiry warnings, and suggest `/explore` next.
