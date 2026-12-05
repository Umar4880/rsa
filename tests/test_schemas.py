"""Tests for JSON Schemas and tools/validate_workspace.py."""

import json
from pathlib import Path

import yaml

from tools.program_key import make_program_key
from tools.validate_workspace import validate_data, validate_workspace


def test_valid_student_profile_and_rejects_missing_required():
    valid_profile = {
        "schema_version": "1.0",
        "personal": {
            "full_name": "Sara Ali",
            "citizenship": ["PK"],
            "residency_country": "PK",
            "erasmus_country_category": "partner",
        },
        "education": [
            {
                "degree_level": "bachelor",
                "degree_title": "B.Sc. Software Engineering",
                "field_of_study": "Software Engineering",
                "institution": "FAST NUCES",
                "country": "PK",
                "status": "completed",
                "gpa_raw": {"value": 3.7, "scale": 4.0},
                "gpa_normalized": {"scale_4_0": 3.7, "bavarian_grade": 1.45},
            }
        ],
        "language_tests": [
            {"test_type": "IELTS", "overall_score": 7.5, "test_date": "2025-10-12"}
        ],
        "target_goals": {
            "target_degree": "masters",
            "preferred_tracks": ["taught_masters"],
            "target_intakes": ["2027-09"],
            "target_fields": ["Distributed Systems"],
            "required_funding_level": "full_funding",
        },
    }
    assert validate_data(valid_profile, "student_profile") == []

    broken = {"schema_version": "1.0", "personal": {"full_name": "No Cit"}}
    errs = validate_data(broken, "student_profile")
    assert len(errs) >= 1


def test_shortlist_schema_enforces_track_keys_and_dual_deadlines():
    valid_shortlist = {
        "schema_version": "1.0",
        "last_updated": "2026-11-30T10:00:00Z",
        "programs": [
            {
                "program_key": make_program_key("Abo Akademi", "EDISS"),
                "program_slug": "erasmus-mundus-ediss",
                "program_name": "EDISS",
                "institution": "Abo Akademi University",
                "country": "Finland / Spain / Italy / Sweden",
                "degree_track": "taught_masters",
                "program_type": "erasmus_mundus",
                "source_url": "https://master-ediss.eu/",
                "last_verified_date": "2026-11-30",
                "deadlines": {
                    "scholarship_deadline": "2027-01-15",
                    "self_funded_deadline": None,
                },
                "funding": {
                    "coverage_type": "full_funding",
                    "stipend_monthly": 1400,
                    "currency": "EUR",
                    "tuition_waived": True,
                    "estimated_living_cost_monthly": 1150,
                    "living_cost_source_url": "https://migri.fi/en/income-requirement-for-students",
                    "net_monthly_surplus": 250,
                    "net_sufficiency": "surplus",
                    "source_url": "https://master-ediss.eu/",
                    "last_verified_date": "2026-11-30",
                },
                "hard_gates": {
                    "citizenship_residency": "PASS",
                    "graduation_window": "PASS",
                    "minimum_gpa": "PASS",
                    "language_validity": "PASS",
                    "funding_coverage": "PASS",
                    "overall_gate": "PASS",
                },
                "rubric_scores": {
                    "academic_prerequisites": 90,
                    "mobility_motivation": 88,
                    "projects_experience": 82,
                    "language_profile": 85,
                    "weighted_score": 87.05,
                    "weighted_fraction": "1741/20",
                },
                "application_status": "shortlisted",
            }
        ],
    }
    assert validate_data(valid_shortlist, "shortlist") == []

    # Missing self_funded_deadline key + mismatched PhD rubric key must fail
    bad_shortlist = json.loads(json.dumps(valid_shortlist))
    del bad_shortlist["programs"][0]["deadlines"]["self_funded_deadline"]
    bad_shortlist["programs"][0]["rubric_scores"]["pi_lab_alignment"] = 50
    errs = validate_data(bad_shortlist, "shortlist")
    assert errs


def test_validate_workspace_end_to_end(tmp_path: Path):
    ws = tmp_path / "workspace"
    (ws / "profile").mkdir(parents=True)
    (ws / "tracking").mkdir(parents=True)
    (ws / "programs" / "demo-prog").mkdir(parents=True)
    (ws / "profile" / "student_profile.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": "1.0",
                "personal": {"full_name": "Ali", "citizenship": ["PK"], "residency_country": "PK"},
                "education": [
                    {
                        "degree_level": "bachelor",
                        "degree_title": "BSc CS",
                        "field_of_study": "CS",
                        "institution": "Uni",
                        "country": "PK",
                        "status": "completed",
                    }
                ],
                "target_goals": {
                    "target_degree": "masters",
                    "preferred_tracks": ["taught_masters"],
                    "target_intakes": ["2027-09"],
                    "target_fields": ["AI"],
                },
            }
        ),
        encoding="utf-8",
    )
    (ws / "tracking" / "recommenders.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "last_updated": "2026-11-30T10:00:00Z",
                "recommenders": [
                    {
                        "recommender_id": "prof-khan",
                        "full_name": "Dr. Tariq Khan",
                        "institution": "NUST",
                        "relationship_type": "thesis_advisor",
                        "evidentiary_angle": "Research independence",
                        "max_load_limit": 4,
                        "assignments": [
                            {
                                "program_slug": "demo-prog",
                                "upload_deadline": "2027-01-15",
                                "angle_for_program": "Thesis depth in distributed ML",
                                "status": "requested",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (ws / "programs" / "demo-prog" / "cv_data.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "program_slug": "demo-prog",
                "style": "europass",
                "personal": {"full_name": "Ali", "email": "ali@example.edu"},
                "education": [
                    {
                        "degree": "B.Sc. Computer Science",
                        "institution": "Uni",
                        "start_date": "2021-09",
                        "end_date": "2025-06",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    report = validate_workspace(ws)
    assert report["valid"] is True
    assert len(report["checked_files"]) == 3
