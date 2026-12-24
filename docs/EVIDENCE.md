# Evidence contract | قرارداد داده علمی

## Version selection

The validator selects v2 if any citation contains `role`; otherwise it selects v1. Mixed citations fail v2 validation. New records should use v2; legacy records remain supported. Never infer a citation role during migration: inspect the cited edition and record the actual role.

## Record fields

| Field | Contract |
|---|---|
| id | Stable nonblank identifier |
| kind | encoding, source-text, transliteration, translation, reconstructed-pronunciation, liturgical-pronunciation |
| language | old-avestan, younger-avestan, pazand, undetermined, not-applicable |
| value | Exact recorded value; no silent normalization |
| original | Original text, required for derived linguistic records |
| scheme | Named convention or method, required for derived linguistic records |
| evidence | Registry sourceId and precise edition-level locator; v2 also requires role |
| review | Status, reviewer and date where required; notes for uncertainty |

## Citation roles and permissions

- `original-text`: supplies reproduced text.
- `supporting-reference`: supports a claim without supplying reproduced text.
- `both`: supplies text and supports a claim.
- A v2 record containing original text must identify at least one original-text or both citation. Every such source must permit redistribution before publication. Legacy v1 conservatively checks all citations when reproducing text.
- Every source must be reviewed before publication; linguistic records require a linguistic source, resolved language classification and specialist review. Encoding records are not linguistic interpretations.
- Registry permissions are metadata, not proof of legal authorization. Retain the actual license or permission evidence before marking a source permitted. Never relabel a source to bypass the gate.

## Validation

From the repository root, install `jsonschema>=4.18,<5` in an isolated Python environment and run:

```sh
python scripts/validate_evidence.py
python -m unittest discover -s tests -v
python scripts/validate_evidence.py --publication path/to/record.json
```

The last path is illustrative. A successful command validates supplied records, not the entire corpus or scholarly accuracy. No-argument validation checks the registry and schemas only.

## فرایند بازبینی

۱. نسخه و محل دقیق منبع را در رجیستری ثبت کنید. ۲. متن اصلی را بدون تغییر نگه دارید و نوع داده و نقش هر استناد را مشخص کنید. ۳. مجوز بازنشر را مستند کنید. ۴. اعتبارسنجی ماشینی را اجرا کنید. ۵. برای داده زبان‌شناختی بازبینی مستقل متخصص و ثبت هویت و تاریخ لازم است. وضعیت pending یا disputed مجوز انتشار علمی نیست. گذر از اعتبارسنجی ماشینی به معنای تأیید علمی نیست.

See [scientific integrity](../SCIENTIFIC_INTEGRITY.md), [registry](../data/sources.json), [v1](../schemas/evidence-v1.schema.json) and [v2](../schemas/evidence-v2.schema.json).
