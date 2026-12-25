"""Mechanical transliteration using externally reviewed mappings, never inferred names."""
from dataclasses import dataclass
import unicodedata

@dataclass(frozen=True)
class Mapping:
    target: str
    source_id: str
    locator: str
    review: str

def transliterate(original, mappings, *, language, scheme, source_ids):
    if language not in {"old-avestan", "younger-avestan", "pazand"}:
        raise ValueError("Explicit language required")
    if not scheme.strip():
        raise ValueError("Explicit scheme required")
    for char, entry in mappings.items():
        if len(char) != 1 or not 0x10B00 <= ord(char) <= 0x10B35 or unicodedata.category(char) != "Lo":
            raise ValueError("Invalid mapping key")
        if (entry.review != "independently-reviewed" or
                entry.source_id not in source_ids or not entry.locator.strip()
                or not entry.target.strip()):
            raise ValueError("Mapping lacks reviewed evidence")
    tokens = []
    for index, char in enumerate(original):
        entry = mappings.get(char)
        pazand_mismatch = ord(char) == 0x10B35 and language != "pazand"
        if pazand_mismatch:
            entry = None
        tokens.append({
            "index": index, "original": char,
            "output": entry.target if entry else char,
            "status": "language-mismatch" if pazand_mismatch else ("mapped" if entry else "preserved"),
            "sourceId": entry.source_id if entry else None,
            "locator": entry.locator if entry else None,
        })
    return {"original": original, "language": language, "scheme": scheme,
            "direction": "rtl", "indexUnit": "unicode-code-point", "tokens": tokens,
            "complete": all(t["status"] == "mapped" or
                            t["original"].isspace() for t in tokens),
            "output": "".join(t["output"] for t in tokens)}
