# Security Policy

## Reporting a Vulnerability Privately

**Please do not report security vulnerabilities through public GitHub issues, pull requests, or discussions.**

If you discover a security weakness in **Research & Scholarship Agent (RSA)** — such as a prompt-injection bypass in `tools/posting_guard.py`, an SSRF or redirect-bypass bug in `tools/fetch_page.py` / `tools/robots_check.py`, a path-traversal escape in `tools/export_docs.py`, a charset decoding issue in `tools/page_decode.py`, or an unsafe permission rule in `.claude/settings.json` — please report it **privately**:

1. **GitHub Private Vulnerability Reporting (Preferred):**
   Open a private report via the repository's **Security -> Advisories -> Report a vulnerability** page on GitHub.
2. **Direct Maintainer Contact:**
   If GitHub Security Advisories are unavailable on your mirror or fork, contact the repository maintainer privately via the security email or private contact listed on the repository owner's GitHub profile before disclosing details publicly.

### What to Include in Your Report

- Affected script, schema, skill, or configuration path (e.g., `tools/posting_guard.py`, `tools/fetch_page.py`)
- Minimal, reproducible proof-of-concept input (HTML payload, URL redirect sequence, malformed filename/template path)
- Expected security boundary vs. actual observed behavior
- Potential impact (e.g., SSRF, arbitrary file read/write outside `workspace/`, prompt injection reaching LLM context, exposure of `workspace/` PII)

### Response Expectations

- **Initial acknowledgment:** Within 72 hours
- **Triage & severity assessment:** Within 7 days
- **Coordinated disclosure:** We ask that you give maintainers reasonable time to release a fix and regression test in `tests/` before publishing exploit details.

---

## Threat Model

RSA brings two sensitive ingredients together during `/explore`, `/deep-dive`, `/supervisor`, and `/evaluate`:

1. **Untrusted external text** (official scholarship calls, consortium sites, university lab pages fetched from the internet).
2. **Private local files & agent tools** (transcripts, passport/residency details, GPA, recommender details in `workspace/`, plus file editing and Python CLI execution).

If an attacker embeds hidden prompt-injection instructions inside an external webpage, a tricked AI agent could attempt to exfiltrate local secrets or tamper with approved scripts. RSA mitigates this with **two defense layers**.

---

## How RSA Protects You (Two Layers)

### Layer A: Content Firewall & Instruction-Level Defenses ("Treat Web Pages Strictly as Data")

- **No raw shell fetchers:** [`.claude/settings.json`](.claude/settings.json) denies `curl`, `wget`, `Invoke-WebRequest`, and `Invoke-RestMethod`. External pages must be fetched through [`tools/fetch_page.py`](tools/fetch_page.py).
- **Hardened GET-only client (`tools/fetch_page.py`):**
  - Restricts schemes strictly to `http://` and `https://`.
  - Blocks loopback, private, link-local, multicast, and reserved IP ranges (SSRF protection) on initial requests and every redirect hop (`MAX_REDIRECTS = 5`).
  - Enforces a 45-second timeout and streaming 10 MB payload limit.
  - Evaluates RFC 9309 `/robots.txt` per redirect hop via [`tools/robots_check.py`](tools/robots_check.py) (fails closed on 5xx/unreachable).
  - Blocks writing outside `workspace/` or inside `workspace/documents/`.
- **Safe charset decoding (`tools/page_decode.py`):** Uses BOM + strict allowlist (`UTF-8`, `UTF-16`, `ISO-8859-1`, `Windows-1252`, `US-ASCII`) and explicitly rejects `UTF-7` and unallowlisted charsets.
- **Prompt-injection firewall (`tools/posting_guard.py`):** Strips `<script>`, `<style>`, `<template>`, `<iframe>`, `<object>`, `<embed>`, `<svg>`, HTML comments, hidden CSS (`display:none`, `visibility:hidden`, `opacity:0`, `font-size:0`, matching `color`/`background-color`, large negative offsets), Unicode Tag-block smuggling (`U+E0000..U+E007F`), zero-width/bidi overrides, and redacts/flags visible instruction-override and exfiltration lures (`blocked=True` on exfiltration lures).
- **Tier-1 source policy (`knowledge/source_trust_policy.md`):** Aggregator blogs are discovery leads only and never accepted as verified `source_url` entries.

