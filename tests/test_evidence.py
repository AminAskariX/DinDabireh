"""Regression tests using synthetic placeholders, not linguistic evidence."""
import copy
import unittest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from scripts.validate_evidence import ROOT, load, validate_registry, validate_record

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        schema = load(ROOT / "schemas/evidence-v1.schema.json")
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema, format_checker=FormatChecker())
        self.registry = load(ROOT / "data/sources.json")
        self.sources = validate_registry(self.registry)
        self.record = {
            "id": "synthetic-test", "kind": "encoding", "language": "not-applicable",
            "value": "TEST ONLY", "evidence": [{"sourceId": "unicode-17-avestan", "locator": "test locator"}],
            "review": {"status": "source-checked"}
        }

    def check(self, publication=False):
        validate_record(self.record, self.validator, self.sources, publication)

    def test_encoding(self):
        self.check(True)

    def test_duplicate_source(self):
        self.registry["sources"].append(copy.deepcopy(self.registry["sources"][0]))
        with self.assertRaises(ValueError):
            validate_registry(self.registry)

    def test_unknown_source(self):
        self.record["evidence"][0]["sourceId"] = "missing"
        with self.assertRaises(ValueError):
            self.check()

    def test_blank_locator(self):
        self.record["evidence"][0]["locator"] = " "
        with self.assertRaises(ValueError):
            self.check()

    def test_pending_record(self):
        self.record["review"]["status"] = "pending"
        self.check()
        with self.assertRaises(ValueError):
            self.check(True)

    def test_pending_source(self):
        self.record["evidence"][0]["sourceId"] = "unicode-17-ucd"
        self.sources["unicode-17-ucd"]["review"] = "pending"
        with self.assertRaises(ValueError):
            self.check(True)

    def test_restricted_source_text(self):
        self.record.update(kind="source-text", language="old-avestan",
                           review={"status":"specialist-reviewed","reviewer":"TEST ONLY","date":"2026-01-01"})
        with self.assertRaisesRegex(ValueError, "redistribution"):
            self.check(True)

    def test_embedded_original_requires_redistribution_permission(self):
        source = self.sources["ut-avestan"]
        source["review"] = "source-checked"
        self.record["evidence"][0]["sourceId"] = "ut-avestan"
        self.record.update(kind="translation", language="old-avestan",
                           original="TEST ONLY", scheme="test",
                           review={"status":"specialist-reviewed","reviewer":"TEST ONLY","date":"2026-01-01"})
        self.check()
        with self.assertRaisesRegex(ValueError, "redistribution"):
            self.check(True)
        source["redistribution"] = "permitted"
        self.check(True)

    def test_translation_requires_original(self):
        self.record.update(kind="translation", language="old-avestan", scheme="test")
        with self.assertRaises(ValidationError):
            self.check()

    def test_specialist_requires_identity(self):
        self.record["review"]["status"] = "specialist-reviewed"
        with self.assertRaises(ValidationError):
            self.check()

    def test_invalid_review_date(self):
        self.record["review"] = {"status":"specialist-reviewed","reviewer":"TEST ONLY","date":"invalid"}
        with self.assertRaises(ValidationError):
            self.check()

    def test_unresolved_language(self):
        self.sources["ut-avestan"]["review"] = "source-checked"
        self.sources["ut-avestan"]["redistribution"] = "permitted"
        self.record["evidence"][0]["sourceId"] = "ut-avestan"
        self.record.update(kind="translation", language="undetermined", original="TEST ONLY", scheme="test",
                           review={"status":"specialist-reviewed","reviewer":"TEST ONLY","date":"2026-01-01"})
        with self.assertRaisesRegex(ValueError, "classification"):
            self.check(True)

    def test_registry_invalid_enums(self):
        for key in ("scope", "review", "redistribution"):
            with self.subTest(key=key):
                registry = copy.deepcopy(self.registry)
                registry["sources"][0][key] = "TEST INVALID"
                with self.assertRaisesRegex(ValueError, "Invalid source " + key):
                    validate_registry(registry)

    def test_registry_whitespace_id(self):
        self.registry["sources"][0]["id"] += " "
        with self.assertRaisesRegex(ValueError, "whitespace"):
            validate_registry(self.registry)

    def test_blank_reviewer(self):
        self.record["review"] = {"status": "specialist-reviewed", "reviewer": " ", "date": "2026-01-01"}
        with self.assertRaisesRegex(ValueError, "Blank specialist reviewer"):
            self.check()

    def test_encoding_only_linguistic_claim(self):
        self.sources["unicode-17-avestan"]["redistribution"] = "permitted"
        self.record.update(kind="translation", language="old-avestan", original="TEST ONLY", scheme="test",
                           review={"status":"specialist-reviewed","reviewer":"TEST ONLY","date":"2026-01-01"})
        with self.assertRaisesRegex(ValueError, "requires a linguistic source"):
            self.check(True)


class CitationRoleTests(unittest.TestCase):
    def setUp(self):
        schema = load(ROOT / "schemas/evidence-v2.schema.json")
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema, format_checker=FormatChecker())
        self.sources = {
            "original": {"scope": "linguistics", "review": "source-checked", "redistribution": "permitted"},
            "reference": {"scope": "linguistics", "review": "source-checked", "redistribution": "reference-only"},
        }
        self.record = {
            "id": "synthetic-v2", "kind": "translation", "language": "old-avestan",
            "value": "TEST ONLY", "original": "TEST ONLY", "scheme": "test",
            "evidence": [
                {"sourceId": "original", "locator": "test", "role": "original-text"},
                {"sourceId": "reference", "locator": "test", "role": "supporting-reference"},
            ],
            "review": {"status": "specialist-reviewed", "reviewer": "TEST ONLY", "date": "2026-01-01"},
        }

    def check(self):
        validate_record(self.record, self.validator, self.sources, True)

    def test_reference_only_support_is_allowed(self):
        self.check()

    def test_restricted_original_is_rejected(self):
        self.sources["original"]["redistribution"] = "reference-only"
        with self.assertRaisesRegex(ValueError, "redistribution"):
            self.check()

    def test_both_role_requires_permission(self):
        self.record["evidence"][1]["role"] = "both"
        with self.assertRaisesRegex(ValueError, "redistribution"):
            self.check()

    def test_missing_original_role(self):
        self.record["evidence"][0]["role"] = "supporting-reference"
        with self.assertRaises(ValidationError):
            self.check()

    def test_mixed_versions_rejected(self):
        del self.record["evidence"][1]["role"]
        with self.assertRaises(ValidationError):
            self.check()

    def test_pending_support_rejected(self):
        self.sources["reference"]["review"] = "pending"
        with self.assertRaisesRegex(ValueError, "Unreviewed source"):
            self.check()

    def test_invalid_role_rejected(self):
        self.record["evidence"][1]["role"] = "unknown"
        with self.assertRaises(ValidationError):
            self.check()


if __name__ == "__main__":
    unittest.main()
