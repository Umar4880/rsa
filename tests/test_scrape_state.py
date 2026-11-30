"""Tests for NFKD+SHA-1 program keys and atomic seen_programs.json manager."""

from pathlib import Path

from tools.program_key import make_program_key, make_program_slug
from tools.scrape_state import (
    load_state,
    record_parser_health,
    register_candidate,
    save_state_atomic,
    update_program_status,
)


def test_nfkd_program_key_deduplicates_accents_and_punctuation():
    k1 = make_program_key("Université Paris-Saclay", "Master Data & AI")
    k2 = make_program_key("Universite Paris Saclay", "Master Data AI")
    assert k1 == k2
    assert k1.startswith("universite_paris_saclay_master_data_ai_")
    assert len(k1.rsplit("_", 1)[-1]) == 8

    slug = make_program_slug("ETH Zürich", "CS PhD Fellowship")
    assert slug == "eth-zurich-cs-phd-fellowship"


def test_atomic_scrape_state_and_parser_health(tmp_path: Path):
    state_file = tmp_path / "seen_programs.json"
    state = load_state(state_file)

    is_new1, key1, _ = register_candidate(
        state,
        institution="Åbo Akademi University",
        program_name="EDISS Erasmus Mundus",
        source_url="https://master-ediss.eu/",
        http_status=200,
        content_text="Official call",
    )
    assert is_new1 is True

    # Accent-free duplicate resolves to same key and reports is_new=False
    is_new2, key2, _ = register_candidate(
        state,
        institution="Abo Akademi University",
        program_name="EDISS Erasmus Mundus",
        source_url="https://master-ediss.eu/",
        http_status=200,
        content_text="Official call",
    )
    assert is_new2 is False
    assert key1 == key2

    update_program_status(state, key1, "shortlisted", notes="Verified call")
    for _ in range(3):
        rec = record_parser_health(state, "https://broken.example.edu/call", ok=False, status_code=503)
    assert rec["circuit_open"] is True
    assert rec["consecutive_failures"] == 3

    rec_ok = record_parser_health(state, "https://broken.example.edu/call", ok=True, status_code=200)
    assert rec_ok["circuit_open"] is False
    assert rec_ok["consecutive_failures"] == 0

    save_state_atomic(state_file, state)
    reloaded = load_state(state_file)
    assert reloaded["programs"][key1]["status"] == "shortlisted"
    assert not list(tmp_path.glob(".seen_*.tmp"))
