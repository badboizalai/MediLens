# Data-donation pipeline (S18-T176)

> **DRAFT.** Owner: Data Curator; privacy review: Security Engineer and DPO. Not approved for real data: real donations start only after gate G3-P, a signed [donation consent](../regulatory/legal/donation-consent.en.md) and DPO sign-off of this procedure. Until then, only synthetic data is used (for example "Nguyen Van Test").

Tools: [`ml/donation/build_version.py`](../ml/donation/build_version.py) (build), [`ml/donation/sample_check.py`](../ml/donation/sample_check.py) (QA). Registry: [`data/catalog/donation-registry.csv`](catalog/donation-registry.csv).

## Who and when
| Role | Responsibility |
| --- | --- |
| Data Curator (DC) | Runs the build and the QA check, does the manual sample review, writes the Dataset Card. |
| Data Engineer | Owns the `donation.records` definer and the operator login that may call it. |
| DPO (human) | Signs off each version before anyone uses it; owns the HMAC key and the retention period. |
| Security Engineer | Reviews changes to these tools and to the redaction rules. |

Cadence: at most once a month, and only when a new version is needed (for example a golden-set refresh or a training run). There is no incremental update.

## Steps for one version
1. **Snapshot time.** Set `as_of` = build time (UTC).
2. **Read one snapshot.** The build reads `donation.records(as_of)` itself (migration `0016_donation_definer`, see "Database access"). That one call returns the confirmed records of profiles whose owner had an active `data_donation` consent at `as_of`, without deleted or minor profiles and without records created after `as_of`. Consent and records therefore come from the same database snapshot, and no intermediate file is written. The consented set is the profiles present in that result.
3. **Build.** `DONATION_HMAC_KEY=… DONATION_DATABASE_URL=… python ml/donation/build_version.py --from-db --as-of <as_of> --out donation-vN.jsonl`. The file inputs `--records` and `--consented` are kept for synthetic data and tests only: nothing ties two files to one snapshot (security review V15-04). This step:
   - drops every record whose profile is not in the consented list;
   - keeps only the allowed fields, and only when the value is in that field's allow list or fully matches its allow pattern (`ALLOWED` and `KEEP_PATTERNS` in `build_version.py`, the one place they are defined) and matches none of the QA scan patterns. Any other value is **dropped**, not redacted (security review V15-02, R8-F6). Regex cannot spot a one-word name, so the rule is allow-only:

     | Field | Allowed |
     | --- | --- |
     | `region_code` | a code in `data/terminology/region-tree.v1.yaml`, e.g. `heart_lv`, `lung_l_upper`, `tooth_36` |
     | `code` | ICD-10 (`I21.0`), LOINC (`2345-7`) or FDI tooth (`36`) |
     | `code_system` | `ICD-10`, `LOINC`, `FDI`, `http://loinc.org`, `http://hl7.org/fhir/sid/icd-10` |
     | `laterality` | `left`, `right`, `bilateral`, `midline`, `unknown` |
     | `kind` | `condition`, `body_finding`, `observation` |
     | `value` | a number, or a numeric string with optional `<`, `>`, `<=`, `>=` (at most 8 integer digits; a number is checked as its string form) |
     | `unit` | a `ucum_unit` from `data/terminology/loinc-*.csv` (`mmol/L`, `mm[Hg]`, `%`), or a common spelling before normalisation (`mm`, `mmHg`, `bpm`, `G/L`, `10^9/L`, `°C`, `µmol/L`) |

     Patterns accept ASCII digits only, so fullwidth or Arabic-Indic digits are dropped. On top of the patterns: an 8-digit token that reads as a date (`YYYYMMDD`, 1900–2100) is dropped in every field; a run of 9 or more digits (ID card, phone without separators), `nan` and `inf` are dropped, also when `value` is a number; a number in any field other than `value` is dropped. Text answers in `value` such as `"positive"` or `"âm tính"` are dropped too. Examples that are dropped: `"Nguyen Van Test, 0900000000"`, `"19000101"`, `"001234567890"`, `unit: "THI"`, `unit: "Van.Test"`, `region_code: "nguyen"`;
   - replaces `profile_id` and `record_id` with HMAC-SHA256 pseudonyms (`pid`, `rid`);
   - turns every date field into its year (`*_date` becomes `*_date_year`);
   - **drops `text` by default** (security review V15-03). Regex cannot reliably catch unlabelled personal names, so free text stays out until an NER pass exists and its recall is measured on the de-id QA set (`deidentification-qa.md`). `--include-free-text` turns it on, and it needs DPO approval for that version. When on, the build reduces dates in the text to their year (`1900-01-01`, `1900/01/01`, `01/01/1900`, `19000101`, `ngày 1 tháng 1 năm 1900`), replaces phone numbers, scrubs the values of every other field from the text, and then runs the AI-gateway redactor (`apps/ai-gateway/.../redaction.py`, the only rule-based redactor);
   - removes every other field (name, phone, address, ID numbers and so on);
   - applies the small-cell rule;
   - appends a manifest row to the registry.
