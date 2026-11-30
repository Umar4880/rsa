"""Deterministic eligibility gates, Fraction weighted scoring, deadline sweep & 48h URL expiry."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

import yaml

TAUGHT_MASTERS_WEIGHTS: dict[str, Fraction] = {
    "academic_prerequisites": Fraction(35, 100),
    "mobility_motivation": Fraction(30, 100),
    "projects_experience": Fraction(20, 100),
    "language_profile": Fraction(15, 100),
}

RESEARCH_PHD_WEIGHTS: dict[str, Fraction] = {
    "pi_lab_alignment": Fraction(40, 100),
    "publications_execution": Fraction(30, 100),
    "academic_gpa": Fraction(20, 100),
    "research_proposal": Fraction(10, 100),
}

TWO_YEAR_VALIDITY_TESTS = frozenset({"IELTS", "TOEFL_iBT", "Duolingo"})


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    val = value.strip()
    if len(val) == 7 and val[4] == "-":
        val = f"{val}-01"
    try:
        return date.fromisoformat(val[:10])
    except ValueError:
        return None


def _parse_datetime_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    val = value.strip()
    if len(val) == 10:
        d = _parse_date(val)
        return datetime(d.year, d.month, d.day, tzinfo=timezone.utc) if d else None
    try:
        if val.endswith("Z"):
            val = val[:-1] + "+00:00"
        dt = datetime.fromisoformat(val)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def add_two_years(d: date) -> date:
    """Return exact calendar date + 2 years (handles Feb 29 -> Feb 28)."""
    try:
        return d.replace(year=d.year + 2)
    except ValueError:
        return d.replace(year=d.year + 2, day=28)


def evaluate_language_gate(
    profile: dict[str, Any],
    program: dict[str, Any],
    as_of: date | None = None,
) -> tuple[str, list[str]]:
    """Evaluate 2-year IELTS/TOEFL/Duolingo validity against program deadline."""
    ref_day = as_of or date.today()
    deadlines = program.get("deadlines", {})
    target_deadline = (
        _parse_date(deadlines.get("scholarship_deadline"))
        or _parse_date(deadlines.get("self_funded_deadline"))
        or ref_day
    )
    tests = profile.get("language_tests", [])
    if not tests:
        existing = program.get("hard_gates", {}).get("language_validity")
        if existing in {"PASS", "FLAG", "FAIL"}:
            return existing, ["No language tests on profile; retained existing gate"]
        return "FLAG", ["No language test recorded in student_profile.yaml"]

    notes: list[str] = []
    has_valid = False
    has_soon_expiring = False
    has_expired = False

    for test in tests:
        t_type = test.get("test_type", "other")
        t_date = _parse_date(test.get("test_date"))
        explicit_exp = _parse_date(test.get("expiry_date"))

        if t_type == "MOI":
            has_valid = True
            notes.append("MOI certificate present (verify consortium acceptance)")
            continue

        if t_type in TWO_YEAR_VALIDITY_TESTS and t_date is not None:
            computed_exp = add_two_years(t_date)
            expiry = min(explicit_exp, computed_exp) if explicit_exp else computed_exp
            if expiry < target_deadline:
                has_expired = True
                notes.append(
                    f"{t_type} ({t_date.isoformat()}) expires {expiry.isoformat()} before deadline {target_deadline.isoformat()}"
                )
            elif (expiry - target_deadline).days <= 30:
                has_soon_expiring = True
                has_valid = True
                notes.append(
                    f"{t_type} expires {expiry.isoformat()} within 30 days of deadline {target_deadline.isoformat()}"
                )
            else:
                has_valid = True
        elif explicit_exp is not None:
            if explicit_exp < target_deadline:
                has_expired = True
                notes.append(f"{t_type} expired {explicit_exp.isoformat()}")
            else:
                has_valid = True
        else:
            has_valid = True

    if has_valid and not has_soon_expiring:
        return "PASS", notes
    if has_valid and has_soon_expiring:
        return "FLAG", notes
    if has_expired:
        return "FAIL", notes
    return "FLAG", notes


def compute_funding_adequacy(funding: dict[str, Any] | None) -> dict[str, Any]:
    """Compute net monthly surplus and sufficiency directly from live stipend vs. visa living baseline."""
    if not funding:
        return {}
    updated = dict(funding)
    stipend = updated.get("stipend_monthly")
    if stipend is None:
        stipend = updated.get("stipend_monthly_eur")
    living = updated.get("estimated_living_cost_monthly")

    if stipend is not None and living is not None:
        surplus = round(float(stipend) - float(living), 2)
        updated["net_monthly_surplus"] = surplus
        if float(living) > 0:
            ratio = surplus / float(living)
            if ratio >= 0.20:
                updated["net_sufficiency"] = "surplus"
            elif surplus >= 0:
                updated["net_sufficiency"] = "sufficient"
            elif ratio >= -0.15:
                updated["net_sufficiency"] = "tight"
            else:
                updated["net_sufficiency"] = "deficit"
        else:
            updated["net_sufficiency"] = "surplus" if surplus > 0 else "sufficient"
    elif "net_sufficiency" not in updated:
        updated["net_sufficiency"] = "unknown"
    return updated


def _resolve_required_funding_level(profile: dict[str, Any]) -> str | None:
    goals = profile.get("target_goals", {})
    explicit = goals.get("required_funding_level")
    if explicit:
        return explicit
    legacy_map = {
        "full_scholarship_only": "full_funding",
        "partial_acceptable": "tuition_plus_partial",
        "self_funded_backup": "any",
    }
    return legacy_map.get(goals.get("funding_requirement", ""))


def evaluate_funding_gate(
    profile: dict[str, Any],
    program: dict[str, Any],
) -> tuple[str, list[str]]:
    """Compare program funding.coverage_type and live sufficiency against student's required_funding_level."""
    existing = program.get("hard_gates", {}).get("funding_coverage")
    req_level = _resolve_required_funding_level(profile)
    if req_level in {None, "any"}:
        return (existing if existing in {"PASS", "FLAG", "FAIL"} else "PASS"), []

    funding = program.get("funding") or {}
    coverage = funding.get("coverage_type")
    net_suff = funding.get("net_sufficiency")

    if req_level == "full_funding":
        if coverage in {"tuition_only", "self_funded"}:
            return "FAIL", [f"Program coverage '{coverage}' does not meet required_funding_level 'full_funding'"]
        if coverage == "tuition_plus_partial":
            return "FLAG", ["Program offers tuition_plus_partial while profile requires full_funding"]
        if coverage == "full_funding":
            if net_suff == "deficit":
                cur = funding.get("currency", "")
                return "FLAG", [
                    f"Full-funding stipend ({funding.get('stipend_monthly')} {cur}) is below live visa living baseline "
                    f"({funding.get('estimated_living_cost_monthly')} {cur})"
                ]
            return "PASS", []
        return "FLAG", ["Program funding.coverage_type not yet verified against required_funding_level 'full_funding'"]

    if req_level == "tuition_plus_partial":
        if coverage == "self_funded":
            return "FAIL", ["Self-funded program does not meet required_funding_level 'tuition_plus_partial'"]
        if coverage == "tuition_only":
            return "FLAG", ["Program offers tuition_only while profile requires tuition_plus_partial"]
        if coverage in {"full_funding", "tuition_plus_partial"}:
            return "PASS", []
        return "FLAG", ["Program funding.coverage_type not yet verified against required_funding_level 'tuition_plus_partial'"]

    if req_level == "tuition_only":
        if coverage == "self_funded":
            return "FAIL", ["Self-funded program does not meet required_funding_level 'tuition_only'"]
        if coverage in {"full_funding", "tuition_plus_partial", "tuition_only"}:
            return "PASS", []
        return "FLAG", ["Program funding.coverage_type not yet verified against required_funding_level 'tuition_only'"]

    return "PASS", []


