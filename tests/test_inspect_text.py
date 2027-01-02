"""Technical source-preservation tests, not a linguistic dataset."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.avestan import classify_code_point, is_avestan_letter
from scripts.inspect_text import inspect_text, slice_source_utf16, replace_source_utf16, textarea_source_offset, replace_textarea_selection, source_textarea_offset
from scripts.build_avestan_inventory import build_inventory
from test_avestan_inventory import fixture


class SourceInspectionTests(unittest.TestCase):
    def test_entire_avestan_block(self):
        result = inspect_text("".join(chr(cp) for cp in range(0x10B00, 0x10B40)))
        self.assertEqual(result["counts"], {
            "avestan-letter": 53,
            "pazand-specific-letter": 1,
            "avestan-punctuation": 7,
            "avestan-unassigned": 3,
            "other": 0,
        })
        self.assertEqual(result["codePointLength"], 64)
        self.assertEqual(result["utf16Length"], 128)
        self.assertEqual(result["utf8ByteLength"], 256)
        self.assertEqual(result["tokens"][53]["category"], "pazand-specific-letter")
        self.assertTrue(all(is_avestan_letter(chr(cp)) for cp in range(0x10B00, 0x10B36)))
        self.assertFalse(any(is_avestan_letter(chr(cp)) for cp in range(0x10B36, 0x10B40)))

    def test_inventory_and_inspection_agree(self):
        for entry in build_inventory(fixture())["entries"]:
            cp = int(entry["codePoint"][2:], 16)
            category = inspect_text(chr(cp))["tokens"][0]["category"]
            self.assertEqual(entry["assigned"], category != "avestan-unassigned")
            if entry["assigned"]:
                self.assertEqual(entry["pazandSpecific"], category == "pazand-specific-letter")
                self.assertEqual(entry["generalCategory"], "Po" if category == "avestan-punctuation" else "Lo")

    def test_exact_mixed_direction_offsets(self):
        original = "\ufeffA\U00010b00\u200fف\U0001f600e\u0301\r\n"
        result = inspect_text(original)
        self.assertEqual(result["original"], original)
        self.assertEqual("".join(t["character"] for t in result["tokens"]), original)
        self.assertEqual(json.loads(json.dumps(result))["original"], original)
        utf16 = original.encode("utf-16-le")
        utf8 = original.encode("utf-8")
        for index, token in enumerate(result["tokens"]):
            self.assertEqual(token["index"], index)
            start = token["utf16Offset"] * 2
            end = start + token["utf16Length"] * 2
            self.assertEqual(utf16[start:end].decode("utf-16-le"), token["character"])
            start = token["utf8ByteOffset"]
            end = start + token["utf8ByteLength"]
            self.assertEqual(utf8[start:end].decode("utf-8"), token["character"])
        self.assertEqual(result["utf16Length"], len(utf16) // 2)
        self.assertEqual(result["utf8ByteLength"], len(utf8))
        self.assertEqual(result["counts"]["avestan-letter"], 1)

    def test_utf16_selection(self):
        original = "A\U00010b00\r\n\U00010b35"
        self.assertEqual(slice_source_utf16(original, 1, 3), original[1])
        self.assertEqual(slice_source_utf16(original, 3, 5), "\r\n")
        self.assertEqual(slice_source_utf16(original, 5, 7), original[-1])
        self.assertEqual(slice_source_utf16(original, 7, 7), "")
        for start, end in ((2, 2), (1, 2), (6, 7), (-1, 0), (0, 8), (3, 1), (True, 1)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                slice_source_utf16(original, start, end)

    def test_utf16_all_scalar_boundary_pairs(self):
        original = "\ufeffA\U00010b00\u2067ف\u2069\r\n\U0001f600e\u0301"
        boundaries = [0]
        for character in original:
            boundaries.append(boundaries[-1] + len(character.encode("utf-16-le")) // 2)
        for i, start in enumerate(boundaries):
            for j in range(i, len(boundaries)):
                with self.subTest(start=start, end=boundaries[j]):
                    self.assertEqual(slice_source_utf16(original, start, boundaries[j]), original[i:j])
        for offset in set(range(boundaries[-1] + 1)) - set(boundaries):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                slice_source_utf16(original, offset, offset)

    def test_utf16_replacement(self):
        original = "\ufeffA\U00010b00\r\n\u2067ف\u2069"
        self.assertEqual(replace_source_utf16(original, 2, 4, "\U00010b35"), original[:2] + "\U00010b35" + original[3:])
        self.assertEqual(replace_source_utf16(original, 4, 4, "X"), original[:3] + "X" + original[3:])
        self.assertEqual(replace_source_utf16(original, 4, 6, ""), original[:3] + original[5:])
        with self.assertRaises(ValueError):
            replace_source_utf16(original, 3, 4, "")
        with self.assertRaises(UnicodeError):
            replace_source_utf16(original, 0, 0, "\ud800")

    def test_textarea_source_offsets(self):
        original = "A\r\n\U00010b00\rف\n"
        for offset, expected in ((0, 0), (1, 1), (2, 3), (4, 5), (5, 6), (6, 7), (7, 8)):
            self.assertEqual(textarea_source_offset(original, offset), expected)
        for offset in (-1, 3, 8, True):
            with self.assertRaises(ValueError):
                textarea_source_offset(original, offset)
        self.assertEqual(textarea_source_offset("", 0), 0)

    def test_replace_textarea_selection(self):
        original = "A\r\n\U00010b00\rف\n"
        self.assertEqual(replace_textarea_selection(original, 2, 4, "X"), "A\r\nX\rف\n")
        self.assertEqual(replace_textarea_selection(original, 1, 2, ""), "A\U00010b00\rف\n")
        self.assertEqual(replace_textarea_selection(original, 4, 4, "Y"), "A\r\n\U00010b00Y\rف\n")
        for start, end in ((3, 4), (4, 2), (0, 8), (True, 2)):
            with self.assertRaises(ValueError):
                replace_textarea_selection(original, start, end, "")

    def test_source_textarea_offset_roundtrip(self):
        original = "A\r\n\U00010b00\rف\n"
        for offset in (0, 1, 2, 4, 5, 6, 7):
            self.assertEqual(source_textarea_offset(original, textarea_source_offset(original, offset)), offset)
        for offset in (2, 4, 9, -1, True):
            with self.assertRaises(ValueError):
                source_textarea_offset(original, offset)

    def test_empty_and_outside_block(self):
        result = inspect_text("")
        self.assertEqual(result["tokens"], [])
        self.assertEqual(result["codePointLength"], 0)
        self.assertEqual(sum(result["counts"].values()), 0)
        for cp in (0x10AFF, 0x10B40, 0x10FFFF):
            self.assertEqual(classify_code_point(cp), "other")
        self.assertFalse(is_avestan_letter(""))
        self.assertFalse(is_avestan_letter("AB"))

    def test_invalid_unicode_scalar(self):
        for cp in (-1, 0xD800, 0xDFFF, 0x110000):
            with self.subTest(cp=cp), self.assertRaises(ValueError):
                classify_code_point(cp)
        with self.assertRaises(ValueError):
            inspect_text("\ud800")

    def test_cli_preserves_bom_and_newlines(self):
        original = "\ufeff\U00010b35\r\n\u2067ف\u2069\r"
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.txt"
            raw = original.encode("utf-8")
            source.write_bytes(raw)
            proc = subprocess.run(
                [sys.executable, "-m", "scripts.inspect_text", str(source)],
                capture_output=True, check=True,
            )
            result = json.loads(proc.stdout)
            self.assertEqual(result["original"], original)
            self.assertEqual(source.read_bytes(), raw)

    def test_cli_rejects_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "invalid.txt"
            source.write_bytes(b"\xff")
            proc = subprocess.run(
                [sys.executable, "-m", "scripts.inspect_text", str(source)],
                capture_output=True,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(proc.stdout, b"")


if __name__ == "__main__":
    unittest.main()
