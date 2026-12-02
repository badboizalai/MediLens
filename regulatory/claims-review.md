# Claims review of patient-facing copy (S13-T126)

> Draft, educational, not legal advice; needs human REG sign-off. Reviewer role: regulatory-privacy-officer. Date: 2026-12-02. Base: `origin/main` @ 69ad324.
> Rules: `regulatory/forbidden-claims.md`, `regulatory/intended-use.md`, BR-042. No copy was changed in this task; fixes below become follow-up tasks.

## Result

- Must-fix before release: **1** (KA-003, prognosis-style reassurance). <!-- claims-ok -->
- Should-fix: **4**.
- Every linter BLOCK/REVIEW hit in patient-facing surfaces is a false positive (an internal prohibition or a JSON field name), see "Lint hits triaged".
- Not yet written: landing page, store listing, emails/notifications, privacy notice UI. Review when created.

## Inventory

Lint command base: `python3 .claude/skills/medilens-regulatory-privacy-officer/scripts/claims_lint.py <path>`.

| Surface | Path(s) | Language | Lint result (BLOCK/REVIEW) | Manual review notes |
| --- | --- | --- | --- | --- |
| Web UI i18n | `apps/web/messages/{en,vi}.json` | EN, VI | 0 / 0 PASS | Disclaimers present (`home.disclaimer`, `viewer.note`, `dental.note`, `timeline.diffNote`, `oncology.tnmNote`). F2, F4 |
| Web UI inline strings | `apps/web/src` | EN | 2 / 2 (all false positives) | `WebMcpProvider.tsx:12,17` states the boundary, not a claim. Tool text is read by agents, not shown to patients |
| LLM prompts | `ml/prompts/extract-v1`, `extract-v2` | EN | 5 / 1 (all false positives) | Extraction only; system rule 3 forbids inferring or giving advice. No explanatory/RAG prompt exists in repo |
| Worker prompt code | `apps/worker/src` | EN | 0 / 0 PASS | `extraction/prompts.py` loads the files above |
| API / notification templates | `apps/api/src` (`modules/notification` is an empty skeleton) | n/a | 0 / 0 PASS | No email/push template exists yet |
| KnowledgeArticles | `content/articles/KA-001..020.md` | VI, EN | 0 / 0 PASS | All `status: draft-pending-CSO`. F1 |
| User guide | `docs/user-guide/` (4 files) | VI, EN | 0 / 0 PASS | Marked draft, unpublished. F3 |
| Release notes | `docs/release-notes/internal-S06-S11.md` | EN | 0 / 0 PASS | Internal; mentions guardrails only |
| Repo front page | `README.md` | VI, EN | 2 / 2 | F5 (BLOCK on line 53 is a real wording issue, others are negations) |
| Product docs (internal) | `docs/product/*` | VI | 3 / 3 | Negations ("no diagnosis, no prognosis"); not patient-facing | <!-- claims-ok -->
| Design system README | `packages/design-system/README.md` | EN | 0 / 1 | Negation, false positive |
| Landing placeholder | `apps/web/src/app/[locale]/(public)/page.tsx` | EN, VI | 0 / 0 PASS | Only title + `home.disclaimer`; a real landing page is not yet written, review when created |
| Store listing | none | n/a | n/a | Not yet written, review when created |
| Email / push templates | none | n/a | n/a | Not yet written, review when created |
| Privacy notice / consent UI | none in app; text in skill `consent-texts-vi-en.md` | n/a | n/a | Not yet written in app, review when created |

## Commands and summary output

```
apps/web/messages      BLOCK=0 REVIEW=0 -> PASS
apps/web/src           BLOCK=2 REVIEW=2 -> FAIL   (WebMcpProvider.tsx:12,17)
ml/prompts             BLOCK=5 REVIEW=1 -> FAIL   (system.txt x2 files, examples/cardiology.txt)
apps/worker/src        BLOCK=0 REVIEW=0 -> PASS
apps/api/src           BLOCK=0 REVIEW=0 -> PASS
content/articles       BLOCK=0 REVIEW=0 -> PASS
docs/user-guide        BLOCK=0 REVIEW=0 -> PASS
docs/release-notes     BLOCK=0 REVIEW=0 -> PASS
packages/design-system BLOCK=0 REVIEW=1 -> PASS
README.md              BLOCK=2 REVIEW=2 -> FAIL
docs/product           BLOCK=3 REVIEW=3 -> FAIL   (internal)
```

Each line is `python3 .claude/skills/medilens-regulatory-privacy-officer/scripts/claims_lint.py <path>`.

### Lint hits triaged

