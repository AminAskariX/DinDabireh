"""Synthetic mappings only; no scholarly assertions."""
import unittest
from scripts.transliterate import Mapping, transliterate

class TransliterationTests(unittest.TestCase):
    def run_engine(self, original, mappings):
        return transliterate(original, mappings, language="pazand",
                             scheme="synthetic-test", source_ids={"fixture"})

    def test_preservation(self):
        original = chr(0x10B00) + " فارسی " + chr(0x10B35)
        result = self.run_engine(original, {})
        self.assertEqual(result["output"], original)
        self.assertEqual(result["original"], original)
        self.assertFalse(result["complete"])

    def test_mapping(self):
        char = chr(0x10B00)
        result = self.run_engine(char, {char: Mapping("TEST", "fixture", "row 1", "independently-reviewed")})
        self.assertEqual(result["output"], "TEST")
        self.assertEqual(result["tokens"][0]["original"], char)
        self.assertTrue(result["complete"])

    def test_pending_rejected(self):
        char = chr(0x10B00)
        with self.assertRaises(ValueError):
            self.run_engine(char, {char: Mapping("TEST", "fixture", "row 1", "pending")})

    def test_pazand_only_letter(self):
        char = chr(0x10B35)
        mappings = {char: Mapping("TEST", "fixture", "row 1", "independently-reviewed")}
        for language in ("old-avestan", "younger-avestan"):
            result = transliterate(char, mappings, language=language,
                                   scheme="synthetic-test", source_ids={"fixture"})
            self.assertEqual(result["output"], char)
            self.assertEqual(result["tokens"][0]["status"], "language-mismatch")
            self.assertFalse(result["complete"])
        self.assertEqual(self.run_engine(char, mappings)["output"], "TEST")
