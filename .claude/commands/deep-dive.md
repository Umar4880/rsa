---
description: Builds a verified official program dossier (overview.md), document/attestation checklist (checklist.md), and shortlist entry for a target program.
argument-hint: "<program>"
---

# /deep-dive `<program>` — Official Dossier & Checklist

Follow `skills/scholarship-search/SKILL.md` and `templates/markdown/`.

## Steps
1. **Verify Live Official Call & Visa Baseline:**
   - Invoke the read-only `program-fetcher` subagent on the official call URL (or discover the Tier 1 URL for `<program>` first) using `tools/fetch_page.py` + `tools/posting_guard.py`.
   - Extract mandatory `funding` fields from the primary call (`coverage_type`, `stipend_monthly`, `currency`, `tuition_waived`, `source_url`, `last_verified_date`).
   - Look up the host country's current official student-visa financial proof requirement (e.g., Germany *Sperrkonto*, UKVI maintenance rules, national immigration baseline) via live web search and record `estimated_living_cost_monthly` (in the same `currency`) + `living_cost_source_url`.
   - Compute deterministic `program_key` and `program_slug` with `tools/program_key.py`.
2. **Generate Program Workspace Files:**
   - Create `workspace/programs/<program-slug>/` and `workspace/programs/<program-slug>/final_exports/`.
   - Populate `workspace/programs/<program-slug>/overview.md` following `templates/markdown/program_overview.md` (must include `source_url`, `last_verified_date`, `degree_track`, both `scholarship_deadline` and `self_funded_deadline`, extracted stipend vs. live official visa living-cost baseline, eligibility rules, required documents, and mobility tracks).
   - Populate `workspace/programs/<program-slug>/checklist.md` following `templates/markdown/checklist.md` using states `missing | in_progress | attested | ready`.
3. **Update State & Validate:**
   - Upsert the program entry in `workspace/tracking/shortlist.json` and update `workspace/tracking/seen_programs.json` status to `shortlisted`.
   - Cache reusable consortium/department facts in `workspace/tracking/institution_research/<slug>.json`.
   - Run `tools/validate_workspace.py` and `tools/render_dashboard.py`.
   - Recommend `/evaluate <program-slug>` next.
