# On-call schedule (template)

Solo/small-team template. Replace every `<placeholder>`; do not commit real phone numbers or e-mails (RULES A5). Keep real contact data in the team password manager.

## Rotation
| Week starting | Primary | Secondary | Notes |
| --- | --- | --- | --- |
| `<YYYY-MM-DD>` | `<name-A>` | `<name-B>` | |
| `<YYYY-MM-DD>` | `<name-B>` | `<name-A>` | |

Solo operator: primary = you, secondary = `<backup person, or "none; SEV1 escalates to the IC per the IR plan">`. Swaps are agreed in writing before the shift starts.

## Quiet hours
`<22:00-07:00 local>`: only SEV1 and SEV2 page (alarms send to the alarms SNS topic). SEV3/SEV4 become tickets for the next business day (see `docs/operations/slo.md`). Acknowledge a page within `<15 min>`; if the primary does not, the secondary is paged.

## Escalation
| SEV | Meaning | Action |
| --- | --- | --- |
| SEV1 | Outage, or confirmed PHI exposure | Page primary and secondary; open an incident; for any data exposure (SEC-1/2) follow `docs/security/IR-plan.md` |
| SEV2 | Major degradation, SLO burn page | Primary responds; escalate to secondary after `<30 min>` without progress |
| SEV3 | Minor | Ticket, next business day |
| SEV4 | Cosmetic / policy deviation | Backlog |

Per-alarm severity and steps are in `docs/runbooks/` (e.g. `dlq-not-empty.md`, `alb-5xx-rate.md`, `rollback.md`).

## Hand-off checklist (end of shift)
- [ ] Open incidents and tickets listed with current state and owner
- [ ] Alarms currently in ALARM, and why they are tolerated
- [ ] Deploys/changes in flight or scheduled this week
- [ ] Anything silenced or muted, with expiry
- [ ] Next primary confirmed they can receive pages (phone charged, SMS subscription active)

## Phone/SMS subscription for the alarms topic
The topic is `medilens-<env>-alarms` (KMS-encrypted, `infra/terraform/modules/observability`). Each on-call person, per env:
1. `aws sns subscribe --topic-arn <alarms-topic-arn> --protocol sms --notification-endpoint <+E164-number>` (SMS may need sandbox verification or an origination identity in the region).
2. Confirm the opt-in/verification message on the phone.
3. `aws sns list-subscriptions-by-topic --topic-arn <alarms-topic-arn>` and check the subscription is not `PendingConfirmation`.
4. Run the end-to-end test below. Unsubscribe departing people the same day.

## End-to-end alert test
`python3 tools/sre/alert_e2e_test.py <alarm-name>` prints the planned calls (dry-run, the default). `--execute` forces the alarm to ALARM and back to OK with CloudWatch `set-alarm-state` (needs `boto3` and AWS credentials for the target account). An unknown alarm exits non-zero; names containing `prod` are refused unless `--allow-prod`. Example: `python3 tools/sre/alert_e2e_test.py medilens-dev-jobs-dlq-not-empty --execute`.

## Status
| Item | State |
| --- | --- |
| Script and unit tests (fake client) | Done (S15-T144) |
| Real phone/SMS test against a deployed alarms topic | **Not done. Human action**: a person subscribes their phone, runs the script with `--execute`, and records date, env and who confirmed receipt here. |
