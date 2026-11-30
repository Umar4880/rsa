## Summary

<!-- Briefly describe what this PR fixes or improves and why. -->

## Related Issue

<!-- Fixes #(issue) -->

## Verification Checklist

Per [`CONTRIBUTING.md`](CONTRIBUTING.md):

- [ ] `uv run pytest` passes with no skipped or relaxed assertions
- [ ] `uv run python tools/validate_workspace.py --workspace workspace` passes
- [ ] Any new or modified `tools/*.py` script includes unit tests in `tests/`
- [ ] Any schema changes in `schemas/*.schema.json` are reflected in the relevant `skills/*/SKILL.md`
- [ ] Template changes in `templates/` pass `verify_pdf.py` and `verify_layout.py`
- [ ] No personal data, API keys, or private `workspace/` artifacts are staged (`git status`)
- [ ] Documentation (`README.md`, `SETUP.md`, `AGENTS.md`) matches actual paths and CLI flags
