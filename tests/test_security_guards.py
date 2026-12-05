"""Regression tests verifying RSA permission boundaries, read-only subagents, and gitignore safety."""

import json
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent


def _parse_frontmatter(md_path: Path) -> dict:
    raw = md_path.read_text(encoding="utf-8")
    assert raw.startswith("---\n"), f"{md_path} missing YAML frontmatter"
    _, fm_block, _ = raw.split("---", 2)
    return yaml.safe_load(fm_block)


def test_settings_json_enforces_secret_upload_denies_and_ask_gates():
    settings_path = ROOT_DIR / ".claude" / "settings.json"
    data = json.loads(settings_path.read_text(encoding="utf-8"))

    perms = data["permissions"]
    allow = set(perms.get("allow", []))
    ask = set(perms.get("ask", []))
    deny = set(perms.get("deny", []))

    # Never allow unrestricted Bash or silent LaTeX execution
    assert "Bash(*)" not in allow
    assert not any("xelatex" in rule or "lualatex" in rule for rule in allow)
    assert not data.get("hooks")

    # Secret files & exfiltration tools must be denied
    for required_deny in (
        "Read(.env)",
        "Read(**/.env)",
        "Read(~/.ssh/**)",
        "Read(~/.aws/**)",
        "Read(~/.gnupg/**)",
        "Bash(curl *)",
        "Bash(wget *)",
        "Bash(Invoke-WebRequest *)",
        "Bash(scp *)",
        "Bash(ssh *)",
        "Bash(nc *)",
        "Edit(workspace/documents/**)",
        "Write(workspace/documents/**)",
        "Edit(workspace/tracking/shortlist.md)",
        "Write(workspace/tracking/shortlist.md)",
        "Edit(workspace/tracking/tracker.csv)",
        "Write(workspace/tracking/tracker.csv)",
    ):
        assert required_deny in deny, f"Missing deny rule: {required_deny}"

    # Sensitive framework paths & git push must require ask confirmation
    for required_ask in (
        "Bash(git push*)",
        "Edit(tools/**)",
        "Write(tools/**)",
        "Edit(.claude/**)",
        "Write(.claude/**)",
        "Edit(skills/**)",
        "Write(skills/**)",
        "Edit(schemas/**)",
        "Write(schemas/**)",
        "Edit(AGENTS.md)",
        "Write(AGENTS.md)",
    ):
        assert required_ask in ask, f"Missing ask rule: {required_ask}"


def test_subagents_are_strictly_read_only():
    agents_dir = ROOT_DIR / ".claude" / "agents"
    agent_files = sorted(agents_dir.glob("*.md"))
    assert len(agent_files) == 3

    for agent_file in agent_files:
        fm = _parse_frontmatter(agent_file)
        tools = fm.get("tools", [])
        assert "Edit" not in tools, f"{agent_file.name} must not have Edit tool"
        assert "Write" not in tools, f"{agent_file.name} must not have Write tool"
        assert not any(
            str(t).startswith("Bash(rm") or str(t).startswith("Bash(git push")
            for t in tools
        ), f"{agent_file.name} has unsafe Bash tool grant"


def test_gitignore_protects_workspace_and_venv():
    gitignore = (ROOT_DIR / ".gitignore").read_text(encoding="utf-8").splitlines()
    entries = {line.strip() for line in gitignore if line.strip() and not line.strip().startswith("#")}
    assert "workspace/**" in entries or "workspace/*" in entries or "workspace/" in entries
    assert "workspace/**" in entries or "workspace/documents/*" in entries or "workspace/" in entries
    assert ".venv/" in entries
