"""Generate encoding metadata, not transliteration or linguistic claims.

Input: UnicodeData.txt from Unicode 17.0.0:
https://www.unicode.org/Public/17.0.0/ucd/UnicodeData.txt
Keep the upstream license with any redistributed data.
The caller must independently verify the input version and provenance.
"""
import argparse
import hashlib
import json
from pathlib import Path

# Support both the existing direct CLI and package imports.
if __package__:
    from .avestan import START, END, classify_code_point
else:
    from avestan import START, END, classify_code_point

def build_inventory(raw):
    assigned = {}
    for line in raw.decode("utf-8").splitlines():
        if not line.strip():
            continue
        fields = line.split(";")
        if len(fields) != 15:
            raise ValueError("Malformed UnicodeData row")
        cp = int(fields[0], 16)
        if not START <= cp <= END:
            continue
        if cp in assigned:
            raise ValueError("Duplicate Avestan code point")
        assigned[cp] = fields
    expected = {
        cp for cp in range(START, END + 1)
        if classify_code_point(cp) != "avestan-unassigned"
    }
    if set(assigned) != expected:
        raise ValueError("Unexpected Avestan repertoire; check UCD version")
    entries = []
    for cp in range(START, END + 1):
        fields = assigned.get(cp)
        entry = {"codePoint": f"U+{cp:05X}", "assigned": fields is not None}
        if fields is not None:
            category = fields[2]
            classification = classify_code_point(cp)
            expected_category = "Po" if classification == "avestan-punctuation" else "Lo"
            if category != expected_category:
                raise ValueError("Unexpected general category")
            expected_bidi = "R" if category == "Lo" else "ON"
            if fields[4] != expected_bidi:
                raise ValueError("Unexpected bidirectional class")
            entry.update(character=chr(cp), name=fields[1],
                         generalCategory=category, bidiClass=fields[4],
                         pazandSpecific=(classification == "pazand-specific-letter"))
        entries.append(entry)
    return {
        "targetUnicodeVersion": "17.0.0",
        "inputSha256": hashlib.sha256(raw).hexdigest(),
        "sourceId": "unicode-17-ucd",
        "review": "pending",
        "entries": entries,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ucd", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-sha256", required=True, help="Independently verified upstream file digest")
    args = parser.parse_args()
    raw = args.ucd.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.expected_sha256.lower():
        parser.error("UCD SHA-256 mismatch")
    inventory = build_inventory(raw)
    args.output.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
