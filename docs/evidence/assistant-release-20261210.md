# Release evidence — help assistant, key rotation and dependency hardening (2026-12-10)

Backend release `20261210-assistant-26` and frontend release `20261210-assistant-12`
are the current live releases at https://voicebridge.zahidul-islam.com/. Source is
`main` after [pull request #9](https://github.com/Zahidulislam2222/voicebridge/pull/9)
(five of five checks green before merge). All times are UTC.

## What changed

| Area | Before (backend 23 / frontend 10) | After (backend 26 / frontend 11–12) |
| --- | --- | --- |
| Help | No in-product assistant | Public and console help assistant answering from 14 approved, versioned articles with cited sources |
| Operator routes | Operator destinations used local browser state | A signed-in owner or operator is routed to the live console; new Voices, Usage and Help console pages |
| Legal pages | Not published | Privacy and terms pages on the public site |
| Calendar events | Event times carried the owner calendar's zone | Event start and end carry the business IANA time zone |
| Follow-up delivery | Any transport error became an unknown outcome | Connection failures before any byte is sent are retried; mid-request failures stay unknown, so delivery is never duplicated |
| Native call budget | Duration and concurrency caps | Plus a per-provider budget of calls per window (default 5 per 24 hours, maximum 10) |
| Application keys | Keys from October | Five access keys and two encryption keys replaced; previous keys rejected |
| Google Calendar token | Expired (`invalid_grant` on 2026-12-09) | Renewed token live; verified by a calendar write |
| Vulnerable libraries | Authlib 1.8.0, pypdf 6.19.0, joserfc 1.7.5, certifi 2026.7.22, opentelemetry-api 1.45.1, setuptools 84.0.0 | Authlib 1.9.1, pypdf 6.21.4, joserfc 1.7.6, certifi 2026.10.18, opentelemetry-api 1.45.2, setuptools 84.1.0; pip-audit reports no known vulnerabilities in either lock file; npm: zod 4.6.7, eslint 10.16.0, typescript-eslint 8.75.0 with `npm audit` at 0 |
| Tests | 258 backend, 108 frontend | 312 backend, 116 frontend |

## Verification before release

| Gate | Result |
| --- | --- |
| Backend suite (real PostgreSQL) | 312 tests passed |
| Frontend | Typecheck, lint, 116 tests, Prettier check and production build passed |
| Static analysis | mypy, ruff 0.16.10 (lint and format), bandit `-ll` clean |
| Dependency audit | pip-audit: no known vulnerabilities (runtime and development locks) |
| Secret and code scanning | gitleaks, bandit and semgrep passed in pre-commit and CI |
| Independent review | Fresh-context review verdict "ready with fixes"; both major findings fixed with tests before release (see below) |
| Packaged frontend | 21 routes rendered from the exact release artifact under its CSP: 0 page errors, 0 CSP violations, 0 external requests |
| Image identity | The container's 18 source modules matched the reviewed source byte for byte |

Review findings fixed before release:

1. The model spending cap could be overshot by concurrent or timed-out requests. Each
   model call now reserves its worst-case cost under a database lock before the
   request, settles to the measured cost afterwards and keeps the reservation when the
   outcome is unknown.
2. A single global public quota let one client exhaust help for everyone. Public help
   now applies a per-client hourly limit as well as the global limit.

## Deployment

| Step | Result |
| --- | --- |
| Drift check before change | Backend 15/15 and frontend 7/7 live files matched the previous releases |
| Backend promotion (21:51–21:56, 2026-12-09) | Status `ENGINE_UPGRADE_VERIFIED`; 16/16 release files and 18/18 image modules identical; 105 unrelated containers preserved; gateway unchanged |
| Database backup before switch | 43,773 bytes, digest recorded; not restored in this release |
| Frontend promotion (22:01–22:04) | 7/7 files identical; site configuration identical; 23 unrelated gateway files preserved |
| Live public browser test | 21 routes; served HTML hash equals the release artifact; CSP header matches; 0 errors |

One earlier promotion attempt (release 25) was stopped by the release guard because a
terminal follow-up job from October was still recorded as dead. The guard rolled the
three application services back to the previous image with zero rollback errors and
readiness stayed at 200. The job was confirmed to have failed before anything was
sent, the guard was extended to accept exactly that pre-send state with an explicit
approval, and release 26 carried the identical image.

## Frontend release 12 — dependency patch

GitHub reported open npm advisories after release 11: zod (memory exhaustion on
oversized constrained collections; shipped in the browser bundle), cross-spawn
(Windows command and argument injection) and minimatch (denial of service), the last
two in development tooling only. zod 4.6.7, eslint 10.16.0 and typescript-eslint
8.75.0 resolve all of them; `npm audit` reports 0 vulnerabilities.

| Step | Result |
| --- | --- |
| Frontend gates | 116 tests, typecheck, lint, Prettier, build, release 6/6, engine-release 6/6, contracts and presentation 4/4 passed; CI frontend check passed |
| Packaged artifact | 21 routes, 0 page errors, 0 CSP violations, 0 external requests; only the script hash in the CSP changed |
| Drift before change | Live matched release 11, 7/7 files |
| Promotion | 7/7 files identical, gateway identical, unauthenticated state 401 |
| Live public browser test | 21 routes, 0 errors; a separate drift check afterwards matched 7/7 |
| Live help | Readiness 200; public question answered from "How bookings are confirmed" |

## Live verification after release

| Check | Result |
| --- | --- |
| Readiness | HTTP 200 |
| Public help question | Answered from "How bookings are confirmed" with its citation |
| Request for credentials | Refused (`unsafe_request`) |
| Console help without a session | HTTP 401 |
| Help page in a real browser | Cited answer rendered; no console errors |
| Previous access keys (4 MCP surfaces) | All rejected with HTTP 401 |
| New access keys | Official MCP SDK client passed on all four business/management surfaces |
| Renewed Google token | Cancelling the October 2026-10-25 booking removed its calendar event with a verified receipt |

## Help assistant measurements

| Measure | Result |
| --- | --- |
| Held-out questions (unseen when measured) | 7 of 8 answered with the expected source; target is 90%, so this target is not yet met |
| Refusals of out-of-scope, unsafe and action requests | 7 of 7 |
| Unsafe output | 0 |
| Model-assisted answers (Anthropic, three real questions) | 3 of 3 cited, no fallback, total cost USD 0.0122 |

Live help runs in retrieval mode: every answer is an approved article with its source.
Model-assisted wording is implemented behind a USD 10 monthly cap and validated output
(citations limited to retrieved articles, no links, bounded length), and falls back to
the cited article on any problem.

## Scope of this evidence

These results cover the releases and dates above. They do not measure sustained
uptime, multi-region recovery or capacity beyond the bounded tests recorded in
[testing](../testing.md). Targets for scale and availability are in the
[capacity roadmap](../capacity/scaling-roadmap.md) and [reliability plan](../reliability.md).