4. **QA.** `python ml/donation/sample_check.py --in donation-vN.jsonl --seed <int> --names names.txt --sample-out sample.jsonl`. The automated scan covers every record. The DC reviews the sample by hand. Record the seed, the result and the `name_recall` line in `qa_sample_check`.
   - **Names list is mandatory** (security review V15-03). `names.txt` holds the donors' names from the same snapshot, one per line; it is sensitive, so keep it out of git and delete it after the check. The tool refuses to run without `--names`, and refuses an empty file. The only way around it is `--no-names "<reason>"` with a non-empty reason, which is printed in the output (for example for a synthetic dry run). A version checked with `--no-names` needs the DPO to accept the reason before sign-off.
   - **Name recall.** The output has a line `name_recall=<share> (<absent>/<total> names absent)`: the share of listed names that do not appear anywhere in the output. Anything below `1.00` is also a `NAME` hit and fails the version.
5. **Sign-off.** The DPO and the DC sign. Write the names and date in `signoff`, and write the Dataset Card (`.claude/skills/medilens-data-curator/assets/dataset-card-template.md`). Nobody uses a version that is not signed off.

## Input interface (JSON lines)
`donation.records` returns `profile_id`, `record_id`, `kind` (`condition`, `body_finding`, `observation`), `code`, `code_system` (`ICD-10` or `LOINC`), `region_code`, `laterality`, `value`, `unit` and `record_date` (already truncated to 1 January of its year). It returns no names, free text or other identifiers. The file mode accepts the shape below.

Each line holds one confirmed record. Required: `profile_id`, `record_id`. Optional: `text`, ISO dates in keys ending in `_date` or named `date_of_birth`, and the allowed structured fields. **Every other key counts as a direct identifier.** It is dropped and its value is scrubbed from `text`, so the extraction may include `full_name`, `phone` and similar fields on purpose to improve scrubbing. Page images are out of scope. They need masking (see `deidentification-qa.md`) before they can be added.

## De-identification rules
- **Pseudonyms.** Pseudonyms use HMAC-SHA256 with `DONATION_HMAC_KEY`, which must be at least 32 bytes. The key lives in the secret store and must never be in code, the repo, logs or the registry. **Use a new key for each version and destroy it when the version is retired.** Then ids cannot be linked across versions or back to accounts, as the consent text promises ("cannot be linked back to you").
- **Small-cell rule (k-anonymity proxy).** A `code` held by fewer than `k = 5` distinct profiles in the version is set to `null` and counted in `suppressed_cells`. Do not lower `k` without DPO approval.
- **Minors.** Profiles of minors are excluded upstream by the consent service.

## Sample check: size and pass/fail
- **Size.** 5% of records, at least 20, or all records if there are fewer (`deidentification-qa.md`). The sample is drawn with a seed, so it is reproducible. Use a new seed for each version and record it.
- **Automated scan.** It runs on all records and uses its own patterns, not the AI-gateway redactor's: email, any run of 9 or more digits (ID card, phone without separators), insurance ID, VN phone, full dates (ISO, dd/mm/yyyy, `YYYYMMDD` and Vietnamese word dates), and the mandatory list of names. The build imports the phone, ID and date patterns from `sample_check.py`, so the build and the scan cannot drift apart. Any hit fails the version (exit code 1). The tool prints only the record index and label, never the matched text.
- **Manual review.** Any residual identifier in the sample also fails the version.
- **On failure.** Fix the rule, rebuild from scratch and draw a new sample. Never hand-edit an output file.

## Withdrawal
Every version is **rebuilt from scratch** with `as_of` = build time, and only currently consented profiles are included. A profile whose consent was withdrawn before `as_of` is therefore **absent from the next version and from every later one** (tested in `ml/donation/tests/test_donation.py::test_withdrawn_profile_in_v1_absent_from_v2` and, for the database read, `apps/api/tests/db/test_donation_definer.py`). Earlier versions are not edited, because their pseudonyms cannot be traced back. They are retired at the end of the retention period the DPO sets (consent §6). On retirement, delete the output files and the version key, and mark the registry row `signoff` as `retired <date>`.

## Database access (RLS)
The extraction reads across profiles, so it goes only through `donation.records(as_of timestamptz)` (ADR-0006, migration `0016_donation_definer`):
- The function is `SECURITY DEFINER`, with `search_path = pg_catalog, pg_temp`, and is owned by the `NOLOGIN` role `donation_definer`. That role holds column-level `SELECT` on only the columns the query needs, plus a read policy on the three clinical tables.
- `EXECUTE` is granted only to `donation_reader` (`NOLOGIN`, `NOBYPASSRLS`). The API roles (`app_rw`, `app_ro`) and `analytics_job` cannot call it. `donation_reader` has no table privilege, so it cannot read the base tables directly.
- At deploy, the owner creates one operator login (no superuser, no `BYPASSRLS`) and runs `GRANT donation_reader TO <login>`. Its credentials go in `DONATION_DATABASE_URL`, from the secret store.
- **Never use a BYPASSRLS login.** `build_version.py --from-db` calls the R7-F1 guard (`medilens.core.db.assert_rls_enforced`) and refuses to run if the login is a superuser or has `BYPASSRLS`, unless `ENV=local`. An unset `ENV` counts as non-local.
- The build logs counts only (the manifest), never record content or ids. An audit event per extraction is not written yet. Until it is, the registry row (`as_of`, `input_sha256`) is the record of each read.

## Registry
`data/catalog/donation-registry.csv` has one row per version: `version_id` (`donation@vN`), `as_of`, `input_sha256`, the counts (`input_records`, `consented_profiles`, `output_records`, `output_profiles`, `excluded_records`, `suppressed_cells`), `k`, `qa_sample_check` and `signoff`. It holds **no record content, raw ids or pseudonyms**. Rows contain only aggregate counts, so they can be committed through a PR after sign-off. Output files never go into git.
