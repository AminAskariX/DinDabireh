# Unicode 17.0.0 Avestan encoding inventory

This data describes Unicode encoding, not Avestan translation, pronunciation or a scholarly transliteration scheme. There are 64 block positions, 61 assigned characters (54 letters, 7 punctuation marks) and 3 unassigned positions.

## Provenance and verification

- Official final release: https://www.unicode.org/Public/17.0.0/ucd/UnicodeData.txt
- Version notice: `UCD-ReadMe-17.0.0.txt` (upstream release notice).
- Full file SHA-256: `2e1efc1dcb59c575eedf5ccae60f95229f706ee6d031835247d843c11d96470c`.
- Git blob SHA-1: `fca68e3e154e62e49727ecf69f1df442582bfa96`; the downloaded bytes matched the blob identity of [Unicode's repository copy](https://github.com/unicode-org/unicodetools/blob/main/unicodetools/data/ucd/17.0.0/UnicodeData.txt) on 2026-12-30. This is a cross-check of identical content, not a publisher-signed checksum.
- `UnicodeData-17.0.0-Avestan.txt` retains the exact 61 source rows selected from the full file in the range U+10B00–U+10B3F. Excerpt SHA-256: `d98bbcc7d5a1f9c759b998c55bf6b1441c78ced8467dd8c0457c9b560eaab212`.
- `avestan-17.0.0.json` is the generated encoding inventory. Its source-checked status applies only to encoding metadata.
- The Unicode data are distributed under Unicode License V3, preserved in `LICENSE.txt` (https://www.unicode.org/license.txt). The project code's license does not replace the Unicode license.

## Reproduce from the repository root

```sh
curl --fail --location https://www.unicode.org/Public/17.0.0/ucd/UnicodeData.txt -o UnicodeData.txt
python scripts/build_avestan_inventory.py UnicodeData.txt data/unicode/avestan-17.0.0.json --check
python -m unittest discover -s tests -v
```

Remove `--check` to regenerate the inventory. The CLI accepts only the pinned full file; the retained excerpt is deliberately insufficient to pass the full-file hash check. Offline tests compare the inventory's encoding entries against the pinned source excerpt. Do not silently substitute a newer Unicode version or treat encoding classification as a language diagnosis.

## فارسی

این مجموعه صرفاً مشخصات استاندارد نویسه‌ها را ثبت می‌کند. نام یونیکد، ترجمه، تلفظ یا نویسه‌گردانی علمی محسوب نمی‌شود. اطلاعات زبان‌شناختی همچنان نیازمند بازبینی مستقل متخصص است.
