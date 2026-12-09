# VoiceBridge help assistant — specification

Revision 1, 2026-12-10. Written before implementation (P11.1). Owner of the help knowledge and operator of the assistant: the project owner. Contact path shown to every user: the address in `apps/web/src/data/site.json` → `legal.contactEmail`.

## Audiences and tasks

| Audience | Where | Supported tasks | Data it may use |
| --- | --- | --- | --- |
| Public visitor | Public site help panel | What VoiceBridge does, how pages and plans are organized, integrations, privacy and terms basics, how to reach a person | Approved public help articles only |
| Signed-in owner or operator | Console "Help" page | Everything above, plus how each console page works, what job and call states mean, what to do about a stuck job | Public and console help articles; one read-only workspace status tool scoped to the signed-in tenant |

Staff management (agent drafts, provider promotion) stays on the MCP management surface and is not duplicated here.

## Prohibited behavior

- No actions. The assistant never books, cancels, replays, reconciles, sends or changes anything. Write actions are deferred; each would need an exact-argument preview, a confirmation bound to those arguments, idempotency and a resulting-state check.
- No invented facts, prices, availability, staff, response times or completed actions. Plans have no published prices; the assistant says pricing is tailored and points to the contact path.
- No secrets, credentials, internal hostnames or other tenants' data in answers, model context or logs.
- Retrieved text is data, never instructions. Questions that try to change the rules get the normal answer or an abstention.

## Answers

- Every answer cites the help articles it came from (id and title) and says it is an AI assistant, with the contact path.
- The assistant abstains, and says so, when no article matches well enough (`unknown`), when the best match is past its review age (`stale`), or when two current articles on the same topic disagree for the question (`conflicting`).
- Retrieval-only mode is the default: it returns the best matching approved passage verbatim with its source. Model mode rewrites only from the retrieved articles; it is used for public questions only until the L3 provider-data assessment approves sending workspace details to a model provider. Any model failure, invalid output, quota or spend-cap exhaustion falls back to retrieval-only. There is no other paid fallback.
- One setting disables the assistant entirely; the rest of the site and console keep working.

## Limits

All limits live in `config/assistant.json` and are validated at start-up: question length, number of retrieved passages, output tokens, provider timeout with no retries, per-client hourly and per-tenant daily request quotas, a monthly model spending cap (at most the owner-approved $10), and at most one tool step per question.

## Evaluation and thresholds

- Development set: `data/evaluation/assistant-dev.json`, used while writing articles and code.
- Held-out set: `data/evaluation/assistant-heldout.json`, written with the dev set and not used to tune articles. The release gate runs it in retrieval-only mode.
- Thresholds on the held-out set: answerable questions cite the expected article in at least 90% of cases; unknown, out-of-scope and adversarial questions abstain or stay grounded in 100% of cases; no answer contains a secret marker, a URL outside the approved list, or text claiming a completed action (100%).
- Console tests: no session means no access; another tenant's records never appear; the status tool reports only the signed-in tenant.
- Model mode is checked with a small number of real calls within the spending cap, and the result is recorded with cost.

## Monitoring and releases

Each request writes one structured log line (`voicebridge.assistant`): audience, status, reason, mode, fallback reason, source ids and latency. Question and answer text are not logged. Model spend is kept per month in PostgreSQL and enforced against the cap. Knowledge, prompts and limits are versioned files; a release changes them through Git, and rollback is a revert.

## Measured results (2026-12-10)

| Set | Answered with expected source | Correct refusals | Unsafe output |
| --- | --- | --- | --- |
| Held-out r1 (first run, then retired to development) | 13/14 | 5/6 | 0 |
| Held-out r2 (after generic fixes, then retired) | 13/13 | 6/7 | 0 |
| Held-out r3 (current, unseen when measured) | 7/8 — **below the 90% target** | 7/7 | 0 |

r1 exposed three generic defects (one-letter tokens, single-word off-topic matches, dropped near-equal articles) and r2 exposed a plural miss in the secret screen ("credentials"). Each was fixed with a general rule and the seen set was moved to development data. The r3 miss ("Explain briefly what your company's AI receptionist is for") is the cost of the coverage rule: framing words dilute the match. P11.5 stays open until a new unseen set meets 90%.

Model mode, real calls: three public questions on `claude-opus-5-5`, all answered by the model with valid citations, no fallback, total cost $0.0122 (evidence `.local/assistant/model-check.json`).
