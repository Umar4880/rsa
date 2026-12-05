"""Atomic seen_programs.json state manager (candidates, deduplication, and parser health)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.program_key import make_program_key, make_program_slug

VALID_CANDIDATE_STATUSES = frozenset(
    {"candidate", "shortlisted", "rejected", "expired", "unreachable"}
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def default_state() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "last_updated": _utc_now_iso(),
        "programs": {},
        "parser_health": {},
    }


def load_state(path: Path) -> dict[str, Any]:
    """Load seen_programs.json or return clean initial state if missing."""
    if not path.exists():
        return default_state()
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("schema_version", "1.0")
    data.setdefault("programs", {})
    data.setdefault("parser_health", {})
    return data


def save_state_atomic(path: Path, state: dict[str, Any]) -> None:
    """Write state atomically via temporary file in same directory + os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    state["last_updated"] = _utc_now_iso()
    payload = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".seen_", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def register_candidate(
    state: dict[str, Any],
    institution: str,
    program_name: str,
    source_url: str,
    status: str = "candidate",
    http_status: int | None = None,
    content_text: str | None = None,
    notes: str = "",
) -> tuple[bool, str, dict[str, Any]]:
    """Insert or update a candidate program deduplicated by NFKD+SHA-1 program_key."""
    if status not in VALID_CANDIDATE_STATUSES:
        raise ValueError(f"Invalid status '{status}'; expected one of {sorted(VALID_CANDIDATE_STATUSES)}")

    key = make_program_key(institution, program_name)
    slug = make_program_slug(institution, program_name)
    now = _utc_now_iso()
    content_hash = (
        hashlib.sha256(content_text.encode("utf-8")).hexdigest()[:16]
        if content_text is not None
        else None
    )

    programs = state.setdefault("programs", {})
    is_new = key not in programs
    existing = programs.get(key, {})

    entry = {
        "program_key": key,
        "program_slug": existing.get("program_slug", slug),
        "institution": institution,
        "program_name": program_name,
        "source_url": source_url,
        "status": existing.get("status", status) if not is_new and status == "candidate" else status,
        "first_seen_at": existing.get("first_seen_at", now),
        "last_seen_at": now,
        "last_verified_at": now if http_status is not None and 200 <= http_status < 400 else existing.get("last_verified_at"),
        "http_status": http_status if http_status is not None else existing.get("http_status"),
        "content_hash": content_hash if content_hash is not None else existing.get("content_hash"),
        "notes": notes or existing.get("notes", ""),
    }
    programs[key] = entry
    return is_new, key, entry


def update_program_status(
    state: dict[str, Any],
    program_key: str,
    status: str,
    notes: str | None = None,
) -> dict[str, Any]:
    """Update status of an existing program key."""
    if status not in VALID_CANDIDATE_STATUSES:
        raise ValueError(f"Invalid status '{status}'")
    programs = state.get("programs", {})
    if program_key not in programs:
        raise KeyError(f"Program key not found: {program_key}")
    entry = programs[program_key]
    entry["status"] = status
    entry["last_seen_at"] = _utc_now_iso()
    if notes is not None:
        entry["notes"] = notes
    return entry


def record_parser_health(
    state: dict[str, Any],
    url_or_domain: str,
    ok: bool,
    status_code: int | None = None,
    error: str | None = None,
    circuit_threshold: int = 3,
) -> dict[str, Any]:
    """Track per-domain fetch/parse health and open a circuit after consecutive failures."""
    parsed = urllib.parse.urlsplit(url_or_domain)
    domain = parsed.netloc.lower() if parsed.netloc else url_or_domain.lower()
    health_map = state.setdefault("parser_health", {})
    rec = health_map.setdefault(
        domain,
        {
            "domain": domain,
            "success_count": 0,
            "failure_count": 0,
            "consecutive_failures": 0,
            "last_status_code": None,
            "last_error": None,
            "last_checked_at": None,
            "circuit_open": False,
        },
    )
    now = _utc_now_iso()
    rec["last_checked_at"] = now
    rec["last_status_code"] = status_code
    if ok:
        rec["success_count"] += 1
        rec["consecutive_failures"] = 0
        rec["last_error"] = None
        rec["circuit_open"] = False
    else:
        rec["failure_count"] += 1
        rec["consecutive_failures"] += 1
        rec["last_error"] = error or f"HTTP {status_code}"
        rec["circuit_open"] = rec["consecutive_failures"] >= circuit_threshold
    return rec


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Atomic seen_programs.json manager.")
    parser.add_argument(
        "--state",
        type=Path,
        default=Path("workspace/tracking/seen_programs.json"),
        help="Path to seen_programs.json.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    add_p = sub.add_parser("add", help="Register or deduplicate a program candidate.")
    add_p.add_argument("--institution", required=True)
    add_p.add_argument("--program", required=True)
    add_p.add_argument("--url", required=True)
    add_p.add_argument("--status", default="candidate", choices=sorted(VALID_CANDIDATE_STATUSES))
    add_p.add_argument("--http-status", type=int, default=None)
    add_p.add_argument("--notes", default="")

    upd_p = sub.add_parser("status", help="Update status for an existing program key.")
    upd_p.add_argument("--key", required=True)
    upd_p.add_argument("--status", required=True, choices=sorted(VALID_CANDIDATE_STATUSES))
    upd_p.add_argument("--notes", default=None)

    hlth_p = sub.add_parser("health", help="Record fetch/parse health for a domain or URL.")
    hlth_p.add_argument("--target", required=True)
    hlth_p.add_argument("--ok", action="store_true")
    hlth_p.add_argument("--fail", action="store_true")
    hlth_p.add_argument("--http-status", type=int, default=None)
    hlth_p.add_argument("--error", default=None)

    list_p = sub.add_parser("list", help="List tracked programs.")
    list_p.add_argument("--status", default=None, choices=sorted(VALID_CANDIDATE_STATUSES))

    args = parser.parse_args(argv)
    state = load_state(args.state)

    if args.cmd == "add":
        is_new, key, entry = register_candidate(
            state,
            institution=args.institution,
            program_name=args.program,
            source_url=args.url,
            status=args.status,
            http_status=args.http_status,
            notes=args.notes,
        )
        save_state_atomic(args.state, state)
        print(json.dumps({"is_new": is_new, "program_key": key, "entry": entry}, indent=2))
    elif args.cmd == "status":
        entry = update_program_status(state, args.key, args.status, notes=args.notes)
        save_state_atomic(args.state, state)
        print(json.dumps(entry, indent=2))
    elif args.cmd == "health":
        if args.ok == args.fail:
            parser.error("Specify exactly one of --ok or --fail")
        rec = record_parser_health(
            state,
            url_or_domain=args.target,
            ok=args.ok,
            status_code=args.http_status,
            error=args.error,
        )
        save_state_atomic(args.state, state)
        print(json.dumps(rec, indent=2))
    elif args.cmd == "list":
        entries = list(state.get("programs", {}).values())
        if args.status:
            entries = [e for e in entries if e.get("status") == args.status]
        print(json.dumps({"count": len(entries), "programs": entries}, indent=2))

    return 0


if __name__ == "__main__":
    sys.exit(main())
