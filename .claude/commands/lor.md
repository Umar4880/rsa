---
description: Coordinates referee brag sheets, third-person draft letters, and workload synchronization with workspace/tracking/recommenders.json.
argument-hint: "<program>"
---

# /lor `<program>` — Referee Brag Sheet & Ledger Sync

Follow `skills/lor-crafter/SKILL.md`.

## Steps
1. **Sync Global Recommender Ledger First:**
   - Read `workspace/tracking/recommenders.json` (initialize from `schemas/recommenders.schema.json` if missing).
   - Check each referee's active assignment count against `max_load_limit` (default 5). Warn before overloading any referee.
2. **Assign Differentiated Evidentiary Angles:**
   - Read `workspace/programs/<program-slug>/overview.md`, `workspace/profile/student_profile.yaml`, and `workspace/profile/master_cv.md`.
   - Ensure each assigned referee has a distinct focus (e.g., Thesis Advisor = research independence; Course Professor = analytical rigor; Manager = engineering execution).
3. **Generate `lor_brief.md` (and Optional Draft Context):**
   - Write `workspace/programs/<program-slug>/lor_brief.md` with:
     - Structured metadata block (`Recommender Name`, `Recommender Title`, `Institution`, `Department`, `Applicant Name`, `Program Name`, `Salutation`, `Closing`) compatible with `tools/export_docs.py` -> `templates/lor/institutional_lor.docx`.
     - Referee-specific brag sheet (exact course/project dates, verified metrics, submission method, and upload deadline).
     - Optional third-person draft letter body grounded strictly in shared observations.
4. **Validate & Refresh Dashboard:**
   ```bash
   uv run python tools/validate_workspace.py --workspace workspace
   uv run python tools/render_dashboard.py --workspace workspace
   ```