def evaluate_hard_gates(
    profile: dict[str, Any],
    program: dict[str, Any],
    constraints: dict[str, Any] | None = None,
    as_of: date | None = None,
) -> dict[str, Any]:
    """Evaluate all 5 binary hard gates (including funding coverage) and derive overall_gate."""
    existing = dict(program.get("hard_gates", {}))
    notes: list[str] = list(existing.get("notes", []))
    rules = constraints or {}

    # 1. Citizenship / Residency
    cit_gate = existing.get("citizenship_residency", "PASS")
    personal = profile.get("personal", {})
    citizenships = {c.lower() for c in personal.get("citizenship", []) + personal.get("dual_citizenship", [])}
    excluded = {c.lower() for c in rules.get("excluded_citizenships", [])}
    allowed = {c.lower() for c in rules.get("allowed_citizenships", [])}
    if excluded and citizenships & excluded:
        cit_gate = "FAIL"
        notes.append("Citizenship matches program exclusion list")
    elif allowed and not (citizenships & allowed):
        cit_gate = "FAIL"
        notes.append("Citizenship not in program allowlist")
    elif program.get("program_type") == "erasmus_mundus" and personal.get("erasmus_country_category", "unknown") == "unknown":
        if cit_gate == "PASS":
            cit_gate = "FLAG"
            notes.append("Erasmus Programme vs. Partner country category is unknown")

    # 2. Graduation window
    grad_gate = existing.get("graduation_window", "PASS")
    req_grad_before = _parse_date(rules.get("required_graduation_before"))
    edu_list = profile.get("education", [])
    if req_grad_before and edu_list:
        latest_grad = max(
            (_parse_date(e.get("graduation_date")) for e in edu_list if _parse_date(e.get("graduation_date"))),
            default=None,
        )
        if latest_grad is None:
            if grad_gate == "PASS":
                grad_gate = "FLAG"
                notes.append("Graduation date missing for graduation window check")
        elif latest_grad > req_grad_before:
            grad_gate = "FAIL"
            notes.append(f"Graduation {latest_grad.isoformat()} is after cutoff {req_grad_before.isoformat()}")

    # 3. Minimum GPA
    gpa_gate = existing.get("minimum_gpa", "PASS")
    min_gpa_4 = rules.get("min_gpa_4_0")
    max_bavarian = rules.get("max_bavarian_grade")
    if (min_gpa_4 is not None or max_bavarian is not None) and edu_list:
        primary_edu = edu_list[-1]
        norm = primary_edu.get("gpa_normalized", {})
        val_4 = norm.get("scale_4_0")
        val_bav = norm.get("bavarian_grade")
        if min_gpa_4 is not None:
            if val_4 is None:
                if gpa_gate == "PASS":
                    gpa_gate = "FLAG"
                    notes.append("Normalized 4.0 GPA missing for minimum GPA check")
            elif float(val_4) < float(min_gpa_4):
                gpa_gate = "FAIL"
                notes.append(f"GPA {val_4}/4.0 below minimum {min_gpa_4}/4.0")
        if max_bavarian is not None:
            if val_bav is None:
                if gpa_gate == "PASS":
                    gpa_gate = "FLAG"
                    notes.append("Normalized Bavarian grade missing")
            elif float(val_bav) > float(max_bavarian):
                gpa_gate = "FAIL"
                notes.append(f"Bavarian grade {val_bav} worse than cutoff {max_bavarian}")

    # 4. Language validity (2-year IELTS/TOEFL check)
    lang_gate, lang_notes = evaluate_language_gate(profile, program, as_of=as_of)
    for ln in lang_notes:
        if ln not in notes:
            notes.append(ln)

    # 5. Funding coverage & live adequacy check
    funding_gate, funding_notes = evaluate_funding_gate(profile, program)
    for fn in funding_notes:
        if fn not in notes:
            notes.append(fn)

    gate_values = (cit_gate, grad_gate, gpa_gate, lang_gate, funding_gate)
    if "FAIL" in gate_values:
        overall = "FAIL"
    elif "FLAG" in gate_values:
        overall = "FLAG"
    else:
        overall = "PASS"

    return {
        "citizenship_residency": cit_gate,
        "graduation_window": grad_gate,
        "minimum_gpa": gpa_gate,
        "language_validity": lang_gate,
        "funding_coverage": funding_gate,
        "overall_gate": overall,
        "notes": notes,
    }


