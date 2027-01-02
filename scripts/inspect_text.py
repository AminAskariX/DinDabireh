"""Inspect exact UTF-8 source text without normalization or language inference.

Run from the repository root: python -m scripts.inspect_text source.txt
"""

import argparse
import json
from pathlib import Path

from .avestan import CATEGORIES, classify_code_point


def inspect_text(original: str) -> dict:
    """Expose logical code-point and UTF-16 offsets for a future web editor.

    Positions are zero-based. UTF-16 offsets are suitable for JavaScript
    string selections; byte offsets refer to the unchanged UTF-8 input.
    No visual bidi reordering or grapheme segmentation is performed.
    """
    counts = dict.fromkeys(CATEGORIES, 0)
    tokens = []
    utf16_offset = byte_offset = 0

    for index, character in enumerate(original):
        cp = ord(character)
        category = classify_code_point(cp)
        utf16_length = 1 if cp <= 0xFFFF else 2
        byte_length = len(character.encode("utf-8"))
        counts[category] += 1
        tokens.append({
            "index": index,
            "character": character,
            "codePoint": f"U+{cp:04X}",
            "category": category,
            "utf16Offset": utf16_offset,
            "utf16Length": utf16_length,
            "utf8ByteOffset": byte_offset,
            "utf8ByteLength": byte_length,
        })
        utf16_offset += utf16_length
        byte_offset += byte_length

    return {
        "targetUnicodeVersion": "17.0.0",
        "original": original,
        "indexUnit": "unicode-code-point",
        "codePointLength": len(original),
        "utf16Length": utf16_offset,
        "utf8ByteLength": byte_offset,
        "counts": counts,
        "tokens": tokens,
    }



def slice_source_utf16(original: str, start: int, end: int) -> str:
    """Extract a logical selection without splitting a Unicode scalar.

    Offsets refer to the original source, not a newline-normalized textarea.
    Reject invalid boundaries rather than silently altering the source.
    """
    if type(start) is not int or type(end) is not int or not 0 <= start <= end:
        raise ValueError("Invalid UTF-16 selection")
    raw = original.encode("utf-16-le", errors="strict")
    if end > len(raw) // 2:
        raise ValueError("Selection exceeds source length")
    for offset in (start, end):
        if 0 < offset < len(raw) // 2:
            unit = int.from_bytes(raw[offset * 2:offset * 2 + 2], "little")
            if 0xDC00 <= unit <= 0xDFFF:
                raise ValueError("Selection splits a Unicode scalar")
    return raw[start * 2:end * 2].decode("utf-16-le")


def replace_source_utf16(original: str, start: int, end: int, replacement: str) -> str:
    """Replace a scalar-aligned logical range, preserving all other source text."""
    slice_source_utf16(original, start, end)
    replacement.encode("utf-16-le", errors="strict")
    raw = original.encode("utf-16-le")
    return (raw[:start * 2] + replacement.encode("utf-16-le") + raw[end * 2:]).decode("utf-16-le")


def textarea_source_offset(original: str, offset: int) -> int:
    """Map a browser textarea UTF-16 boundary to the unchanged source.

    HTML textarea values collapse CRLF and lone CR to LF. Reject offsets
    inside supplementary characters rather than splitting them.
    """
    if type(offset) is not int or offset < 0:
        raise ValueError("Invalid textarea offset")
    original.encode("utf-16-le", errors="strict")
    visual = source = index = 0
    while index < len(original):
        if visual == offset:
            return source
        character = original[index]
        width = 2 if ord(character) > 0xFFFF else 1
        consumed = 2 if original[index:index + 2] == "\r\n" else 1
        visual += width
        source += width if consumed == 1 else 2
        index += consumed
        if visual > offset:
            raise ValueError("Selection splits a Unicode scalar")
    if visual == offset:
        return source
    raise ValueError("Selection exceeds textarea length")


def replace_textarea_selection(original: str, start: int, end: int, replacement: str) -> str:
    """Apply a textarea selection to source without normalizing untouched lines."""
    if type(start) is not int or type(end) is not int or start > end:
        raise ValueError("Invalid textarea selection")
    return replace_source_utf16(
        original, textarea_source_offset(original, start),
        textarea_source_offset(original, end), replacement,
    )


def source_textarea_offset(original: str, offset: int) -> int:
    """Map a source UTF-16 boundary back to a textarea selection.

    A boundary inside CRLF has no exact textarea representation.
    """
    prefix = slice_source_utf16(original, 0, offset)
    if prefix.endswith("\r") and original[len(prefix):].startswith("\n"):
        raise ValueError("Selection splits CRLF")
    normalized = prefix.replace("\r\n", "\n").replace("\r", "\n")
    return len(normalized.encode("utf-16-le")) // 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="UTF-8 source file (not modified)")
    args = parser.parse_args(argv)
    try:
        # read_text() would silently normalize CRLF/CR. Preserve input bytes.
        original = args.source.read_bytes().decode("utf-8", errors="strict")
        result = inspect_text(original)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))
    # Escaping is serialization only; decoding the JSON restores exact text.
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
