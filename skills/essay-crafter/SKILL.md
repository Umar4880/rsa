---
name: essay-crafter
description: Rules for drafting first-person Statements of Purpose (SOP), Letters of Motivation (LOM), and Study Plans with verifiable evidence, anti-cliche discipline, and mandatory two-pass review.
---

# Essay Crafter Playbook (SOP, LOM & Study Plan)

Use this playbook during `/draft <program>`.

## 1. Voice, Genre & Word-Cap Discipline
- **First-person authentic voice (`I`):** Crisp, technical, specific, and grounded—avoid inflated adjectives ("passionate since childhood", "world-renowned institution", "tapestry of knowledge").
- **Genre Distinction:**
  - **SOP (`sop.md`, research-focused / PhD / research MSc):** Opens with the concrete research question or technical problem you tackled; demonstrates methodological rigor across 2–3 key research/engineering projects; connects directly to target labs/PIs and future PhD/research trajectory.
  - **LOM (`lom.md`, Erasmus Mundus / taught MSc):** Balances academic readiness with *why this exact multi-country consortium*; explains specific semester-by-semester mobility choices, partner university strengths, and post-graduation impact.
  - **Study Plan (`study_plan.md`):** Structured semester/year breakdown naming exact partner institutions, proposed track/elective modules from `overview.md`, thesis topic scope, and skill milestones.
- **Hard Word / Character Caps:** Check `overview.md`. Target **90%–98%** of any stated word/character cap (never exceed 100%). If no cap is stated, keep SOP/LOM to **700–950 words** (clean 1.5–2 pages in `academic_essay.typ`).

## 2. Evidence & Claim Integrity
- **Every factual claim** (GPA, class rank, dataset size, latency improvement, paper status, course name, lab, PI paper) must trace directly to `student_profile.yaml`, `master_cv.md`, `supervisors.md`, or `overview.md`.
- Show impact via **mechanism + metric** ("compressed asynchronous gradients using top-k sparsification, cutting WAN bandwidth by 41% across 8 nodes") rather than vague praise ("worked hard on distributed ML").
- **Zero-Hype Gap Framing:** If addressing a lower grade or career pivot, explain it in 1–2 factual sentences backed by subsequent strong coursework or project execution.

## 3. Mandatory Two-Pass Workflow
1. **Pass 1 (Drafter):** Draft `sop.md` / `lom.md` / `study_plan.md` cleanly in Markdown (no Typst/LaTeX syntax; use ASCII `-` in date ranges).
2. **Pass 2 (`committee-reviewer` Subagent):** Invoke `.claude/agents/committee-reviewer.md` (read-only) to cross-check every factual claim against ground-truth files, audit rubric alignment, and flag generic filler or unverified numbers. Revise and eliminate all blocking defects before saving the final Markdown.