def compute_weighted_fraction(degree_track: str, rubric_scores: dict[str, Any]) -> Fraction:
    """Compute exact Fraction weighted score according to degree_track weights."""
    if degree_track == "taught_masters":
        weights = TAUGHT_MASTERS_WEIGHTS
    elif degree_track == "research_phd":
        weights = RESEARCH_PHD_WEIGHTS
    else:
        raise ValueError(f"Unsupported degree_track: {degree_track}")

    total = Fraction(0, 1)
    for key, weight in weights.items():
        if key not in rubric_scores:
            raise KeyError(f"Missing rubric subscore '{key}' for track '{degree_track}'")
        raw_val = rubric_scores[key]
        score_frac = Fraction(str(raw_val))
        if score_frac < 0 or score_frac > 100:
            raise ValueError(f"Rubric subscore '{key}'={raw_val} must be in [0, 100]")
        total += score_frac * weight
    return total


def format_fraction(frac: Fraction) -> str:
    return str(frac.numerator) if frac.denominator == 1 else f"{frac.numerator}/{frac.denominator}"


def assign_priority_tier(overall_gate: str, weighted_frac: Fraction) -> str:
    """Assign deterministic tier based on gate veto and exact Fraction score."""
    if overall_gate == "FAIL":
        return "disqualified"
    if weighted_frac >= Fraction(85, 1):
        return "tier_3_safety"
    if weighted_frac >= Fraction(70, 1):
        return "tier_2_target"
    return "tier_1_reach"


