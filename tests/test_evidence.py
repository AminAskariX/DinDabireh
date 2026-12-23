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
        with self.assertRaises(ValueError):
            self.check(True)

    def test_restricted_source_text(self):
        self.record.update(kind="source-text", language="old-avestan",
                           review={"status":"specialist-reviewed","reviewer":"TEST ONLY","date":"2026-01-01"})
        with self.assertRaisesRegex(ValueError, "redistribution"):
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
        self.record.update(kind="translation", language="undetermined", original="TEST ONLY", scheme="test",
                           review={"status":"specialist-reviewed","reviewer":"TEST ONLY","date":"2026-01-01"})
        with self.assertRaisesRegex(ValueError, "classification"):
            self.check(True)

if __name__ == "__main__":
    unittest.main()
