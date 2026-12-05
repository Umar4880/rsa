---
description: Generates tailored structured cv_data.json (validated against cv_data.schema.json) and cv.md preview for a target program.
argument-hint: "<program>"
---

# /cv `<program>` — Structured Tailored CV Generation

Follow `skills/cv-builder/SKILL.md`.

## Steps
1. **Load Ground Truth & Program Requirements:**
   - Read `workspace/profile/student_profile.yaml`, `workspace/profile/master_cv.md`, and `workspace/programs/<program-slug>/overview.md` (and `supervisors.md` if present).
2. **Select Style & Page Cap:**
   - Choose `europass` (default for EMJM), `academic_research` (default for PhDs/research MSc), or `tabular` (default for DACH/DAAD) per official program guidance.
   - If `style == "europass"`, check `workspace/documents/cv/` for `photo_*` / `headshot_*` and set `personal.photo_path`. Require a **white- or transparent-background upper-area portrait photo with clear face visible** (if missing, notify the student to add it before `/export`).
3. **Write Structured Data + Preview Only:**
   - Never write `.typ`, `.tex`, or `.docx` markup.
   - Generate `workspace/programs/<program-slug>/cv_data.json` strictly conforming to `schemas/cv_data.schema.json`, using ASCII `-` for all date ranges (`YYYY-MM - YYYY-MM`).
   - Generate `workspace/programs/<program-slug>/cv.md` mirroring `cv_data.json` cleanly for human review.
4. **Validate:**
   ```bash
   uv run python tools/validate_workspace.py --file workspace/programs/<program-slug>/cv_data.json --schema cv_data
   ```
   - Update `checklist.md` CV row to `in_progress` (or `ready` after `/export`).
