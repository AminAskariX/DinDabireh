"""Mechanical transliteration using externally reviewed mappings, never inferred names."""
from dataclasses import dataclass

if __package__:
    from .avestan import PAZAND_LETTER, is_avestan_letter
else:
    from avestan import PAZAND_LETTER, is_avestan_letter


@dataclass(frozen=True)
class Mapping:
    target: str
    source_id: str
    locator: str
    review: str

# Unicode 17.0, Avestan block: 54 contiguous letters U+10B00–U+10B35.
# https://www.unicode.org/versions/Unicode17.0.0/core-spec/chapter-10/ (10.7.1)
# https://www.unicode.org/charts/PDF/U10B00.pdf
# Technical classification only; no linguistic mapping is inferred.
def transliterate(original, mappings, *, language, scheme, source_ids):
    # Reject isolated surrogate code points before computing browser offsets.
    if any(0xD800 <= ord(char) <= 0xDFFF for char in original):
        raise ValueError("Source contains an invalid Unicode scalar")
    if language not in {"old-avestan", "younger-avestan", "pazand"}:
        raise ValueError("Explicit language required")
    if not isinstance(scheme, str) or not scheme.strip():
        raise ValueError("Explicit scheme required")
    mappings = dict(mappings)
    if isinstance(source_ids, (str, bytes)):
        raise ValueError("Source registry must be a collection of identifiers")
    source_ids = tuple(source_ids)
    if any(not isinstance(identifier, str) or not identifier.strip() for identifier in source_ids):
        raise ValueError("Source registry contains an invalid identifier")
    source_ids = frozenset(source_ids)
    for char, entry in mappings.items():
        if not is_avestan_letter(char):
            raise ValueError("Invalid mapping key")
        if not isinstance(entry, Mapping) or any(not isinstance(value, str) for value in (entry.target, entry.source_id, entry.locator, entry.review)):
            raise ValueError("Invalid mapping evidence fields")
        if any(0xD800 <= ord(c) <= 0xDFFF for c in entry.target):
            raise ValueError("Mapping contains an invalid Unicode scalar")
        if (entry.review != "independently-reviewed" or
                entry.source_id not in source_ids or not entry.locator.strip()
                or not entry.target.strip()):
            raise ValueError("Mapping lacks reviewed evidence")
    # Browser selections use UTF-16 offsets; retain logical code-point indices.
    source_utf16 = output_utf16 = 0
    source_utf8 = output_utf8 = 0
    tokens = []
    for index, char in enumerate(original):
        entry = mappings.get(char)
        pazand_mismatch = ord(char) == PAZAND_LETTER and language != "pazand"
        if pazand_mismatch:
            entry = None
        output = entry.target if entry else char
        source_end = source_utf16 + len(char.encode("utf-16-le")) // 2
        output_end = output_utf16 + len(output.encode("utf-16-le")) // 2
        source_byte_end = source_utf8 + len(char.encode("utf-8"))
        output_byte_end = output_utf8 + len(output.encode("utf-8"))
        tokens.append({
            "index": index, "original": char,
            "output": output,
            "sourceUtf16Start": source_utf16, "sourceUtf16End": source_end,
            "outputUtf16Start": output_utf16, "outputUtf16End": output_end,
            "sourceUtf8Start": source_utf8, "sourceUtf8End": source_byte_end,
            "outputUtf8Start": output_utf8, "outputUtf8End": output_byte_end,
            "status": "language-mismatch" if pazand_mismatch else ("mapped" if entry else "preserved"),
            "sourceId": entry.source_id if entry else None,
            "review": entry.review if entry else None,
            "locator": entry.locator if entry else None,
        })
        source_utf16, output_utf16 = source_end, output_end
        source_utf8, output_utf8 = source_byte_end, output_byte_end
    return {"original": original, "language": language, "scheme": scheme,
            "direction": "rtl", "outputDirection": "auto",
            "indexUnit": "unicode-code-point", "tokens": tokens,
            "complete": all(t["status"] == "mapped" or
                            t["original"].isspace() for t in tokens),
            "output": "".join(t["output"] for t in tokens)}
