# Contributing to Research & Scholarship Agent (RSA)

Thank you for helping improve **RSA**. This guide explains what belongs in the upstream repository, the engineering contracts every pull request must preserve, and how to test changes locally.

---

## 1. What Belongs Upstream vs. in Your Personal Workspace

| Keep in Upstream PRs | Keep Local / Private (`workspace/`) |
|---|---|
| Bug fixes and hardening in `tools/` | Personal `student_profile.yaml`, `master_cv.md`, `shortlist.json` |
| JSON Schema improvements in `schemas/` | Raw transcripts, passports, score reports in `workspace/documents/` |
| Built-in Typst/DOCX layouts in `templates/` | Personal/proprietary `.tex`/`.typ` overrides in `workspace/custom_templates/` |
| GPA conversion formulas & source-trust policy in `knowledge/` | Institution cache files in `workspace/tracking/institution_research/` |
| Domain playbooks (`skills/`) & workflows (`.claude/`) | Program drafts & exported PDFs under `workspace/programs/` |
| Regression tests in `tests/` | Synthetic personal test fixtures (use anonymized data only in `tests/`) |

> [!CAUTION]
> **Never commit `workspace/` files or real applicant data.** Every test fixture in `tests/` must use clearly synthetic, non-personal names and sample scores.

---

## 2. Non-Negotiable Engineering Contracts

All contributions must uphold the core contracts in [`AGENTS.md`](AGENTS.md):

1. **Single-Runtime Pure Python (`uv` + `pyproject.toml`):**
   - Avoid adding external binary dependencies (such as Poppler or mandatory LaTeX) for default workflows.
   - Run everything via `uv run python ...` and `uv run pytest`.
2. **Strict Separation of Data vs. Presentation:**
   - LLMs produce schema-validated JSON (`cv_data.json`) or clean Markdown—never raw `.typ`, `.tex`, or `.docx` XML.
   - Any changes to `templates/cv/*.typ`, `templates/essays/*.typ`, or `templates/lor/institutional_lor.docx` must pass `verify_pdf.py` (including ASCII date hyphens and selectable text) and `verify_layout.py` (zero `>100pt` holes, zero orphaned headings).
3. **Deterministic State & Exact Arithmetic:**
   - Program scoring in `tools/rank_state.py` must preserve veto-first binary gates and exact `fractions.Fraction` weighted arithmetic.
   - Updates to `seen_programs.json` must remain atomic via `tools/scrape_state.py`.
4. **Security & Trust Boundaries:**
   - Never weaken SSRF blocks, RFC 9309 `robots_check.py`, `posting_guard.py`, or `.claude/settings.json` deny rules.
   - Never add Tier 2 scholarship aggregator blogs to `knowledge/source_trust_policy.md` as authoritative sources.
5. **Read-Only Subagent Discipline:**
   - Subagents under `.claude/agents/` must remain strictly read-only (`Read`, `Grep`, `Glob`, read-only verification CLIs).

---

## 3. Development Setup & Verification Checklist

```bash
# 1. Sync environment
uv sync

# 2. Run the full test suite (including E2E Erasmus Mundus dry run)
uv run pytest

# 3. Verify workspace schema validation tool works cleanly
uv run python tools/validate_workspace.py --workspace workspace
```

Before opening a pull request, confirm:
- [ ] All existing and new tests pass under `uv run pytest` with no skipped or relaxed assertions.
- [ ] Any new schema fields are reflected in `schemas/*.schema.json` and documented in the relevant `skills/*/SKILL.md`.
- [ ] Any new or modified `tools/*.py` script includes unit tests in `tests/`.
- [ ] No personal data, API keys, or `workspace/` artifacts are staged (`git status`).
- [ ] Documentation (`README.md`, `SETUP.md`, `AGENTS.md`) accurately matches actual file paths and CLI flags.

---

## 4. Reporting Security Issues

Do **not** open public issues or PRs describing exploitable security bugs. Follow [`SECURITY.md`](SECURITY.md) for private disclosure.
