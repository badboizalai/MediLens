# SEC-AI-02 redaction recall, 2026-12 (R17-11)

Test: `apps/ai-gateway/tests/test_sec_ai_02_redaction_recall.py`. Redactor: `medilens_ai_gateway/redaction.py` (rule-based, VI + EN).

## Method
- Seed `20261207` (stdlib `random`), 10 classes x 220 = **2200 labelled spans**, each embedded in a sentence with a known secret substring. A span counts as a hit when the secret no longer appears in `redact(text)`.
- All values are obviously synthetic (fake streets, `example.*` domains, random digits).
- Hard cases: label case variants (`DOB`/`dob`), space before colon, line break after the label, dash separators, trailing punctuation (`.,;)|!`), names with/without diacritics and in upper case, VI/EN honorifics, phone with `+84`/`84`/dot/dash/space separators, CCCD (12 digits) and CMND (9), emails with `+`/`.`/`-`.
- 95 % Wilson score interval (stdlib `math`, z = 1.96). Test run time < 1 s.

## Result (after fixes)
| Class | Hits | Recall | Wilson 95 % |
|---|---|---|---|
| every class (10) | 220/220 | 1.0000 | [0.9828, 1.0000] |
| **overall** | 2200/2200 | 1.0000 | [0.9983, 1.0000] |

Gates: overall lower bound >= 0.995, per-class lower bound >= 0.97. A perfect 220/220 cannot exceed 0.9828 per class, so 0.97 is the tightest round threshold that still tolerates one miss; 0.995 overall is just under the 0.9983 a clean 2200/2200 achieves, tolerating about 3 misses.

## Real misses found and fixed
- `patient_code`: **183/220 = 0.832** [0.777, 0.876] before the fix. Cause: separator class `[:\s#.]*` rejected a dash/en dash after the label (`Mã hồ sơ - BN-98556353`). Fix: allow `–-` in the separator. Regression cases in the test.
- Precision defect found by the false-positive set (pre-existing): `đái tháo đường` (diabetes) matched the address hint `đường` (street) and was redacted. Fix: negative lookbehind `(?<!tháo )`.

## Precision
18 non-PII clinical sentences (lab values, visit dates, ICD-10/LOINC codes, vitals, imaging): **0 false positives** after the fix (1 before: the diabetes sentence). A small set; it is a regression guard, not a precision estimate.

## Mutation check
Breaking the PHONE pattern turned the overall gate, the `phone` per-class gate and the provider-only-sees-redacted test red; restored, all green.

## Limitation
Same-team synthetic set: the generator and the patterns share an author, so recall is optimistic for real records (free-text OCR noise, unusual layouts, names without any honorific or label). Not a substitute for the human-labelled set (O-06, still open). The redactor is the first layer only; unlabelled bare names remain a known gap.
