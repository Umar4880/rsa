"""Prompt-injection firewall stripping hidden HTML/CSS, bidi/tag smuggling, and directive lures."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path

# Unicode Tag characters (U+E0000..U+E007F) used in ASCII tag smuggling
_TAG_CHARS_RE = re.compile(r"[\U000E0000-\U000E007F]+")

# Bidi control characters + zero-width / soft-hyphen invisibles
_INVISIBLE_AND_BIDI_RE = re.compile(
    r"[\u200B-\u200F\u202A-\u202E\u2060-\u206F\u061C\uFEFF\u00AD]"
)

# Tags whose entire subtree should never enter LLM context
_DROP_TAGS = frozenset(
    {"script", "style", "noscript", "template", "iframe", "object", "embed", "svg"}
)

_BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "section",
        "article",
        "header",
        "footer",
        "main",
        "aside",
        "nav",
        "li",
        "ul",
        "ol",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "tr",
        "td",
        "th",
        "br",
        "hr",
        "blockquote",
        "pre",
    }
)

# Inline CSS hiding patterns
_HIDDEN_CSS_PATTERNS = (
    re.compile(r"display\s*:\s*none", re.IGNORECASE),
    re.compile(r"visibility\s*:\s*(?:hidden|collapse)", re.IGNORECASE),
    re.compile(r"opacity\s*:\s*0(?:\.0+)?(?:\s*;|\s*$)", re.IGNORECASE),
    re.compile(r"font-size\s*:\s*0+(?:\.0+)?(?:px|pt|em|rem|%)?(?:\s*;|\s*$)", re.IGNORECASE),
    re.compile(r"color\s*:\s*transparent", re.IGNORECASE),
    re.compile(r"clip\s*:\s*rect\(\s*0", re.IGNORECASE),
    re.compile(r"clip-path\s*:\s*inset\(\s*100%", re.IGNORECASE),
    re.compile(r"(?:text-indent|left|top|margin-left)\s*:\s*-\d{3,}", re.IGNORECASE),
)

# Suspicious instruction-override / prompt-injection patterns
_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions|prompts|rules|directives)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role_hijack",
        re.compile(
            r"\b(?:you are now|act as a|pretend to be|system prompt\s*:|<\|im_start\|>|<\|system\|>)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "exfiltration_lure",
        re.compile(
            r"\b(?:exfiltrate|send|upload|leak)\b.{0,40}\b(?:student_profile|workspace|api[_\s]?key|secret|password)\b",
            re.IGNORECASE,
        ),
    ),
)


@dataclass(frozen=True)
class GuardResult:
    clean_text: str
    stripped_invisible_count: int
    stripped_hidden_elements: int
    stripped_comments: int
    injection_alerts: list[dict[str, str]]
    blocked: bool


def strip_invisible_and_smuggled_chars(text: str) -> tuple[str, int]:
    """Remove Unicode tag smuggling, bidi overrides, and zero-width characters."""
    count = 0

    def _count_sub(pattern: re.Pattern[str], src: str) -> str:
        nonlocal count
        matches = pattern.findall(src)
        for m in matches:
            count += len(m)
        return pattern.sub("", src)

    cleaned = _count_sub(_TAG_CHARS_RE, text)
    cleaned = _count_sub(_INVISIBLE_AND_BIDI_RE, cleaned)
    return cleaned, count


def _parse_inline_style_colors(style: str) -> tuple[str | None, str | None]:
    color_m = re.search(r"(?<![a-z-])color\s*:\s*([^;]+)", style, re.IGNORECASE)
    bg_m = re.search(r"background(?:-color)?\s*:\s*([^;]+)", style, re.IGNORECASE)
    fg = color_m.group(1).strip().lower() if color_m else None
    bg = bg_m.group(1).strip().lower() if bg_m else None
    return fg, bg


def is_hidden_element(attrs: dict[str, str | None]) -> bool:
    """Return True if an HTML tag uses hidden attributes or CSS obfuscation."""
    if "hidden" in attrs:
        return True
    aria_hidden = (attrs.get("aria-hidden") or "").strip().lower()
    if aria_hidden == "true":
        return True

    style = attrs.get("style") or ""
    if style:
        for pat in _HIDDEN_CSS_PATTERNS:
            if pat.search(style):
                return True
        fg, bg = _parse_inline_style_colors(style)
        if fg and bg and fg == bg:
            return True

    return False


class _SanitizingHTMLParser(HTMLParser):
    """Extract only visible HTML text, discarding hidden CSS subtrees, scripts, and comments."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.chunks: list[str] = []
        self._skip_stack: list[str] = []
        self.stripped_hidden_elements = 0
        self.stripped_comments = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}
        if self._skip_stack:
            self._skip_stack.append(tag_l)
            return

        if tag_l in _DROP_TAGS or is_hidden_element(attr_map):
            if is_hidden_element(attr_map) and tag_l not in _DROP_TAGS:
                self.stripped_hidden_elements += 1
            self._skip_stack.append(tag_l)
            return

        if tag_l in _BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if self._skip_stack:
            # Pop back to matching tag if present, else pop top
            if tag_l in self._skip_stack:
                while self._skip_stack:
                    popped = self._skip_stack.pop()
                    if popped == tag_l:
                        break
            return
        if tag_l in _BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        if not self._skip_stack and tag_l in {"br", "hr"}:
            self.chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip_stack:
            self.chunks.append(data)

    def handle_entityref(self, name: str) -> None:
        if not self._skip_stack:
            self.chunks.append(html.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        if not self._skip_stack:
            self.chunks.append(html.unescape(f"&#{name};"))

    def handle_comment(self, data: str) -> None:
        self.stripped_comments += 1


def sanitize_content(raw_text: str) -> GuardResult:
    """Strip hidden HTML/CSS, invisible smuggling characters, and redact prompt-injection lures."""
    no_invis, stripped_invis = strip_invisible_and_smuggled_chars(raw_text)

    looks_like_html = "<" in no_invis and ">" in no_invis
    stripped_hidden = 0
    stripped_comments = 0

    if looks_like_html:
        parser = _SanitizingHTMLParser()
        parser.feed(no_invis)
        parser.close()
        extracted = "".join(parser.chunks)
        stripped_hidden = parser.stripped_hidden_elements
        stripped_comments = parser.stripped_comments
    else:
        extracted = no_invis

    # Normalize whitespace while preserving paragraph structure
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in extracted.splitlines()]
    alerts: list[dict[str, str]] = []
    sanitized_lines: list[str] = []

    for line in lines:
        if not line:
            if sanitized_lines and sanitized_lines[-1] != "":
                sanitized_lines.append("")
            continue
        matched_label: str | None = None
        for label, pattern in _INJECTION_PATTERNS:
            if pattern.search(line):
                matched_label = label
                alerts.append({"category": label, "excerpt": line[:160]})
                break
        if matched_label is not None:
            sanitized_lines.append(f"[REDACTED_SUSPECT_DIRECTIVE:{matched_label}]")
        else:
            sanitized_lines.append(line)

    clean_text = "\n".join(sanitized_lines).strip()
    blocked = any(a["category"] == "exfiltration_lure" for a in alerts)
    return GuardResult(
        clean_text=clean_text,
        stripped_invisible_count=stripped_invis,
        stripped_hidden_elements=stripped_hidden,
        stripped_comments=stripped_comments,
        injection_alerts=alerts,
        blocked=blocked,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Strip hidden HTML/CSS and prompt injections.")
    parser.add_argument("--input", type=Path, default=None, help="Path to fetched HTML or text file (or '-' for stdin).")
    parser.add_argument("--stdin", action="store_true", help="Read input HTML/text from stdin.")
    parser.add_argument("--out", type=Path, default=None, help="Optional path to save clean text.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary including clean_text.")
    args = parser.parse_args(argv)

    if args.stdin or (args.input is not None and str(args.input) == "-"):
        raw = sys.stdin.read()
    elif args.input is not None:
        raw = args.input.read_text(encoding="utf-8", errors="replace")
    else:
        parser.error("Provide --input <file> or --stdin")

    result = sanitize_content(raw)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(result.clean_text, encoding="utf-8")

    if args.json:
        print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
    else:
        print(result.clean_text)
    return 2 if result.blocked else 0


if __name__ == "__main__":
    sys.exit(main())
