"""Tests for deterministic gate checks, Fraction scoring, deadline sweeps, and 48h URL expiry."""

from datetime import datetime, timezone
from fractions import Fraction

from tools.program_key import make_program_key
from tools.rank_state import (
    assign_priority_tier,
    check_url_freshness,
    compute_funding_adequacy,
    compute_weighted_fraction,
    evaluate_funding_gate,
    evaluate_language_gate,
    rank_shortlist,
)


def _sample_profile(ielts_date: str = "2025-06-01") -> dict:
    return {
        "schema_version": "1.0",
        "personal": {
            "full_name": "Amina Noor",
            "citizenship": ["PK"],
            "residency_country": "PK",
            "erasmus_country_category": "partner",
        },
        "education": [
            {
                "degree_level": "bachelor",
                "degree_title": "B.Sc. Computer Science",
                "field_of_study": "Computer Science",
                "institution": "NUST",
                "country": "PK",
                "graduation_date": "2025-06-30",
                "status": "completed",
                "gpa_raw": {"value": 3.82, "scale": 4.0},
                "gpa_normalized": {"scale_4_0": 3.82, "bavarian_grade": 1.27},
            }
        ],
        "language_tests": [
            {
                "test_type": "IELTS",
                "overall_score": 7.5,
                "test_date": ielts_date,
                "cefr_level": "C1",
            }
        ],
        "target_goals": {
            "target_degree": "either",
            "preferred_tracks": ["taught_masters", "research_phd"],
            "target_intakes": ["2027-09"],
            "target_fields": ["Machine Learning"],
        },
    }


def _make_prog(
    inst: str,
    name: str,
    slug: str,
    track: str,
    scores: dict,
    schol_dl: str = "2027-01-15",
    self_dl: str = "2027-04-30",
    checked_at: str = "2026-11-29T12:00:00Z",
) -> dict:
    return {
        "program_key": make_program_key(inst, name),
        "program_slug": slug,
        "program_name": name,
        "institution": inst,
        "country": "EU",
        "degree_track": track,
        "program_type": "erasmus_mundus" if track == "taught_masters" else "funded_phd",
        "source_url": "https://example.edu/call",
        "last_verified_date": "2026-11-29",
        "url_last_checked_at": checked_at,
        "url_reachable": True,
        "deadlines": {
            "scholarship_deadline": schol_dl,
            "self_funded_deadline": self_dl,
        },
        "hard_gates": {
            "citizenship_residency": "PASS",
            "graduation_window": "PASS",
            "minimum_gpa": "PASS",
            "language_validity": "PASS",
            "overall_gate": "PASS",
            "notes": [],
        },
        "rubric_scores": {**scores, "weighted_score": 0.0, "weighted_fraction": "0"},
        "priority_tier": "unranked",
        "application_status": "shortlisted",
    }


def test_exact_fraction_scoring_both_tracks():
    # taught_masters: 0.35*90 + 0.30*85 + 0.20*80 + 0.15*75 = 31.5 + 25.5 + 16 + 11.25 = 84.25 = 337/4
    tm_frac = compute_weighted_fraction(
        "taught_masters",
        {
            "academic_prerequisites": 90,
            "mobility_motivation": 85,
            "projects_experience": 80,
            "language_profile": 75,
        },
    )
    assert tm_frac == Fraction(337, 4)

    # research_phd: 0.40*92 + 0.30*80 + 0.20*88 + 0.10*70 = 36.8 + 24 + 17.6 + 7 = 85.4 = 427/5
    phd_frac = compute_weighted_fraction(
        "research_phd",
        {
            "pi_lab_alignment": 92,
            "publications_execution": 80,
            "academic_gpa": 88,
            "research_proposal": 70,
        },
    )
    assert phd_frac == Fraction(427, 5)
    assert assign_priority_tier("PASS", phd_frac) == "tier_3_safety"
    assert assign_priority_tier("FAIL", phd_frac) == "disqualified"


def test_two_year_ielts_expiry_veto():
    # IELTS taken 2024-12-01 expires 2026-12-01, which is BEFORE scholarship_deadline 2027-01-15
    expired_profile = _sample_profile(ielts_date="2024-12-01")
    prog = _make_prog(
        "Abo Akademi",
        "EDISS",
        "erasmus-mundus-ediss",
        "taught_masters",
        {
            "academic_prerequisites": 95,
            "mobility_motivation": 95,
            "projects_experience": 95,
            "language_profile": 95,
        },
        schol_dl="2027-01-15",
    )
    gate, notes = evaluate_language_gate(expired_profile, prog)
    assert gate == "FAIL"
    assert any("expires 2026-12-01" in n for n in notes)

    ranked = rank_shortlist(
        {"schema_version": "1.0", "last_updated": "2026-11-30", "programs": [prog]},
        profile=expired_profile,
        as_of_dt=datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc),
    )
    out_prog = ranked["shortlist"]["programs"][0]
    assert out_prog["hard_gates"]["overall_gate"] == "FAIL"
    assert out_prog["priority_tier"] == "disqualified"


