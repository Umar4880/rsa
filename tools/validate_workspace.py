"""Validate RSA workspace YAML and JSON files against JSON Schemas."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import jsonschema
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = ROOT_DIR / "schemas"

SCHEMA_MAP = {
    "student_profile": SCHEMAS_DIR / "student_profile.schema.json",
    "shortlist": SCHEMAS_DIR / "shortlist.schema.json",
    "recommenders": SCHEMAS_DIR / "recommenders.schema.json",
    "cv_data": SCHEMAS_DIR / "cv_data.schema.json",
}

TAUGHT_MASTERS_KEYS = (
    "academic_prerequisites",
    "mobility_motivation",
    "projects_experience",
    "language_profile",
)
RESEARCH_PHD_KEYS = (
    "pi_lab_alignment",
    "publications_execution",
    "academic_gpa",
    "research_proposal",
)


def load_schema(schema_name: str, schemas_dir: Path | None = None) -> dict[str, Any]:
    """Load a JSON schema by logical name."""
    base = schemas_dir or SCHEMAS_DIR
    schema_path = base / f"{schema_name}.schema.json"
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found: {schema_path}")
    return json.loads(schema_path.read_text(encoding="utf-8"))


def load_data_file(path: Path) -> Any:
    """Load YAML or JSON data file."""
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        return yaml.safe_load(raw)
    return json.loads(raw)


def _check_semantic_invariants(schema_name: str, data: Any) -> list[str]:
    """Perform cross-field deterministic validation beyond JSON Schema."""
    errors: list[str] = []
    if schema_name == "shortlist" and isinstance(data, dict):
        seen_keys: set[str] = set()
        seen_slugs: set[str] = set()
        for idx, prog in enumerate(data.get("programs", [])):
            key = prog.get("program_key")
            slug = prog.get("program_slug")
            if key in seen_keys:
                errors.append(f"programs[{idx}]: duplicate program_key '{key}'")
            elif key:
                seen_keys.add(key)
            if slug in seen_slugs:
                errors.append(f"programs[{idx}]: duplicate program_slug '{slug}'")
            elif slug:
                seen_slugs.add(slug)

            gates = prog.get("hard_gates", {})
            gate_vals = [
                gates.get("citizenship_residency"),
                gates.get("graduation_window"),
                gates.get("minimum_gpa"),
                gates.get("language_validity"),
                gates.get("funding_coverage"),
            ]
            overall = gates.get("overall_gate")
            if "FAIL" in gate_vals and overall != "FAIL":
                errors.append(
                    f"programs[{idx}] ({slug}): overall_gate must be FAIL when any gate is FAIL"
                )
            elif "FAIL" not in gate_vals and "FLAG" in gate_vals and overall == "PASS":
                errors.append(
                    f"programs[{idx}] ({slug}): overall_gate cannot be PASS when a gate is FLAG"
                )

            track = prog.get("degree_track")
            scores = prog.get("rubric_scores", {})
            if track == "taught_masters":
                extra = [k for k in RESEARCH_PHD_KEYS if k in scores]
                if extra:
                    errors.append(
                        f"programs[{idx}] ({slug}): taught_masters has research_phd rubric keys {extra}"
                    )
            elif track == "research_phd":
                extra = [k for k in TAUGHT_MASTERS_KEYS if k in scores]
                if extra:
                    errors.append(
                        f"programs[{idx}] ({slug}): research_phd has taught_masters rubric keys {extra}"
                    )

    if schema_name == "recommenders" and isinstance(data, dict):
        seen_ids: set[str] = set()
        for idx, rec in enumerate(data.get("recommenders", [])):
            rec_id = rec.get("recommender_id")
            if rec_id in seen_ids:
                errors.append(f"recommenders[{idx}]: duplicate recommender_id '{rec_id}'")
            elif rec_id:
                seen_ids.add(rec_id)
            max_load = rec.get("max_load_limit", 5)
            active = [
                a for a in rec.get("assignments", []) if a.get("status") != "declined"
            ]
            if len(active) > max_load:
                errors.append(
                    f"recommenders[{idx}] ({rec_id}): {len(active)} active assignments exceed max_load_limit {max_load}"
                )

    return errors


def validate_data(
    data: Any,
    schema_name: str,
    schemas_dir: Path | None = None,
) -> list[str]:
    """Validate an in-memory object against a named schema and semantic invariants."""
    schema = load_schema(schema_name, schemas_dir=schemas_dir)
    validator = jsonschema.Draft202012Validator(schema)
    errors: list[str] = []
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
        loc = ".".join(str(p) for p in err.path) or "<root>"
        errors.append(f"{loc}: {err.message}")
    if not errors:
        errors.extend(_check_semantic_invariants(schema_name, data))
    return errors


def validate_file(
    file_path: Path,
    schema_name: str,
    schemas_dir: Path | None = None,
) -> list[str]:
    """Load and validate a single YAML/JSON file."""
    try:
        data = load_data_file(file_path)
    except Exception as exc:
        return [f"{file_path}: failed to parse ({exc})"]
    return [f"{file_path}: {msg}" for msg in validate_data(data, schema_name, schemas_dir)]


def validate_workspace(
    workspace_dir: Path,
    schemas_dir: Path | None = None,
) -> dict[str, Any]:
    """Validate all standard state files present inside a workspace directory."""
    checked: list[str] = []
    errors: list[str] = []

    candidates: list[tuple[Path, str]] = [
        (workspace_dir / "profile" / "student_profile.yaml", "student_profile"),
        (workspace_dir / "tracking" / "shortlist.json", "shortlist"),
        (workspace_dir / "tracking" / "recommenders.json", "recommenders"),
    ]
    programs_dir = workspace_dir / "programs"
    if programs_dir.is_dir():
        for cv_json in sorted(programs_dir.glob("*/cv_data.json")):
            candidates.append((cv_json, "cv_data"))

    for path, schema_name in candidates:
        if path.exists():
            checked.append(str(path))
            errors.extend(validate_file(path, schema_name, schemas_dir=schemas_dir))

    return {
        "valid": len(errors) == 0,
        "checked_files": checked,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate RSA workspace files against schemas.")
    parser.add_argument(
        "--workspace",
        type=Path,
        default=ROOT_DIR / "workspace",
        help="Path to workspace directory.",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="Validate a single file instead of scanning the workspace.",
    )
    parser.add_argument(
        "--schema",
        choices=sorted(SCHEMA_MAP.keys()),
        default=None,
        help="Schema name when using --file.",
    )
    parser.add_argument(
        "--schemas-dir",
        type=Path,
        default=SCHEMAS_DIR,
        help="Directory containing *.schema.json files.",
    )
    args = parser.parse_args(argv)

    if args.file is not None:
        if args.schema is None:
            parser.error("--schema is required when --file is specified")
        errs = validate_file(args.file, args.schema, schemas_dir=args.schemas_dir)
        result = {"valid": len(errs) == 0, "checked_files": [str(args.file)], "errors": errs}
    else:
        result = validate_workspace(args.workspace, schemas_dir=args.schemas_dir)

    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
