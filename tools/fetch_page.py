"""Hardened GET-only HTTP fetcher with robots.txt per-hop check, SSRF guard, and repo-boundary check."""

from __future__ import annotations

import argparse
import ipaddress
import json
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.page_decode import decode_bytes
from tools.robots_check import DEFAULT_USER_AGENT, check_url_allowed

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TIMEOUT_SECONDS = 45.0
MAX_RESPONSE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_REDIRECTS = 5
CHUNK_SIZE = 65536


class FetchSecurityError(ValueError):
    """Raised when a URL, redirect target, response size, or output path violates policy."""


@dataclass(frozen=True)
class FetchResult:
    url: str
    final_url: str
    status_code: int
    content_type: str
    encoding: str
    byte_length: int
    redirect_chain: list[str]
    text: str


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Prevent urllib from automatically following redirects without per-hop checks."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_output_path(out_path: Path, allowed_root: Path | None = None) -> Path:
    """Ensure output path resides inside allowed_root and never touches immutable folders."""
    root = (allowed_root or (ROOT_DIR / "workspace")).resolve()
    resolved = out_path.resolve()
    try:
        rel = resolved.relative_to(root)
    except ValueError as exc:
        raise FetchSecurityError(
            f"Output path '{resolved}' escapes allowed boundary '{root}'"
        ) from exc

    if rel.parts and rel.parts[0] == "documents":
        raise FetchSecurityError("Refusing to write into immutable workspace/documents/")
    return resolved


def validate_public_url(url: str, allow_private_net: bool = False) -> urllib.parse.SplitResult:
    """Validate URL scheme and block private/loopback/link-local SSRF targets."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in {"http", "https"}:
        raise FetchSecurityError(f"Only http/https schemes allowed, got '{parsed.scheme}'")
    if not parsed.hostname:
        raise FetchSecurityError(f"Missing hostname in URL: {url}")

    hostname = parsed.hostname.lower()
    if not allow_private_net:
        if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".local"):
            raise FetchSecurityError(f"Blocked local hostname: {hostname}")

        # Check literal IP first
        try:
            ip_obj = ipaddress.ip_address(hostname)
            _assert_public_ip(ip_obj, hostname)
        except ValueError:
            # Resolve DNS and inspect all returned addresses
            try:
                infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
            except socket.gaierror as exc:
                raise FetchSecurityError(f"DNS resolution failed for {hostname}: {exc}") from exc
            for info in infos:
                addr_str = info[4][0].split("%", 1)[0]
                _assert_public_ip(ipaddress.ip_address(addr_str), hostname)

    return parsed


def _assert_public_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address, hostname: str) -> None:
    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        raise FetchSecurityError(f"Blocked non-public IP {ip_obj} for host {hostname}")


def _read_bounded_stream(resp, max_bytes: int = MAX_RESPONSE_BYTES) -> bytes:
    """Stream response body up to max_bytes without buffering unbounded payloads."""
    content_length = resp.headers.get("Content-Length")
    if content_length is not None:
        try:
            if int(content_length) > max_bytes:
                raise FetchSecurityError(
                    f"Response Content-Length {content_length} exceeds {max_bytes} byte limit"
                )
        except ValueError:
            pass

    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = resp.read(CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise FetchSecurityError(f"Response body exceeded {max_bytes} byte limit")
        chunks.append(chunk)
    return b"".join(chunks)


def fetch_page(
    url: str,
    user_agent: str = DEFAULT_USER_AGENT,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    max_bytes: int = MAX_RESPONSE_BYTES,
    max_redirects: int = MAX_REDIRECTS,
    allow_private_net: bool = False,
    robots_fetcher: Callable[[str, str], tuple[int, str]] | None = None,
    opener: urllib.request.OpenerDirector | None = None,
) -> FetchResult:
    """Fetch a web page with GET-only, per-hop robots.txt checks, SSRF guard, and 10MB cap."""
    current_url = url
    redirect_chain: list[str] = []
    http_opener = opener or urllib.request.build_opener(_NoRedirectHandler())

    for hop in range(max_redirects + 1):
        validate_public_url(current_url, allow_private_net=allow_private_net)
        decision = check_url_allowed(
            current_url,
            user_agent=user_agent,
            robots_fetcher=robots_fetcher,
        )
        if not decision.allowed:
            raise FetchSecurityError(
                f"Blocked by robots.txt at hop {hop} ({current_url}): {decision.reason}"
            )

        req = urllib.request.Request(
            current_url,
            method="GET",
            headers={
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.1",
            },
        )
        try:
            with http_opener.open(req, timeout=timeout) as resp:
                status = getattr(resp, "status", 200)
                if status in {301, 302, 303, 307, 308}:
                    location = resp.headers.get("Location")
                    if not location:
                        raise FetchSecurityError(f"Redirect {status} without Location header")
                    redirect_chain.append(current_url)
                    current_url = urllib.parse.urljoin(current_url, location)
                    continue

                raw_bytes = _read_bounded_stream(resp, max_bytes=max_bytes)
                content_type = resp.headers.get("Content-Type", "")
                decoded = decode_bytes(raw_bytes, content_type=content_type)
                return FetchResult(
                    url=url,
                    final_url=current_url,
                    status_code=status,
                    content_type=content_type,
                    encoding=decoded.encoding,
                    byte_length=len(raw_bytes),
                    redirect_chain=redirect_chain,
                    text=decoded.text,
                )
        except urllib.error.HTTPError as exc:
            if exc.code in {301, 302, 303, 307, 308}:
                location = exc.headers.get("Location") if exc.headers else None
                if not location:
                    raise FetchSecurityError(f"Redirect {exc.code} without Location header") from exc
                redirect_chain.append(current_url)
                current_url = urllib.parse.urljoin(current_url, location)
                continue
            raise FetchSecurityError(f"HTTP error {exc.code} fetching {current_url}") from exc

    raise FetchSecurityError(f"Exceeded maximum redirects ({max_redirects}) starting from {url}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hardened GET-only fetcher for official scholarship pages.")
    parser.add_argument("--url", required=True, help="Official HTTP(S) URL to fetch.")
    parser.add_argument("--out", type=Path, default=None, help="Optional output file inside workspace/.")
    parser.add_argument(
        "--allowed-root",
        type=Path,
        default=ROOT_DIR / "workspace",
        help="Root directory constraint for --out.",
    )
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--json", action="store_true", help="Emit JSON metadata + decoded text.")
    parser.add_argument("--raw", action="store_true", help="Print decoded page text directly to stdout.")
    args = parser.parse_args(argv)

    try:
        if args.out is not None:
            safe_out = validate_output_path(args.out, allowed_root=args.allowed_root)
        else:
            safe_out = None
        result = fetch_page(args.url, timeout=args.timeout)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    if safe_out is not None:
        safe_out.parent.mkdir(parents=True, exist_ok=True)
        safe_out.write_text(result.text, encoding="utf-8")

    if args.raw:
        print(result.text)
    elif args.json or safe_out is None:
        payload = asdict(result)
        if safe_out is not None:
            payload["saved_to"] = str(safe_out)
            payload["text"] = f"<{len(result.text)} chars written to {safe_out}>"
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(json.dumps({"saved_to": str(safe_out), "status_code": result.status_code, "byte_length": result.byte_length}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