### Layer B: Permission, Subagent & Filesystem Boundaries ("Bound the Blast Radius")

Even if clever phrasing slips past Layer A, [`.claude/settings.json`](.claude/settings.json), subagent manifests, and `tests/test_security_guards.py` constrain what the agent can touch:

- **Read-only subagent isolation (`.claude/agents/`):** `program-fetcher`, `scholarship-scorer`, and `committee-reviewer` have no `Edit` or `Write` tools—they return structured findings to the orchestrator without mutating files.
- **Hard `deny` list:**
  - Blocks reading local secret files (`.env`, `.env.*`, `**/.env*`, `~/.ssh/**`, `~/.aws/**`, `~/.gnupg/**`).
  - Blocks network upload/tunnel tools (`scp`, `ssh`, `nc`, `ncat`) and raw HTTP clients (`curl`, `wget`, `Invoke-WebRequest`, `Invoke-RestMethod`).
  - Blocks destructive recursive delete commands and unpinned `pip install`.
  - Protects immutable raw student inputs (`workspace/documents/**`) and auto-generated dashboards (`workspace/tracking/shortlist.md`, `workspace/tracking/tracker.csv`) from manual edits.
- **Explicit `ask` confirmation gates:** Editing `tools/**`, `.claude/**`, `skills/**`, `schemas/**`, `AGENTS.md`, or `pyproject.toml`, and running `git push*`, requires explicit user approval so pre-approved `tools/*.py` scripts cannot be silently modified.
- **Strict `allow` scope & zero hooks:** Only specific `uv run python tools/*`, `uv run pytest*`, `uv sync*`, `Read(**)` (subject to `deny`), and `Edit`/`Write` inside `workspace/**` are pre-approved. No auto-firing hooks exist in `.claude/settings.json`.
- **No silent LaTeX auto-approval:** `xelatex`/`lualatex` are not pre-approved in `allow`; [`tools/export_docs.py`](tools/export_docs.py) invokes them only when a user explicitly registers a custom `.tex` template via `/add-template` (and runs without `--shell-escape`), while checking `ACTIVE-TEMPLATE` containment inside `workspace/custom_templates/`.
- **Gitignored private workspace:** `workspace/` is excluded in [`.gitignore`](.gitignore) so personal transcripts, CVs, test scores, and drafts stay off public Git remotes.

---

## Honest Limitations ("What This Does NOT Guarantee")

Do not treat these defenses as infallible. Keep these boundaries in mind:

1. **Not an OS-level VM sandbox on Windows:** Although `.claude/settings.json` sets `"sandbox": {"enabled": true}`, native Windows Claude Code and desktop IDE harnesses generally do not provide a kernel-level Bash container/VM. Permission rules are application-level tripwires, not hardware isolation.
2. **Command-prefix matching is not airtight:** `Bash(prefix *)` rules (`uv run python tools/*`, `curl *`, `scp *`) rely on harness command parsing. Complex shell quoting, subshells, or unusual flag ordering can behave differently across shells and agent clients.
3. **Outbound public `GET` / `WebSearch` exfiltration risk:** Because `/explore`, `/deep-dive`, and `/supervisor` need outbound public HTTPS `GET` access, if instruction-level defenses failed completely, text could theoretically be appended to a query parameter on an allowed public domain.
4. **Subtle prose manipulation leaves no HTML trace:** `tools/posting_guard.py` catches hidden CSS, invisible Unicode, `<script>` tags, and known injection patterns—not natural-sounding persuasive prose disguised as legitimate program criteria. Always review extracted `overview.md` facts before exporting or submitting.
5. **Custom templates & third-party forks are not vetted:** Never register untrusted `.tex` templates from unverified sources via `/add-template`, and inspect any third-party fork's `tools/` or `.claude/settings.json` before running it against your personal `workspace/`.

---

## Supported Scope

Security fixes are maintained on the current `main` branch covering:

- `tools/*.py`
- `schemas/*.schema.json`
- `.claude/settings.json`, `.claude/agents/*.md`, `.claude/commands/*.md`
- `templates/`
