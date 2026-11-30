"""RFC 9309 robots.txt evaluator gating fetch_page.py per redirect hop."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from typing import Callable

DEFAULT_USER_AGENT = "RSA-ResearchBot/1.0"
ROBOTS_TIMEOUT_SECONDS = 15.0
ROBOTS_MAX_BYTES = 512 * 1024


@dataclass(frozen=True)
class RobotsRule:
    directive: str  # "allow" or "disallow"
    pattern: str
    compiled: re.Pattern[str]
    length: int


@dataclass(frozen=True)
class RobotsDecision:
    allowed: bool
    url: str
    robots_url: str
    reason: str
    matched_rule: str | None = None


def _compile_robots_pattern(pattern: str) -> re.Pattern[str]:
    """Compile RFC 9309 wildcard pattern (* and trailing $) to regex."""
    anchor_end = pattern.endswith("$")
    core = pattern[:-1] if anchor_end else pattern
    escaped_parts = [re.escape(part) for part in core.split("*")]
    regex_str = "^" + ".*".join(escaped_parts)
    if anchor_end:
        regex_str += "$"
    return re.compile(regex_str)


def _strip_comment(line: str) -> str:
    idx = line.find("#")
    return line[:idx].strip() if idx != -1 else line.strip()


def _normalize_agent_token(agent: str) -> str:
    # RFC 9309 product token matching (strip /version if any)
    token = agent.strip().lower()
    if "/" in token:
        token = token.split("/", 1)[0]
    return token


def parse_robots_groups(content: str) -> dict[str, list[RobotsRule]]:
    """Parse robots.txt content into user-agent rule groups per RFC 9309."""
    groups: dict[str, list[RobotsRule]] = {}
    current_agents: list[str] = []
    seen_non_ua_in_group = False

    for raw_line in content.splitlines():
        line = _strip_comment(raw_line)
        if not line:
            continue
        if ":" not in line:
            continue
        field, value = line.split(":", 1)
        field_l = field.strip().lower()
        value_s = value.strip()

        if field_l == "user-agent":
            agent_key = value_s.lower()
            if seen_non_ua_in_group:
                current_agents = []
                seen_non_ua_in_group = False
            if agent_key not in current_agents:
                current_agents.append(agent_key)
            groups.setdefault(agent_key, [])
        elif field_l in {"allow", "disallow"}:
            if not current_agents:
                continue
            seen_non_ua_in_group = True
            if field_l == "disallow" and value_s == "":
                # RFC 9309: Empty Disallow means nothing is disallowed by this line
                continue
            rule = RobotsRule(
                directive=field_l,
                pattern=value_s,
                compiled=_compile_robots_pattern(value_s),
                length=len(value_s),
            )
            for agent in current_agents:
                groups.setdefault(agent, []).append(rule)
        else:
            # Sitemap, Crawl-delay, etc. do not break UA grouping unless non-empty group ended
            if current_agents and field_l not in {"user-agent"}:
                seen_non_ua_in_group = True

    return groups


def select_rules_for_agent(
    groups: dict[str, list[RobotsRule]],
    user_agent: str = DEFAULT_USER_AGENT,
) -> list[RobotsRule]:
    """Select the most specific matching user-agent group per RFC 9309."""
    agent_token = _normalize_agent_token(user_agent)
    best_key: str | None = None
    best_len = -1

    for group_agent in groups:
        if group_agent == "*":
            continue
        ga_norm = _normalize_agent_token(group_agent)
        if ga_norm and (agent_token.startswith(ga_norm) or ga_norm in agent_token):
            if len(ga_norm) > best_len:
                best_len = len(ga_norm)
                best_key = group_agent

    if best_key is not None:
        return groups[best_key]
    return groups.get("*", [])


def is_path_allowed(
    robots_txt: str,
    path_and_query: str,
    user_agent: str = DEFAULT_USER_AGENT,
) -> tuple[bool, str | None]:
    """Evaluate RFC 9309 longest-match Allow/Disallow for a request target."""
    if not path_and_query.startswith("/"):
        path_and_query = "/" + path_and_query

    groups = parse_robots_groups(robots_txt)
    rules = select_rules_for_agent(groups, user_agent=user_agent)
    if not rules:
        return True, None

    matched: list[RobotsRule] = [r for r in rules if r.compiled.match(path_and_query)]
    if not matched:
        return True, None

    # Longest pattern wins; on tie, Allow takes precedence over Disallow (RFC 9309 Sec 2.2.2)
    matched.sort(key=lambda r: (r.length, 1 if r.directive == "allow" else 0), reverse=True)
    winner = matched[0]
    return (winner.directive == "allow"), f"{winner.directive}: {winner.pattern}"


def _default_fetch_robots(robots_url: str, user_agent: str) -> tuple[int, str]:
    req = urllib.request.Request(
        robots_url,
        method="GET",
        headers={"User-Agent": user_agent, "Accept": "text/plain,*/*;q=0.1"},
    )
    try:
        with urllib.request.urlopen(req, timeout=ROBOTS_TIMEOUT_SECONDS) as resp:
            status = getattr(resp, "status", 200)
            raw = resp.read(ROBOTS_MAX_BYTES + 1)
            if len(raw) > ROBOTS_MAX_BYTES:
                raw = raw[:ROBOTS_MAX_BYTES]
            return status, raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, ""


def check_url_allowed(
    url: str,
    user_agent: str = DEFAULT_USER_AGENT,
    robots_fetcher: Callable[[str, str], tuple[int, str]] | None = None,
) -> RobotsDecision:
    """Check whether fetching `url` is permitted by the target host's /robots.txt."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return RobotsDecision(
            allowed=False,
            url=url,
            robots_url="",
            reason=f"Unsupported URL scheme or host: {url}",
        )

    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    path_and_query = parsed.path or "/"
    if parsed.query:
        path_and_query = f"{path_and_query}?{parsed.query}"

    fetcher = robots_fetcher or _default_fetch_robots
    try:
        status_code, body = fetcher(robots_url, user_agent)
    except Exception as exc:
        # RFC 9309 Sec 2.3.1.4: unreachable robots.txt is treated conservatively or disallowed
        return RobotsDecision(
            allowed=False,
            url=url,
            robots_url=robots_url,
            reason=f"robots.txt fetch failed ({exc}); failing closed",
        )

    if 200 <= status_code < 300:
        allowed, matched_rule = is_path_allowed(body, path_and_query, user_agent=user_agent)
        return RobotsDecision(
            allowed=allowed,
            url=url,
            robots_url=robots_url,
            reason="Allowed by robots.txt" if allowed else "Disallowed by robots.txt",
            matched_rule=matched_rule,
        )

    if status_code in {401, 403, 429} or status_code >= 500:
        return RobotsDecision(
            allowed=False,
            url=url,
            robots_url=robots_url,
            reason=f"robots.txt returned HTTP {status_code}; failing closed per RFC 9309",
        )

    # 404 / 410 / other 4xx -> allow all per RFC 9309 Sec 2.3.1.3
    return RobotsDecision(
        allowed=True,
        url=url,
        robots_url=robots_url,
        reason=f"robots.txt returned HTTP {status_code}; crawling allowed per RFC 9309",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check RFC 9309 robots.txt permission for a URL.")
    parser.add_argument("--url", required=True, help="Target URL to check.")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT, help="User-Agent token.")
    args = parser.parse_args(argv)

    decision = check_url_allowed(args.url, user_agent=args.user_agent)
    print(json.dumps(asdict(decision), indent=2))
    return 0 if decision.allowed else 1


if __name__ == "__main__":
    sys.exit(main())
