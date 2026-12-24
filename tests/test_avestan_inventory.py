"""Synthetic encoding fixtures only; not a linguistic dataset."""
import hashlib
import json
import unittest
from scripts.build_avestan_inventory import build_inventory, START, END

def fixture():
    rows = []
    for cp in range(START, END + 1):
        if 0x10B36 <= cp <= 0x10B38:
            continue
        category = "Lo" if cp <= 0x10B35 else "Po"
        rows.append(";".join([f"{cp:X}", "TEST ONLY", category, "0", "R" if category == "Lo" else "ON"] + [""] * 10))
    return ("\n".join(rows) + "\n").encode("utf-8")

class InventoryTests(unittest.TestCase):
    def test_complete_block(self):
        result = build_inventory(fixture())
        entries = result["entries"]
        self.assertEqual(len(entries), 64)
        self.assertEqual(sum(e["assigned"] for e in entries), 61)
        self.assertEqual(sum(e.get("generalCategory") == "Lo" for e in entries), 54)
        self.assertEqual(sum(e.get("generalCategory") == "Po" for e in entries), 7)
        self.assertEqual([e["codePoint"] for e in entries if not e["assigned"]],
                         ["U+10B36", "U+10B37", "U+10B38"])
        self.assertEqual(result["review"], "pending")
        self.assertEqual(result["inputSha256"], hashlib.sha256(fixture()).hexdigest())

    def test_exact_roundtrip(self):
        result = build_inventory(fixture())
        text = "".join(e["character"] for e in result["entries"] if e["assigned"])
        self.assertEqual(text.encode("utf-8").decode("utf-8"), text)
        self.assertEqual(json.loads(json.dumps(text, ensure_ascii=False)), text)
        self.assertEqual([ord(c) for c in text],
                         list(range(START, 0x10B36)) + list(range(0x10B39, END + 1)))

    def test_duplicate(self):
        raw = fixture()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            build_inventory(raw + raw.splitlines()[0] + b"\n")

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "repertoire"):
            build_inventory(b"\n".join(fixture().splitlines()[1:]))

    def test_category(self):
        with self.assertRaisesRegex(ValueError, "category"):
            build_inventory(fixture().replace(b";Lo;", b";Po;", 1))

    def test_bidi(self):
        with self.assertRaisesRegex(ValueError, "bidirectional"):
            build_inventory(fixture().replace(b";Lo;0;R;", b";Lo;0;L;", 1))
        with self.assertRaisesRegex(ValueError, "bidirectional"):
            build_inventory(fixture().replace(b";Po;0;ON;", b";Po;0;R;", 1))

    def test_malformed(self):
        with self.assertRaisesRegex(ValueError, "Malformed"):
            build_inventory(fixture() + b"bad row\n")

if __name__ == "__main__":
    unittest.main()
