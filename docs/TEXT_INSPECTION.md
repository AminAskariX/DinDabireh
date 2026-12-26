# Source text inspection | تحلیل فنی متن

The phase 2 inspector is an encoding tool, not a transliterator, translator,
language detector, or pronunciation model. It uses the same pinned Avestan
block boundaries as the inventory builder and mechanical transliteration
engine.

## Usage

From the repository root, with Python 3.10+:

```sh
python -m scripts.inspect_text path/to/source.txt > inspection.json
```

The input must be UTF-8. Invalid UTF-8 is rejected rather than silently replaced.
The source is never edited. Keep the report private if the supplied source text
is not authorized for redistribution: the output includes the entire input.

## Output contract

- `original`: exactly the decoded input, including a UTF-8 BOM, any CR/LF
  sequence, combining marks, whitespace and directional controls.
- `tokens`: one entry per Unicode scalar, in logical storage order.
- `category`: ordinary Avestan letter, Pazand-specific letter, Avestan
  punctuation, unassigned position in the Avestan block, or other.
- `index`: zero-based Unicode code-point position.
- `utf16Offset` and `utf16Length`: zero-based JavaScript string positions.
- `utf8ByteOffset` and `utf8ByteLength`: zero-based positions in the original UTF-8 file.
- `counts` and length fields: technical totals, not word or grapheme counts.

JSON escapes are serialization only. Reading the JSON reconstructs the
original Unicode text. The tool does not normalize or visually reorder the
source; an editor must implement bidi rendering and user-facing selection
separately. A Pazand-specific character flag does not classify the language of
the surrounding passage. Unassigned positions are flagged, not deleted.

## فارسی

این ابزار متن UTF-8 را بدون تغییر تحلیل می‌کند و موقعیت هر نویسه را هم بر
اساس نقطه‌کد یونیکد و هم بر اساس واحدهای UTF-16 (مناسب ویرایشگر وب) و بایت‌های
UTF-8 ثبت می‌کند. ترتیب منطقی نویسه‌ها، شکست خط و علامت‌های جهت متن حفظ می‌شوند.
این گزارش تشخیص زبان، ترجمه، تلفظ یا نویسه‌گردانی علمی نیست.

## Verification and limitations

Run `python -m unittest discover -s tests -p 'test_*.py' -v` and
`python scripts/validate_evidence.py`. Tests use synthetic text/encoding fixtures
and assert inventory consistency, exact round trips, offsets and invalid
input rejection, not scholarly correctness.

The official Unicode 17.0.0 UnicodeData file and independently verified digest
still need to be supplied for a provenance-checked inventory generation.
No official input or scholarly dataset is bundled by this change.
