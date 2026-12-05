---
name: academic-outreach
description: Protocols for verifying faculty labs, referencing specific recent papers, crafting high-signal cold emails to PIs, and managing structured follow-ups.
---

# Academic Outreach & Supervisor Matching Playbook

Use this playbook during `/supervisor <program>`.

## 1. Verified Faculty & Lab Discovery
- Only verify faculty profiles, lab pages, and open PhD/RA postings from Tier 1 official university domains via `tools/fetch_page.py` + `tools/posting_guard.py`.
- Cache verified department/lab findings in `workspace/tracking/institution_research/<institution-slug>.json` with `verified_date` (30-day TTL).
- Never guess or invent paper titles, venues, years, or co-authors—only cite publications directly verified on the PI's official lab page, Google Scholar/ORCID/DBLP link referenced by their university page, or Semantic Scholar/arXiv official pages.

## 2. Fit Scoring & Selection (Top 3–5 PIs)
Select 3–5 PIs per target program/department ranked by:
1. **Active Hiring Signal:** Explicit open PhD/MSc thesis call, active ERC/MSCA/DFG/NSF grant, or recent lab news.
2. **Methodological Overlap:** Direct intersection with the student's thesis, projects, or technical stack (not broad buzzwords like "AI").
3. **Seniority Mix:** Balance senior full professors (grant capacity) with active assistant/associate professors (hands-on mentorship and high hiring need).

## 3. Cold-Email Protocol (150–220 Words Max)
Every email draft in `workspace/programs/<slug>/supervisors.md` must follow this strict structure:
1. **Specific Subject Line:** e.g., `Prospective PhD Applicant (Fall 2027) — <Exact Topic> / <PI's Paper or Grant Keyword>` (never generic `"Respected Sir, Looking for PhD"`).
2. **Hook (2 sentences):** Who you are (degree, institution, GPA/ranking) + explicit connection to **one specific recent paper or open project** from the PI's lab, naming a concrete technical idea/limitation you noticed.
3. **Evidence (3–4 sentences):** Your closest 1–2 verified research projects/papers with concrete metrics and skills matching their lab's stack.
4. **Clear Ask (1–2 sentences):** Ask whether they are recruiting PhD/MSc thesis students for `<Intake>` and offer a 15-minute chat; attach tailored CV (`.pdf`) only—never attach bulky transcripts or unrequested zip archives on initial outreach.
5. **Follow-Up Cadence:** Draft one polite 1-paragraph follow-up scheduled **10–14 days** after initial outreach if no reply arrives; cap at 2 follow-ups total.