def test_48h_url_expiry_and_ranking_order():
    profile = _sample_profile(ielts_date="2025-06-01")
    p_fresh_top = _make_prog(
        "ETH Zurich",
        "PhD AI Fellowship",
        "eth-phd-ai",
        "research_phd",
        {
            "pi_lab_alignment": 95,
            "publications_execution": 85,
            "academic_gpa": 90,
            "research_proposal": 85,
        },
        schol_dl="2026-12-15",
        checked_at="2026-11-30T08:00:00Z",
    )
    p_stale_lower = _make_prog(
        "Abo Akademi",
        "EDISS",
        "erasmus-mundus-ediss",
        "taught_masters",
        {
            "academic_prerequisites": 85,
            "mobility_motivation": 80,
            "projects_experience": 75,
            "language_profile": 85,
        },
        schol_dl="2027-01-15",
        checked_at="2026-11-27T00:00:00Z",  # > 48 hours old on 2026-11-30
    )

    now_dt = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
    assert check_url_freshness(p_stale_lower, as_of_dt=now_dt)["url_stale"] is True
    assert check_url_freshness(p_fresh_top, as_of_dt=now_dt)["url_stale"] is False

    res = rank_shortlist(
        {"schema_version": "1.0", "last_updated": "2026-11-30", "programs": [p_stale_lower, p_fresh_top]},
        profile=profile,
        as_of_dt=now_dt,
    )
    assert [p["program_slug"] for p in res["shortlist"]["programs"]] == [
        "eth-phd-ai",
        "erasmus-mundus-ediss",
    ]
    assert res["sweep"]["stale_urls"] == ["erasmus-mundus-ediss"]
    assert res["sweep"]["urgent_deadlines"] == ["eth-phd-ai"]


def test_dynamic_funding_gate_and_live_visa_adequacy():
    # Multi-currency self-contained adequacy check without static JSON benchmarks
    jpy_mext = compute_funding_adequacy(
        {
            "coverage_type": "full_funding",
            "stipend_monthly": 144000,
            "currency": "JPY",
            "tuition_waived": True,
            "estimated_living_cost_monthly": 120000,
        }
    )
    assert jpy_mext["net_monthly_surplus"] == 24000.0
    assert jpy_mext["net_sufficiency"] == "surplus"

    eur_deficit = compute_funding_adequacy(
        {
            "coverage_type": "full_funding",
            "stipend_monthly": 800,
            "currency": "EUR",
            "tuition_waived": True,
            "estimated_living_cost_monthly": 1150,
        }
    )
    assert eur_deficit["net_monthly_surplus"] == -350.0
    assert eur_deficit["net_sufficiency"] == "deficit"

    profile = _sample_profile(ielts_date="2025-06-01")
    profile["target_goals"]["required_funding_level"] = "full_funding"

    p_tuition_only = _make_prog(
        "Uni A",
        "Partial Grant",
        "uni-a-partial",
        "taught_masters",
        {"academic_prerequisites": 90, "mobility_motivation": 90, "projects_experience": 90, "language_profile": 90},
    )
    p_tuition_only["funding"] = {
        "coverage_type": "tuition_only",
        "stipend_monthly": None,
        "currency": "EUR",
        "tuition_waived": True,
        "estimated_living_cost_monthly": 992,
    }
    gate, _ = evaluate_funding_gate(profile, p_tuition_only)
    assert gate == "FAIL"

    p_partial = _make_prog(
        "Uni B",
        "Half Stipend",
        "uni-b-half",
        "taught_masters",
        {"academic_prerequisites": 85, "mobility_motivation": 85, "projects_experience": 85, "language_profile": 85},
    )
    p_partial["funding"] = {
        "coverage_type": "tuition_plus_partial",
        "stipend_monthly": 500,
        "currency": "EUR",
        "tuition_waived": True,
        "estimated_living_cost_monthly": 992,
    }
    p_mext = _make_prog(
        "UTokyo",
        "MEXT PhD",
        "utokyo-mext-phd",
        "research_phd",
        {"pi_lab_alignment": 90, "publications_execution": 85, "academic_gpa": 90, "research_proposal": 88},
    )
    p_mext["funding"] = dict(jpy_mext)

    res = rank_shortlist(
        {"schema_version": "1.0", "last_updated": "2026-11-30", "programs": [p_tuition_only, p_partial, p_mext]},
        profile=profile,
        as_of_dt=datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc),
    )
    by_slug = {p["program_slug"]: p for p in res["shortlist"]["programs"]}
    assert by_slug["uni-a-partial"]["hard_gates"]["funding_coverage"] == "FAIL"
    assert by_slug["uni-a-partial"]["priority_tier"] == "disqualified"
    assert by_slug["uni-b-half"]["hard_gates"]["funding_coverage"] == "FLAG"
    assert by_slug["uni-b-half"]["funding"]["net_monthly_surplus"] == -492.0
    assert by_slug["uni-b-half"]["funding"]["net_sufficiency"] == "deficit"
    assert by_slug["utokyo-mext-phd"]["hard_gates"]["funding_coverage"] == "PASS"
    assert by_slug["utokyo-mext-phd"]["hard_gates"]["overall_gate"] == "PASS"
