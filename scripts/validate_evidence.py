"""Validate provenance and publication eligibility (Python 3.10+).
Install jsonschema>=4.18,<5. Run: python scripts/validate_evidence.py [record.json ...]
Records are individual JSON objects; no linguistic claims are generated.
"""
import json
import sys
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def validate_registry(registry):
    if registry.get("schemaVersion") != 1 or not isinstance(registry.get("sources"), list):
        raise ValueError("Invalid source registry version or structure")
    sources = {}
    for source in registry["sources"]:
        for key in ("id", "title", "edition", "locator", "url", "scope", "review", "redistribution"):
            if not isinstance(source.get(key), str) or not source[key].strip():
                raise ValueError(f"Missing source field: {key}")
        if source["id"] != source["id"].strip():
            raise ValueError("Source ID has surrounding whitespace")
        for key, allowed in {
            "scope": {"encoding", "linguistics"},
            "review": {"pending", "source-checked", "specialist-reviewed"},
            "redistribution": {"reference-only", "public-domain", "permitted"},
        }.items():
            if source[key] not in allowed:
                raise ValueError(f"Invalid source {key}: {source[key]}")
        if source["id"] in sources:
            raise ValueError(f"Duplicate source ID: {source['id']}")
        sources[source["id"]] = source
    return sources

def validate_record(record, validator, sources, publication=False):
    validator.validate(record)
    if not record["id"].strip():
        raise ValueError("Blank record ID")
    if record["review"]["status"] == "specialist-reviewed" and not record["review"].get("reviewer", "").strip():
        raise ValueError("Blank specialist reviewer")
    linguistic_source = False
    for citation in record["evidence"]:
        source = sources.get(citation["sourceId"])
        if source is None:
            raise ValueError(f"Unknown source: {citation['sourceId']}")
        if not citation["locator"].strip():
            raise ValueError("Blank citation locator")
        if source["scope"] == "linguistics":
            linguistic_source = True
        if publication:
            if source["review"] not in ("source-checked", "specialist-reviewed"):
                raise ValueError("Unreviewed source")
            # Legacy v1 citations have no role and retain the conservative gate.
            reproduces_text = record["kind"] == "source-text" or "original" in record
            supplies_original = citation.get("role") in (None, "original-text", "both")
            if reproduces_text and supplies_original and source["redistribution"] not in ("public-domain", "permitted"):
                raise ValueError("Source text redistribution not authorized")
    if publication:
        if record["kind"] != "encoding" and not linguistic_source:
            raise ValueError("Linguistic publication requires a linguistic source; classification cannot be established from encoding references alone")
        required = ("source-checked", "specialist-reviewed") if record["kind"] == "encoding" else ("specialist-reviewed",)
        if record["review"]["status"] not in required:
            raise ValueError("Record not eligible for publication")
        if record["kind"] != "encoding" and record["language"] in ("undetermined", "not-applicable"):
            raise ValueError("Language classification unresolved")

def main():
    validators = {}
    for version in (1, 2):
        schema = load(ROOT / f"schemas/evidence-v{version}.schema.json")
        Draft202012Validator.check_schema(schema)
        validators[version] = Draft202012Validator(schema, format_checker=FormatChecker())
    sources = validate_registry(load(ROOT / "data/sources.json"))
    args = sys.argv[1:]
    publication = "--publication" in args
    for path in args:
        if path != "--publication":
            record = load(path)
            # Any explicit role selects v2; mixed or invalid roles fail schema validation.
            citations = record.get("evidence", []) if isinstance(record, dict) else []
            version = 2 if isinstance(citations, list) and any(isinstance(c, dict) and "role" in c for c in citations) else 1
            validate_record(record, validators[version], sources, publication)
    print("Registry, schema and supplied records validated; not a scholarly review.")

if __name__ == "__main__":
    main()