def check_url_freshness(
    program: dict[str, Any],
    as_of_dt: datetime | None = None,
    ttl_hours: int = 48,
) -> dict[str, Any]:
    """Check whether source URL verification has exceeded the 48-hour expiry window."""
    now = as_of_dt or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    else:
        now = now.astimezone(timezone.utc)

    checked_dt = _parse_datetime_utc(program.get("url_last_checked_at")) or _parse_datetime_utc(
        program.get("last_verified_date")
    )
    reachable = program.get("url_reachable", True)
    if checked_dt is None:
        return {
            "url_stale": True,
            "age_hours": None,
            "url_reachable": reachable,
            "reason": "Missing url_last_checked_at and last_verified_date",
        }

    age = now - checked_dt
    age_hours = round(age.total_seconds() / 3600.0, 2)
    stale = age > timedelta(hours=ttl_hours) or (reachable is False)
    reason = "URL unreachable" if reachable is False else (f"Exceeded {ttl_hours}h TTL" if stale else "Fresh")
    return {
        "url_stale": stale,
        "age_hours": age_hours,
        "url_reachable": reachable,
        "reason": reason,
    }


def compute_deadline_status(program: dict[str, Any], as_of: date | None = None) -> dict[str, Any]:
    """Compute days remaining and urgency for scholarship and self-funded deadlines."""
    ref = as_of or date.today()
    deadlines = program.get("deadlines", {})
    schol_d = _parse_date(deadlines.get("scholarship_deadline"))
    self_d = _parse_date(deadlines.get("self_funded_deadline"))

    def _days(d: date | None) -> int | None:
        return (d - ref).days if d is not None else None

    schol_days = _days(schol_d)
    self_days = _days(self_d)

    # Primary active deadline prefers scholarship_deadline, falls back to self_funded_deadline
    active_days = schol_days if schol_days is not None else self_days
    if active_days is None:
        urgency = "none"
    elif active_days < 0:
        urgency = "expired"
    elif active_days <= 7:
        urgency = "urgent_7d"
    elif active_days <= 30:
        urgency = "soon_30d"
    else:
        urgency = "upcoming"

    return {
        "scholarship_deadline": deadlines.get("scholarship_deadline"),
        "days_to_scholarship_deadline": schol_days,
        "self_funded_deadline": deadlines.get("self_funded_deadline"),
        "days_to_self_funded_deadline": self_days,
        "urgency": urgency,
    }


def _sort_key(program: dict[str, Any]) -> tuple[Any, ...]:
    gate = program.get("hard_gates", {}).get("overall_gate", "FLAG")
    gate_rank = 0 if gate == "PASS" else (1 if gate == "FLAG" else 2)
    frac = Fraction(program.get("rubric_scores", {}).get("weighted_fraction", "0"))
    deadlines = program.get("deadlines", {})
    earliest = deadlines.get("scholarship_deadline") or deadlines.get("self_funded_deadline") or "9999-12-31"
    return (gate_rank, -frac, earliest, program.get("program_key", ""))


