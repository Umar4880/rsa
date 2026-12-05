---
description: Discovers and verifies target labs/PIs, recent papers, and drafts tailored academic cold emails and follow-ups.
argument-hint: "<program>"
---

# /supervisor `<program>` — Lab/PI Matching & Outreach Drafts

Follow `skills/academic-outreach/SKILL.md`.

## Steps
1. **Load Student Research Profile:**
   - Read `workspace/profile/student_profile.yaml`, `workspace/profile/master_cv.md`, and `workspace/programs/<program-slug>/overview.md`.
2. **Verify Faculty & Recent Papers (Tier 1 Only):**
   - Check `workspace/tracking/institution_research/` for cached department/lab records (<30 days old).
   - Otherwise, fetch official university department/lab pages via `tools/fetch_page.py` + `tools/posting_guard.py` (or delegate to `program-fetcher`). Never fabricate paper titles, venues, or grants.
3. **Rank 3–5 Best-Fit PIs & Draft Emails:**
   - Score overlap by active hiring signals, methodological match, and research stack.
   - Write `workspace/programs/<program-slug>/supervisors.md` containing:
     - Verified PI table (Name, Title, Lab, Official Profile URL, Verified Recent Papers, Overlap Rationale).
     - Tailored 150–220 word cold-email draft per PI referencing a specific verified paper/project and attaching tailored CV only.
     - 10–14 day polite follow-up template per PI.
4. **Cache & Link:**
   - Save department/lab facts to `workspace/tracking/institution_research/<institution-slug>.json` with `verified_date`.
   - Note that `/draft <program-slug>` and `/evaluate <program-slug>` can now cite these verified labs/PIs.
