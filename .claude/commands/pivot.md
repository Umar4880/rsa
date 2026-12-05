---
description: Handles rejection recovery, missed deadlines, or profile shifts by routing to backup tracks, self-funded options, and adjacent intakes.
argument-hint: "[reason]"
---

# /pivot `[reason]` — Rejection Recovery & Backup Track Routing

Follow `skills/profile-rubric/SKILL.md`.

## Steps
1. **Diagnose Trigger & State:**
   - Read `workspace/tracking/shortlist.json`, `workspace/profile/student_profile.yaml`, `workspace/profile/global-profile-eval.md` (if present), and `[reason]` (e.g., rejected by top choice, missed scholarship deadline, IELTS expired, GPA gate `FAIL`).
2. **Update Shortlist & Check Dual-Deadline Fallbacks:**
   - Update rejected/expired program statuses in `workspace/tracking/shortlist.json` (`rejected` or `withdrawn`).
   - Check remaining shortlisted programs for still-open `self_funded_deadline` windows (respecting `funding_requirement` and `max_tuition_budget_eur` in `student_profile.yaml`), adjacent national fellowships (`daad.de`, `campusfrance.org`, `studyinsweden.se`), or funded RA/PhD calls (`euraxess.ec.europa.eu`).
3. **Persist Pivot Plan & Refresh Dashboard:**
   - Write `workspace/profile/pivot-plan.md` detailing immediate backup applications, profile remediation (e.g., IELTS retake, preprint submission, ECTS bridging), and next-cycle timeline.
   - Re-run:
     ```bash
     uv run python tools/rank_state.py --shortlist workspace/tracking/shortlist.json --profile workspace/profile/student_profile.yaml --write
     uv run python tools/validate_workspace.py --workspace workspace
     uv run python tools/render_dashboard.py --workspace workspace
     ```
