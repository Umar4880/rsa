---
name: cv-builder
description: Tailors workspace/master_cv.md into schema-validated cv_data.json (europass, academic_research, or tabular) and cv.md preview without ever writing raw Typst or LaTeX markup.
---

# CV Builder Playbook

Use this playbook during `/cv <program>`.

## 1. Strict Separation of Data vs. Presentation
- **Never** write `.typ`, `.tex`, or `.docx` XML files when building a CV.
- Output **only**:
  1. `workspace/programs/<slug>/cv_data.json` validated against `schemas/cv_data.schema.json`.
  2. `workspace/programs/<slug>/cv.md` (clean human-readable Markdown preview matching `cv_data.json` 1:1).

## 2. Selecting Style & Page Limits
Check `workspace/programs/<slug>/overview.md` first:
- **`europass`**: Default for Erasmus Mundus Joint Masters (EMJM) and EU/public fellowships unless consortium specifies otherwise.
- **`academic_research`**: Default for funded PhDs, research Master's, ETH/EPFL/UK/North American research programs (publications-first ordering).
- **`tabular`**: Default for DACH (Germany, Austria, Switzerland) universities and DAAD applications.
- Respect official `page_limit` (typically `2` pages; `1` page if strictly mandated).

## 3. Tailoring Rules (Zero Fabrication)
1. **Source Grounding:** Every degree, GPA, job title, lab name, date, metric, paper, and skill must originate from `workspace/student_profile.yaml` and `workspace/master_cv.md`.
2. **ASCII Date Hyphens:** Format all `start_date`, `end_date`, and `date` fields using `YYYY-MM` and ASCII hyphen `-` (e.g., `"2024-09 - 2025-05"`), never Unicode en-dash `–` or em-dash `—`.
3. **Relevance Ordering:** Prioritize projects, coursework, and research bullets matching the program's tracks and keywords; prune off-topic details to fit `page_limit` cleanly without compressing font sizes or leaving layout holes.
4. **Raw + Converted GPA:** Display raw transcript GPA first (`3.82 / 4.00`), optionally followed by Bavarian equivalent if targeting Germany/EU.

## 4. Validation
```bash
uv run python tools/validate_workspace.py --file workspace/programs/<slug>/cv_data.json --schema cv_data
```
