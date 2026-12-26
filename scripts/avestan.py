"""Shared Unicode 17 Avestan block classification.

Encoding metadata only: a character's identity cannot establish the
language, pronunciation, or meaning of a text.
"""

START, END = 0x10B00, 0x10B3F
LAST_LETTER = 0x10B35
FIRST_PUNCTUATION = 0x10B39
PAZAND_LETTER = 0x10B35

CATEGORIES = (
    "avestan-letter",
    "pazand-specific-letter",
    "avestan-punctuation",
    "avestan-unassigned",
    "other",
)


def classify_code_point(cp: int) -> str:
    """Classify a Unicode scalar using the project's pinned repertoire."""
    if not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
        raise ValueError("Invalid Unicode scalar")
    if not START <= cp <= END:
        return "other"
    if cp == PAZAND_LETTER:
        return "pazand-specific-letter"
    if cp <= LAST_LETTER:
        return "avestan-letter"
    if cp < FIRST_PUNCTUATION:
        return "avestan-unassigned"
    return "avestan-punctuation"


def is_avestan_letter(char: str) -> bool:
    return len(char) == 1 and START <= ord(char) <= LAST_LETTER
