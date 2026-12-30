"""Offline reproducibility checks for the source-checked encoding inventory."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.build_avestan_inventory import UCD_SHA256, build_inventory, build_verified_inventory
from scripts.validate_evidence import ROOT, load

DATA = ROOT / "data/unicode"
EXCERPT_SHA256 = "d98bbcc7d5a1f9c759b998c55bf6b1441c78ced8467dd8c0457c9b560eaab212"


class VerifiedInventoryTests(unittest.TestCase):
    def test_exact_reproduction_from_pinned_excerpt(self):
        raw = (DATA / "UnicodeData-17.0.0-Avestan.txt").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EXCERPT_SHA256)
        expected = build_inventory(raw)
        expected.update(inputSha256=UCD_SHA256, review="source-checked")
        file = DATA / "avestan-17.0.0.json"
        self.assertEqual(load(file), expected)
        self.assertEqual(file.read_bytes(), (json.dumps(expected, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        self.assertEqual(sum(e.get("pazandSpecific", False) for e in expected["entries"]), 1)

    def test_registry_and_license(self):
        source = next(s for s in load(ROOT / "data/sources.json")["sources"] if s["id"] == "unicode-17-ucd")
        self.assertEqual(source["sha256"], UCD_SHA256)
        self.assertEqual(source["review"], "source-checked")
        self.assertEqual(source["redistribution"], "permitted")
        self.assertIn("UNICODE LICENSE V3", (DATA / "LICENSE.txt").read_text(encoding="utf-8"))
        self.assertIn("Version 17.0.0", (DATA / "UCD-ReadMe-17.0.0.txt").read_text(encoding="utf-8"))

    def test_excerpt_cannot_be_substituted_for_full_ucd(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            build_verified_inventory((DATA / "UnicodeData-17.0.0-Avestan.txt").read_bytes())

    def test_cli_rejects_caller_selected_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out.json"
            run = subprocess.run([sys.executable, str(ROOT / "scripts/build_avestan_inventory.py"), str(DATA / "UnicodeData-17.0.0-Avestan.txt"), str(output), "--expected-sha256", EXCERPT_SHA256], capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertFalse(output.exists())
            self.assertIn("pinned", run.stderr)
