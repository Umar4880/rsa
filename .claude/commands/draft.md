---
description: Two-pass Drafter + Committee Reviewer workflow for SOP, Letter of Motivation (LOM), and Study Plan.
argument-hint: "<program>"
---

# /draft `<program>` — Two-Pass Essay Drafting & Committee Audit

Follow `skills/essay-crafter/SKILL.md`.

## Steps
1. **Determine Required Essays:**
   - Read `workspace/programs/<program-slug>/overview.md`, `evaluation.md`, `supervisors.md` (if `research_phd`), `workspace/profile/student_profile.yaml`, and `workspace/profile/master_cv.md`.
   - Identify which documents are required: `sop.md` (Statement of Purpose), `lom.md` (Letter of Motivation), and/or `study_plan.md` (Mobility / Research Study Plan) along with exact word/page limits.
2. **Pass 1 — Drafter:**
   - Draft each required essay in authentic first-person prose grounded strictly in verified achievements, metrics, coursework, and official program tracks/PIs.
   - Stay within 90%–98% of stated word caps and use ASCII `-` for date ranges.
3. **Pass 2 — Adversarial Review (`committee-reviewer` Subagent):**
   - Invoke `.claude/agents/committee-reviewer.md` (read-only) against the draft and ground-truth files.
   - Resolve every `[BLOCKING: UNVERIFIED_CLAIM]`, `[FIX: NON_ASCII_DATE_DASH]`, word-cap issue, and committee critique.
   - Re-verify with `committee-reviewer` if substantial edits were required until verdict is `APPROVE`.
4. **Save & Update Checklist:**
   - Save final `sop.md`, `lom.md`, and/or `study_plan.md` inside `workspace/programs/<program-slug>/`.
   - Update `checklist.md` status (`in_progress` until `/export` PDF verification passes) and suggest `/export <program-slug>`.