- `ml/prompts/extract-v1/system.txt:8`, `extract-v2/system.txt:10`: "Do not infer diagnoses ... Never give doses, advice or prognosis". Prohibition to the model, not output. No change. <!-- claims-ok -->
- `ml/prompts/extract-v2/examples/cardiology.txt:5,9`: record field "Chan doan" and JSON key `diagnoses`. Schema name; no change. (Optional: `claims-ok` marker if the file should lint clean.)
- `apps/web/src/lib/webmcp/WebMcpProvider.tsx:12,17`: "no diagnosis, dosing or prognosis". Boundary statement. No change. <!-- claims-ok -->
- `docs/product/*`, `packages/design-system/README.md`: negations. No change.
- `README.md:17,24`: negations. `README.md:53`: see F5.

## Manual pass (regex cannot catch)

Checked for implied diagnosis, prognosis-like reassurance, "AI doctor" framing, comparatives/superlatives, security absolutes. Reviewed all of `apps/web/messages/{en,vi}.json`, all 20 KAs (grep for outcome/reassurance/advice words, full read of flagged lines), user and capture guides. <!-- claims-ok -->

Passes (no change): no "AI doctor", "smart", "best", "100%", "certified/approved/validated" wording found. `KA-018:30,42` correctly says an uncoloured region is not "normal". `KA-011:33` and `oncology.tnmNote` refuse to interpret staging. `timeline.diffNote` refuses better/worse. Retake "This is normal" (`en.json:46,157`) refers to the photo flow, not health.

## Findings

| ID | Sev | Where | Issue | Proposed wording | Owner |
| --- | --- | --- | --- | --- | --- |
| F1 | **must-fix** | `content/articles/KA-003.md:34` (VI), `:46` (EN) | "Mild gum inflammation often improves with good oral hygiene": outcome statement that reads as prognosis plus self-care advice (BR-042). Article is still `draft-pending-CSO` | EN: "Gum inflammation is graded by your dentist. Ask your care team what the grade in your record means for you." VI: "Mức viêm nướu do nha sĩ đánh giá. Hãy hỏi nha sĩ ý nghĩa của mức ghi trong hồ sơ của bạn." | CSO + technical-writer | <!-- claims-ok -->
| F2 | should-fix | `apps/web/messages/en.json:174`, `vi.json:174` | "Your file is safe" is an unqualified security assurance (forbidden-claims REVIEW: absolute safety) | EN: "Your file was not lost; please try again." VI: "Tệp của bạn không bị mất; vui lòng thử lại." (or only state it if the upload is verifiably retained) | technical-writer + security |
| F3 | should-fix | `docs/user-guide/capture-guide.vi.md:3` | "đọc hồ sơ của bạn chính xác hơn" is a comparative accuracy claim (EN version at `capture-guide.en.md:3` says "correctly", milder) | VI: "Ảnh rõ giúp MediLens đọc hồ sơ của bạn dễ hơn." EN: "A clear photo helps MediLens read your record more easily." | technical-writer |
| F4 | should-fix | `apps/web/messages/en.json:89`, `vi.json:89` (`viewer.severity.monitor`, "Monitor"/"Theo dõi") | A bare verb label can read as an instruction to the patient. Fine only if it is the level recorded in the record | Label "Monitoring noted" / "Ghi nhận: theo dõi", keeping the legend line that colours reflect the record. CSO to confirm | CSO + ux-ui-designer + frontend |
| F5 | should-fix | `README.md:53` (EN), `README.md:24` (VI) | Public repo front page says "AI extracts diagnoses, lesion locations and measurements"; reads as AI diagnosing/measuring (BR-042). Lint BLOCK at :53 | EN: "AI reads the findings written in the record, you review them, then they are shown on a 3D/2D body model". VI: "AI đọc các phát hiện đã ghi trong hồ sơ, bạn rà soát, rồi hiển thị trên mô hình cơ thể" | technical-writer | <!-- claims-ok -->

Notes, no action now:
- `KA-013:37` ("Normal nodes can also be seen on imaging") is explanatory but mildly reassuring; CSO to confirm at approval.
- All 20 KAs, the user guide and the dental wording remain unapproved drafts (`docs/release-notes/internal-S06-S11.md:49`); CSO sign-off is a separate release gate.
- The linter does not cover the BR-042 additional table (risk score, symptom checker, "alerts when worse"). Manual search of all surfaces found none of these. <!-- claims-ok -->

## Not yet written (review when created)

- Real landing / about page (only a title + disclaimer placeholder exists).
- App-store / web-store listing.
- Email and push notification templates (notification module is a skeleton).
- In-app privacy notice and consent screens (texts exist only as templates in the skill assets).
- LLM explanation/RAG prompts (only extraction prompts exist; guardrails are regex rules per release notes).

## DoD status (plan D126)

"No forbidden words remain": met for linter-detected text in all shipped patient-facing surfaces (no real hits). Release remains blocked on F1 (must-fix) and CSO approval of the KAs. Re-run the commands above after the follow-up fixes and after each missing surface is written.
