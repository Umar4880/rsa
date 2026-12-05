---
description: Runs deterministic deadline sweep, 48-hour URL freshness check, referee status audit, and regenerates shortlist.md and tracker.csv.
---

# /tracker — Deadline Sweep & Readiness Dashboard

## Steps
1. **Run Deterministic Sweep & Validation:**
   ```bash
   uv run python tools/rank_state.py --shortlist workspace/tracking/shortlist.json --profile workspace/profile/student_profile.yaml --write
   uv run python tools/validate_workspace.py --workspace workspace
   uv run python tools/render_dashboard.py --workspace workspace
   ```
2. **Inspect Sweep Diagnostics:**
   - Flag any programs in `urgent_deadlines` (<= 30 days to `scholarship_deadline` or `self_funded_deadline`).
   - Flag any programs in `stale_urls` (> 48h since `url_last_checked_at`) and recommend re-verifying via `/deep-dive` or `program-fetcher`.
   - Flag any `disqualified` programs (`overall_gate == "FAIL"`), e.g., expiring 2-year IELTS/TOEFL scores.
   - Check `workspace/tracking/recommenders.json` for pending referee reminders or overloaded professors.
3. **Summarize Action Queue:**
   - Present the top urgent actions and point to the auto-generated [shortlist.md](workspace/tracking/shortlist.md) and [tracker.csv](workspace/tracking/tracker.csv) (never edit those two view files manually).