def rank_shortlist(
    shortlist: dict[str, Any],
    profile: dict[str, Any] | None = None,
    as_of_dt: datetime | None = None,
    program_constraints: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Re-evaluate gates, Fraction weighted scores, 48h URL freshness, and deadline sweep."""
    now_dt = as_of_dt or datetime.now(timezone.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=timezone.utc)
    as_of_date = now_dt.date()
    constraints_map = program_constraints or {}

    updated_programs: list[dict[str, Any]] = []
    sweep_items: list[dict[str, Any]] = []

    for orig in shortlist.get("programs", []):
        prog = json.loads(json.dumps(orig))
        slug = prog.get("program_slug", "")

        if prog.get("funding") is not None:
            prog["funding"] = compute_funding_adequacy(prog["funding"])

        if profile is not None:
            prog["hard_gates"] = evaluate_hard_gates(
                profile,
                prog,
                constraints=constraints_map.get(slug),
                as_of=as_of_date,
            )
        else:
            gates = prog.get("hard_gates", {})
            vals = [
                gates.get("citizenship_residency", "PASS"),
                gates.get("graduation_window", "PASS"),
                gates.get("minimum_gpa", "PASS"),
                gates.get("language_validity", "PASS"),
                gates.get("funding_coverage", "PASS"),
            ]
            gates["overall_gate"] = "FAIL" if "FAIL" in vals else ("FLAG" if "FLAG" in vals else "PASS")
            prog["hard_gates"] = gates

        frac = compute_weighted_fraction(prog["degree_track"], prog["rubric_scores"])
        prog["rubric_scores"]["weighted_fraction"] = format_fraction(frac)
        prog["rubric_scores"]["weighted_score"] = round(float(frac), 4)
        prog["priority_tier"] = assign_priority_tier(prog["hard_gates"]["overall_gate"], frac)

        url_status = check_url_freshness(prog, as_of_dt=now_dt)
        deadline_info = compute_deadline_status(prog, as_of=as_of_date)

        updated_programs.append(prog)
        sweep_items.append(
            {
                "program_key": prog["program_key"],
                "program_slug": slug,
                "program_name": prog["program_name"],
                "degree_track": prog["degree_track"],
                "overall_gate": prog["hard_gates"]["overall_gate"],
                "weighted_score": prog["rubric_scores"]["weighted_score"],
                "weighted_fraction": prog["rubric_scores"]["weighted_fraction"],
                "priority_tier": prog["priority_tier"],
                **deadline_info,
                **url_status,
            }
        )

    updated_programs.sort(key=_sort_key)
    order_index = {p["program_key"]: idx for idx, p in enumerate(updated_programs)}
    sweep_items.sort(key=lambda item: order_index[item["program_key"]])

    new_shortlist = {
        "schema_version": shortlist.get("schema_version", "1.0"),
        "last_updated": now_dt.replace(microsecond=0).isoformat(),
        "programs": updated_programs,
    }
    return {
        "shortlist": new_shortlist,
        "sweep": {
            "as_of": now_dt.replace(microsecond=0).isoformat(),
            "total_programs": len(updated_programs),
            "stale_urls": [s["program_slug"] for s in sweep_items if s["url_stale"]],
            "urgent_deadlines": [
                s["program_slug"] for s in sweep_items if s["urgency"] in {"urgent_7d", "soon_30d"}
            ],
            "disqualified": [s["program_slug"] for s in sweep_items if s["overall_gate"] == "FAIL"],
            "items": sweep_items,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score, gate, and sweep scholarship shortlist.")
    parser.add_argument("--shortlist", type=Path, required=True, help="Path to shortlist.json.")
    parser.add_argument("--profile", type=Path, default=None, help="Path to student_profile.yaml.")
    parser.add_argument("--write", action="store_true", help="Write updated scores/tiers back to shortlist.json.")
    parser.add_argument("--as-of", type=str, default=None, help="Optional ISO date/datetime override.")
    args = parser.parse_args(argv)

    shortlist_data = json.loads(args.shortlist.read_text(encoding="utf-8"))
    profile_data = (
        yaml.safe_load(args.profile.read_text(encoding="utf-8"))
        if args.profile and args.profile.exists()
        else None
    )
    as_of_dt = _parse_datetime_utc(args.as_of) if args.as_of else None
    result = rank_shortlist(shortlist_data, profile=profile_data, as_of_dt=as_of_dt)

    if args.write:
        args.shortlist.write_text(
            json.dumps(result["shortlist"], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    print(json.dumps(result["sweep"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
