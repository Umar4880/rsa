---
description: Runs a global readiness audit or program-specific binary eligibility gate and weighted rubric evaluation.
argument-hint: "[program]"
---

# /evaluate `[program]` — Profile & Program Audit

Follow `skills/profile-rubric/SKILL.md`.

## Mode A: Global Profile Audit (no `<program>` argument)
1. Read `workspace/profile/student_profile.yaml`, `workspace/profile/master_cv.md`, and `knowledge/gpa_conversion_rules.md`.
2. Audit GPA competitiveness across regions, credit/ECTS sufficiency (180 vs. 240 ECTS), language test margins & 2-year expiry dates, research/publication readiness, and missing documents.
3. Write `workspace/profile/global-profile-eval.md` with actionable strengthening steps before deadlines.

## Mode B: Program-Specific Audit (`<program>` provided)
1. Ensure `workspace/programs/<program-slug>/overview.md` exists (run `/deep-dive` first if missing).
2. Invoke the read-only `scholarship-scorer` subagent to evaluate all 5 hard gates (`citizenship_residency`, `graduation_window`, `minimum_gpa`, `language_validity`, `funding_coverage`) and assign track-specific subscores (`taught_masters` or `research_phd`).
3. Persist updated gates/subscores to `workspace/tracking/shortlist.json`, then run:
   ```bash
   uv run python tools/rank_state.py --shortlist workspace/tracking/shortlist.json --profile workspace/profile/student_profile.yaml --write
   uv run python tools/validate_workspace.py --workspace workspace
   uv run python tools/render_dashboard.py --workspace workspace
   ```
4. Write `workspace/programs/<program-slug>/evaluation.md` using `templates/markdown/evaluation.md` with exact `Fraction` weighted score, gate evidence, gaps, and mitigations.
