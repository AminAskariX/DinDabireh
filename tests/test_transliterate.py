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

    def test_logical_order_and_code_point_offsets(self):
        char = chr(0x10B00)
        original = "A" + char + "\u200f" + "e\u0301\n" + char
        result = self.run_engine(original, {
            char: Mapping("TEST", "fixture", "row 1", "independently-reviewed")
        })
        self.assertEqual(result["original"], original)
        self.assertEqual(result["indexUnit"], "unicode-code-point")
        self.assertEqual([t["index"] for t in result["tokens"]], list(range(len(original))))
        self.assertEqual("".join(t["original"] for t in result["tokens"]), original)
        self.assertEqual(result["output"], original.replace(char, "TEST"))
        self.assertFalse(result["complete"])

    def test_invalid_evidence_rejected(self):
        char = chr(0x10B00)
        for entry in (
            Mapping("TEST", "unknown", "row 1", "independently-reviewed"),
            Mapping("TEST", "fixture", " ", "independently-reviewed"),
            Mapping(" ", "fixture", "row 1", "independently-reviewed"),
        ):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                self.run_engine(char, {char: entry})

    def test_non_letter_mapping_keys_rejected(self):
        entry = Mapping("TEST", "fixture", "row 1", "independently-reviewed")
        for char in (chr(0x10B36), chr(0x10B39), "A", "", "AB"):
            with self.subTest(char=char), self.assertRaises(ValueError):
                self.run_engine(char, {char: entry})

    def test_explicit_language_and_scheme_required(self):
        for language, scheme in (("avestan", "test"), ("pazand", " "), ("", "test")):
            with self.subTest(language=language, scheme=scheme), self.assertRaises(ValueError):
                transliterate("", {}, language=language, scheme=scheme, source_ids=set())

    def test_all_block_nonletters_rejected(self):
        entry = Mapping("TEST", "fixture", "row 1", "independently-reviewed")
        for cp in range(0x10B36, 0x10B40):
            with self.subTest(cp=cp), self.assertRaises(ValueError):
                self.run_engine(chr(cp), {chr(cp): entry})

    def test_unmapped_supplementary_characters_preserved(self):
        original = "\U0001f600\U00010b36\u2067\U00010b39\u2069"
        result = self.run_engine(original, {})
        self.assertEqual(result["output"], original)
        self.assertEqual([t["index"] for t in result["tokens"]], list(range(5)))
        self.assertEqual("".join(t["original"] for t in result["tokens"]), original)
        self.assertFalse(result["complete"])

    def test_utf16_spans_for_expanding_mapping(self):
        char = chr(0x10B00)
        result = self.run_engine("A" + char + "😀", {
            char: Mapping("XYZ", "fixture", "row 1", "independently-reviewed")
        })
        tokens = result["tokens"]
        self.assertEqual([(t["sourceUtf16Start"], t["sourceUtf16End"]) for t in tokens], [(0, 1), (1, 3), (3, 5)])
        self.assertEqual([(t["outputUtf16Start"], t["outputUtf16End"]) for t in tokens], [(0, 1), (1, 4), (4, 6)])
        self.assertEqual(result["output"], "AXYZ😀")

    def test_invalid_unicode_scalars_rejected(self):
        for char in ("\ud800", "\udfff"):
            with self.subTest(char=repr(char)), self.assertRaisesRegex(ValueError, "Source contains an invalid Unicode scalar"):
                self.run_engine(char, {})
            with self.subTest(target=repr(char)), self.assertRaisesRegex(ValueError, "Mapping contains an invalid Unicode scalar"):
                self.run_engine("", {chr(0x10B00): Mapping(char, "fixture", "row 1", "independently-reviewed")})

    def test_token_review_provenance(self):
        char = chr(0x10B00)
        result = self.run_engine(char + "A", {
            char: Mapping("TEST", "fixture", "row 1", "independently-reviewed")
        })
        self.assertEqual(result["tokens"][0]["review"], "independently-reviewed")
        self.assertIsNone(result["tokens"][1]["review"])

    def test_output_direction_is_independent_of_source(self):
        char = chr(0x10B00)
        result = self.run_engine(char, {
            char: Mapping("TEST", "fixture", "row 1", "independently-reviewed")
        })
        self.assertEqual(result["direction"], "rtl")
        self.assertEqual(result["outputDirection"], "auto")
        self.assertEqual(result["output"], "TEST")

    def test_mapping_snapshot_uses_validated_entries(self):
        from collections.abc import Mapping as MappingABC
        char = chr(0x10B00)
        reviewed = Mapping("TEST", "fixture", "row 1", "independently-reviewed")
        pending = Mapping("UNREVIEWED", "fixture", "row 1", "pending")

        class ChangingMapping(MappingABC):
            def __init__(self):
                self.reads = 0
            def __iter__(self):
                return iter((char,))
            def __len__(self):
                return 1
            def __getitem__(self, key):
                if key != char:
                    raise KeyError(key)
                self.reads += 1
                return reviewed if self.reads == 1 else pending

        mappings = ChangingMapping()
        result = self.run_engine(char * 2, mappings)
        self.assertEqual(result["output"], "TESTTEST")
        self.assertEqual(mappings.reads, 1)

    def test_source_registry_iterable_is_snapshotted(self):
        first, second = chr(0x10B00), chr(0x10B01)
        entry = Mapping("TEST", "fixture", "row 1", "independently-reviewed")
        result = transliterate(first + second, {first: entry, second: entry},
                               language="pazand", scheme="synthetic-test",
                               source_ids=iter(["fixture"]))
        self.assertEqual(result["output"], "TESTTEST")
        self.assertTrue(result["complete"])

    def test_scalar_source_registry_rejected(self):
        char = chr(0x10B00)
        entry = Mapping("TEST", "f", "row 1", "independently-reviewed")
        for registry in ("fixture", b"fixture"):
            with self.subTest(registry=registry), self.assertRaisesRegex(ValueError, "Source registry"):
                transliterate(char, {char: entry}, language="pazand",
                              scheme="synthetic-test", source_ids=registry)

    def test_invalid_source_identifiers_rejected(self):
        for registry in ([""], [" "], [None], [42]):
            with self.subTest(registry=registry), self.assertRaisesRegex(ValueError, "invalid identifier"):
                transliterate("", {}, language="pazand", scheme="synthetic-test", source_ids=registry)

    def test_unhashable_source_identifiers_rejected(self):
        for registry in ([[]], [{}], [{"id": "fixture"}]):
            with self.subTest(registry=registry), self.assertRaisesRegex(ValueError, "invalid identifier"):
                transliterate("", {}, language="pazand", scheme="synthetic-test", source_ids=registry)

    def test_utf8_spans_preserve_exact_bytes(self):
        char = chr(0x10B00)
        original = "A" + char + "é😀"
        result = self.run_engine(original, {char: Mapping("éX", "fixture", "row 1", "independently-reviewed")})
        self.assertEqual(result["output"], "AéXé😀")
        for prefix, value, field in (("source", original, "original"), ("output", result["output"], "output")):
            encoded = value.encode("utf-8")
            end = 0
            for token in result["tokens"]:
                start = token[prefix + "Utf8Start"]
                self.assertEqual(start, end)
                end = token[prefix + "Utf8End"]
                self.assertEqual(encoded[start:end].decode("utf-8"), token[field])
            self.assertEqual(end, len(encoded))

    def test_malformed_mapping_fields_rejected(self):
        char = chr(0x10B00)
        for entry in (None, Mapping(None, "fixture", "row 1", "independently-reviewed"), Mapping("TEST", [], "row 1", "independently-reviewed"), Mapping("TEST", "fixture", None, "independently-reviewed")):
            with self.subTest(entry=entry), self.assertRaisesRegex(ValueError, "Invalid mapping evidence fields"):
                self.run_engine(char, {char: entry})

    def test_non_string_scheme_rejected(self):
        for scheme in (None, 42, []):
            with self.subTest(scheme=scheme), self.assertRaisesRegex(ValueError, "Explicit scheme required"):
                transliterate("", {}, language="pazand", scheme=scheme, source_ids=set())
