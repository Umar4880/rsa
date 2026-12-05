---
name: profile-rubric
description: Evaluates binary eligibility hard gates (citizenship, graduation window, GPA, 2-year language validity) and computes exact Fraction weighted scores by degree_track via tools/rank_state.py.
---

# Profile & Scholarship Rubric Playbook

Use this playbook during `/evaluate`, `/deep-dive`, `/pivot`, and inside `.claude/agents/scholarship-scorer.md`.

## 1. Two-Stage Evaluation Architecture

### Stage A: Binary Hard Gates (Veto First)
Evaluate all 5 gates against `workspace/profile/student_profile.yaml` and official call requirements:
1. **`citizenship_residency`:** Check allowed/excluded nationalities, dual citizenship declarations, and any live-verified parent-scheme quotas, 12-month residency/mobility rules, or prior-award restrictions recorded in `overview.md`.
2. **`graduation_window`:** Check actual or expected `graduation_date` against program degree-completion cutoff (must graduate prior to enrollment or application cutoff as stated in the official call).
3. **`minimum_gpa`:** Compare normalized GPA (`scale_4_0` or `bavarian_grade` per `knowledge/gpa_conversion_rules.md`) against official minimum grade. Use `FLAG` if conversion relies on an unverified institutional passing cutoff `N_min` or sits within 0.10 of the threshold.
4. **`language_validity`:** Enforce the **2-year validity check** for `IELTS`, `TOEFL_iBT`, and `Duolingo` against the target `scholarship_deadline` (or `self_funded_deadline`). Any expired test receives `FAIL`; expiry within 30 days receives `FLAG`.
5. **`funding_coverage`:** Compare program `funding.coverage_type` against the student's `target_goals.required_funding_level` (e.g., `"full_funding"` rejects `"tuition_only"`/`"self_funded"` as `FAIL` and flags `"tuition_plus_partial"` as `FLAG`), and compute `(stipend_monthly - estimated_living_cost_monthly)` against the live official student-visa maintenance baseline (`FLAG` if `net_sufficiency == "deficit"`).
- **Veto Rule:** Any single `FAIL` sets `overall_gate = "FAIL"` and `priority_tier = "disqualified"`.

### Stage B: Parameterized Weighted Scoring (`fractions.Fraction`)
Assign raw `0–100` subscores grounded strictly in documented evidence, then run `tools/rank_state.py` to compute exact `Fraction` scores:
- **`taught_masters` (e.g., Erasmus Mundus):**
  - `academic_prerequisites` (**35%**): Bachelor's ECTS/credit alignment in core subjects + normalized GPA strength.
  - `mobility_motivation` (**30%**): Coherence of multi-country consortium mobility + clarity of post-master's career/research trajectory.
  - `projects_experience` (**20%**): Capstone, research assistantships, internships, open-source/engineering output.
  - `language_profile` (**15%**): IELTS/TOEFL margins above cutoff + secondary European languages / international exposure.
- **`research_phd`:**
  - `pi_lab_alignment` (**40%**): Direct overlap between student's methods/thesis and target PI's recent papers and funded lab grants.
  - `publications_execution` (**30%**): First-author/co-author papers, preprints, reproducible codebases, independent lab work.
  - `academic_gpa` (**20%**): Degree standing, class rank, rigorous quantitative coursework.
  - `research_proposal` (**10%**): Feasibility, novelty, and methodological clarity of the proposed PhD research plan.

## 2. Persistence & Dashboard Sync
- Update `workspace/tracking/shortlist.json`, then run:
  ```bash
  uv run python tools/rank_state.py --shortlist workspace/tracking/shortlist.json --profile workspace/profile/student_profile.yaml --write
  uv run python tools/validate_workspace.py --workspace workspace
  uv run python tools/render_dashboard.py --workspace workspace
  ```
