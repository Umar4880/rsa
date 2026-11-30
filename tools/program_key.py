"""Deterministic NFKD slug + SHA-1 program deduplication keys."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def normalize_token(text: str, sep: str = "_") -> str:
    """Normalize text with NFKD decomposition, strip diacritics, and collapse to ASCII slug."""
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_text = decomposed.encode("ascii", "ignore").decode("ascii").lower()
    collapsed = _NON_ALNUM_RE.sub(sep, ascii_text).strip(sep)
    return collapsed or "unknown"


def make_program_key(institution: str, program: str) -> str:
    """Build deterministic `<institution>_<program>_<sha1_8>` key."""
    inst_slug = normalize_token(institution, sep="_")
    prog_slug = normalize_token(program, sep="_")
    canonical = f"{inst_slug}::{prog_slug}"
    digest = hashlib.sha1(canonical.encode("utf-8")).hexdigest()[:8]
    # Trim overly long segments while keeping prefix readability + unique hash
    inst_part = inst_slug[:32].strip("_") or "inst"
    prog_part = prog_slug[:40].strip("_") or "prog"
    return f"{inst_part}_{prog_part}_{digest}"


def make_program_slug(institution: str, program: str) -> str:
    """Build deterministic kebab-case directory slug for workspace/programs/<slug>/."""
    inst_part = normalize_token(institution, sep="-")[:24].strip("-")
    prog_part = normalize_token(program, sep="-")[:40].strip("-")
    if inst_part and prog_part and prog_part.startswith(inst_part):
        return prog_part
    return f"{inst_part}-{prog_part}".strip("-")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic NFKD + SHA-1 program keys.")
    parser.add_argument("--institution", required=True, help="Official institution or consortium name.")
    parser.add_argument("--program", required=True, help="Official program title.")
    args = parser.parse_args(argv)

    result = {
        "program_key": make_program_key(args.institution, args.program),
        "program_slug": make_program_slug(args.institution, args.program),
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
