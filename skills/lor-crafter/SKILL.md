---
name: lor-crafter
description: Rules for third-person Letters of Recommendation (LOR), referee brag sheets, and multi-referee evidentiary differentiation synchronized with workspace/tracking/recommenders.json.
---

# LOR Crafter & Referee Coordination Playbook

Use this playbook during `/lor <program>`.

## 1. Global Ledger Sync First (`recommenders.json`)
- Always read `workspace/tracking/recommenders.json` before drafting any LOR brief or letter.
- Enforce each referee's `max_load_limit` (default 5 active programs). Warn if a professor is overloaded and propose redistributing across backup referees.
- Record every assignment's `upload_deadline`, `submission_method` (`portal_link | email_upload | student_upload`), `angle_for_program`, and `status`.

## 2. Multi-Referee Evidentiary Differentiation
When a program requires 2 or 3 letters, **never repeat the same bullet points across referees**. Assign distinct evidentiary angles:
- **Thesis / Research Advisor:** Research independence, problem formulation, experimental troubleshooting, manuscript writing, resilience when hypotheses fail.
- **Course Professor:** Conceptual mastery, analytical rigor, ranking in a specific advanced/prerequisite cohort (e.g., top 3 of 85 students in Distributed Systems), oral/exam clarity.
- **Industry / Engineering Manager:** Production system ownership, cross-team execution, code quality, shipping under deadlines, mentoring junior peers.

## 3. Third-Person Credibility & Anti-Ghostwriting Rules
- Write in the referee's natural academic/professional voice (third-person evaluation: *"In my 12 years supervising undergraduate theses..."* rather than copying the student's SOP phrases verbatim).
- Ground every claim in concrete shared observations (course code, semester, lab project, repository, or deliverable) that the referee actually supervised.
- Separate `workspace/programs/<slug>/lor_brief.md` into:
  1. **Referee Summary & Brag Sheet** (bulleted reminders of dates, courses/projects supervised, grades, and program deadlines).
  2. **Optional Draft Letter Body** (clearly formatted with metadata fields `Recommender Name`, `Recommender Title`, `Institution`, `Applicant Name`, `Program Name`, `Salutation`, `Closing` so `tools/export_docs.py` can populate `templates/lor/institutional_lor.docx` cleanly if the referee requests a draft).
- Validate `workspace/tracking/recommenders.json` via `tools/validate_workspace.py` and refresh `tools/render_dashboard.py`.
