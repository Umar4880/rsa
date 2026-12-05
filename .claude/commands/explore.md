---
description: Discovers and verifies scholarships/programs globally or by scope (e.g. Erasmus Mundus, Germany DAAD, MSCA PhD) and updates seen_programs.json and shortlist.json.
argument-hint: "[scope]"
---

# /explore [scope] — Scoped or Global Program Discovery

Follow `skills/scholarship-search/SKILL.md` and `knowledge/source_trust_policy.md`.

## Steps
1. **Load Profile & Cache:**
   - Read `workspace/profile/student_profile.yaml` (target degree, preferred tracks, fields, regions, funding requirement) and check `workspace/tracking/institution_research/` for cached notes within 30-day TTL.
   - Check `workspace/tracking/seen_programs.json` via `tools/scrape_state.py list` to avoid duplicating already-evaluated candidates.
2. **Official-Domain Search & Fetch:**
   - Use search queries tailored to `[scope]` (or global profile goals if omitted) to locate official calls.
   - Delegate official-page fetching and sanitization to the read-only `program-fetcher` subagent (which runs `tools/fetch_page.py` + `tools/posting_guard.py`).
   - Reject Tier 2 aggregator blogs unless verified directly on a Tier 1 official institution/consortium URL.
3. **Deduplicate & Register:**
   - For each verified program, register it in `workspace/tracking/seen_programs.json`:
     ```bash
     uv run python tools/scrape_state.py --state workspace/tracking/seen_programs.json add --institution "<INST>" --program "<PROG>" --url "<URL>" --http-status 200
     ```
   - Record both `scholarship_deadline` and `self_funded_deadline` (or `null`), `degree_track` (`taught_masters` or `research_phd`), `source_url`, `last_verified_date`, and extracted `funding` (`coverage_type`, `stipend_monthly`, `currency`, `tuition_waived`) plus live official visa living baseline (`estimated_living_cost_monthly`).
4. **Shortlist Sync & Dashboard:**
   - Add promising candidates to `workspace/tracking/shortlist.json` (preliminary gates & scores), then run:
     ```bash
     uv run python tools/rank_state.py --shortlist workspace/tracking/shortlist.json --profile workspace/profile/student_profile.yaml --write
     uv run python tools/validate_workspace.py --workspace workspace
     uv run python tools/render_dashboard.py --workspace workspace
     ```
   - Present ranked candidates and suggest `/deep-dive <program-slug>` for top picks.
