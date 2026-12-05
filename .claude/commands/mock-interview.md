---
description: Prepares realistic Selection Committee / PI mock interview Q&A, thesis defense drills, and technical probes for a target program.
argument-hint: "<program>"
---

# /mock-interview `<program>` — Committee & PI Panel Prep

## Steps
1. **Load Full Program Context:**
   - Read `workspace/programs/<program-slug>/overview.md`, `evaluation.md`, `sop.md` / `lom.md` / `study_plan.md`, `supervisors.md` (if present), `cv_data.json`, and `workspace/profile/master_cv.md`.
2. **Generate Panel Question Set (`interview_prep.md`):**
   - Write `workspace/programs/<program-slug>/interview_prep.md` covering 4 structured rounds:
     1. **Motivation & Consortium Mobility (EMJM) / Lab Fit (PhD):** Why this consortium/PI, semester transitions, and post-degree trajectory.
     2. **Deep Thesis & Project Defense:** Stress-test every metric, baseline, ablation, and design choice claimed in `cv_data.json` and `sop.md`.
     3. **Technical Fundamentals & Prerequisite Probes:** Core curriculum questions matching `overview.md` tracks and any `FLAG`ged academic gaps.
     4. **Logistics, Stipend & Contingency:** Relocation readiness, language fluency, and visa timeline awareness.
3. **Interactive Coaching Mode:**
   - Offer to run a live turn-by-turn mock interview (asking 1 question at a time, critiquing conciseness, technical precision, and zero-fluff evidence).
