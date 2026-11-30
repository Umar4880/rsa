"""Safe charset decoder for fetched web pages (BOM + allowlisted charsets, blocks UTF-7)."""

from __future__ import annotations

import argparse
import codecs
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ALLOWED_CHARSETS: dict[str, str] = {
    "utf-8": "utf-8",
    "utf8": "utf-8",
    "utf-16": "utf-16",
    "utf-16le": "utf-16-le",
    "utf-16-le": "utf-16-le",
    "utf-16be": "utf-16-be",
    "utf-16-be": "utf-16-be",
    "us-ascii": "ascii",
    "ascii": "ascii",
    "iso-8859-1": "iso-8859-1",
    "latin1": "iso-8859-1",
    "latin-1": "iso-8859-1",
    "iso-8859-15": "iso-8859-15",
    "windows-1252": "cp1252",
    "cp1252": "cp1252",
}

BLOCKED_CHARSETS = {
    "utf-7",
    "utf7",
    "x-utf7",
    "csutf7",
    "imap-utf-7",
    "unicode-1-1-utf-7",
    "unicode-2-0-utf-7",
}

_UTF7_BOM_PREFIXES = (
    b"+/v8",
    b"+/v9",
    b"+/v+",
    b"+/v/",
    b"+/v8-",
)

_META_CHARSET_RE = re.compile(
    rb"""<meta[^>]+charset\s*=\s*["']?\s*([A-Za-z0-9_.\-]+)""",
    re.IGNORECASE,
)
_HTTP_HEADER_CHARSET_RE = re.compile(
    r"""charset\s*=\s*["']?([A-Za-z0-9_.\-]+)""",
    re.IGNORECASE,
)


class UnsupportedCharsetError(ValueError):
    """Raised when a page declares a blocked or non-allowlisted charset."""


@dataclass(frozen=True)
class DecodeResult:
    text: str
    encoding: str
    source: str
    byte_length: int


def _normalize_charset(raw_name: str) -> str:
    return raw_name.strip().strip("\"'").lower()


def _extract_header_charset(content_type: str | None) -> str | None:
    if not content_type:
        return None
    match = _HTTP_HEADER_CHARSET_RE.search(content_type)
    return _normalize_charset(match.group(1)) if match else None


def _extract_meta_charset(raw_bytes: bytes) -> str | None:
    head = raw_bytes[:4096]
    match = _META_CHARSET_RE.search(head)
    if not match:
        return None
    try:
        return _normalize_charset(match.group(1).decode("ascii"))
    except UnicodeDecodeError:
        return None


def _check_blocked_charset(charset: str | None, raw_bytes: bytes) -> None:
    if any(raw_bytes.startswith(prefix) for prefix in _UTF7_BOM_PREFIXES):
        raise UnsupportedCharsetError("Blocked UTF-7 BOM signature detected")
    if charset is None:
        return
    if charset in BLOCKED_CHARSETS or "utf-7" in charset or "utf7" in charset:
        raise UnsupportedCharsetError(f"Blocked unsafe charset: {charset}")
    if charset not in ALLOWED_CHARSETS:
        raise UnsupportedCharsetError(f"Charset '{charset}' is not in the safe allowlist")


def decode_bytes(raw_bytes: bytes, content_type: str | None = None) -> DecodeResult:
    """Decode raw HTTP bytes safely using BOM, Content-Type, or HTML meta charset."""
    # 1. Check UTF-7 BOM before anything else
    if any(raw_bytes.startswith(prefix) for prefix in _UTF7_BOM_PREFIXES):
        raise UnsupportedCharsetError("Blocked UTF-7 BOM signature detected")

    # 2. Check explicit BOMs
    if raw_bytes.startswith(codecs.BOM_UTF8):
        text = raw_bytes.decode("utf-8-sig", errors="strict")
        return DecodeResult(text=text, encoding="utf-8", source="bom", byte_length=len(raw_bytes))
    if raw_bytes.startswith(codecs.BOM_UTF16_LE):
        text = raw_bytes.decode("utf-16", errors="strict")
        return DecodeResult(text=text, encoding="utf-16-le", source="bom", byte_length=len(raw_bytes))
    if raw_bytes.startswith(codecs.BOM_UTF16_BE):
        text = raw_bytes.decode("utf-16", errors="strict")
        return DecodeResult(text=text, encoding="utf-16-be", source="bom", byte_length=len(raw_bytes))

    # 3. Check HTTP Content-Type header charset
    header_cs = _extract_header_charset(content_type)
    _check_blocked_charset(header_cs, raw_bytes)
    if header_cs is not None:
        py_enc = ALLOWED_CHARSETS[header_cs]
        text = raw_bytes.decode(py_enc, errors="replace")
        return DecodeResult(text=text, encoding=py_enc, source="header", byte_length=len(raw_bytes))

    # 4. Check HTML meta charset
    meta_cs = _extract_meta_charset(raw_bytes)
    _check_blocked_charset(meta_cs, raw_bytes)
    if meta_cs is not None:
        py_enc = ALLOWED_CHARSETS[meta_cs]
        text = raw_bytes.decode(py_enc, errors="replace")
        return DecodeResult(text=text, encoding=py_enc, source="meta", byte_length=len(raw_bytes))

    # 5. Default strict UTF-8, fallback cp1252 if invalid UTF-8
    try:
        text = raw_bytes.decode("utf-8", errors="strict")
        return DecodeResult(text=text, encoding="utf-8", source="default_utf8", byte_length=len(raw_bytes))
    except UnicodeDecodeError:
        text = raw_bytes.decode("cp1252", errors="replace")
        return DecodeResult(text=text, encoding="cp1252", source="fallback_cp1252", byte_length=len(raw_bytes))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Safely decode HTML/text bytes.")
    parser.add_argument("--file", type=Path, required=True, help="Raw bytes file to decode.")
    parser.add_argument("--content-type", type=str, default=None, help="Optional HTTP Content-Type header.")
    parser.add_argument("--json", action="store_true", help="Print JSON metadata + text.")
    args = parser.parse_args(argv)

    raw = args.file.read_bytes()
    try:
        res = decode_bytes(raw, content_type=args.content_type)
    except UnsupportedCharsetError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(asdict(res), indent=2, ensure_ascii=False))
    else:
        print(res.text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
