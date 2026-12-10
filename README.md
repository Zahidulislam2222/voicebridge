# VoiceBridge

AI voice receptionist and business automation: React/TypeScript frontend,
FastAPI/PostgreSQL core, durable workers and shared Retell/Vapi business tools.

**Website:** https://voicebridge.zahidul-islam.com/

**Author:** [Zahidul Islam](https://github.com/Zahidulislam2222)

## Capabilities

- Responsive public website with eight destinations and twelve operator destinations.
- Business console with Google OIDC, tenant/role checks, secure server sessions and CSRF protection.
- Availability, booking, rescheduling and cancellation with explicit confirmation,
  timezone validation, conflict prevention, idempotency and revision checks.
- Independent leased worker for calendar, CRM and follow-ups, with persisted retries,
  receipts, dead letters and explicit unknown-delivery states.
- Grounded knowledge with source revisions, bounded PDF parsing and abstention.
- Provider-authenticated Retell/Vapi tools, active-call scope and scoped MCP interfaces.
- Bounded owner records and local transcript downloads with tenant/role/CSRF checks and redaction protection.
- Help assistant for visitors and operators: cited answers from versioned articles,
  refusal of unsafe or action requests, per-client quotas and a capped, validated
  model mode with retrieval fallback.
- Live operator console pages for voices, usage and help, plus privacy and terms pages.

## Current release

Live since 2026-12-10: backend release `20261210-assistant-26` and frontend release
`20261210-assistant-12` on a single server behind a TLS gateway. Both promotions
matched every release file to the live server (16 backend files, 18 image source
modules, 7 frontend files) and preserved all unrelated services. Frontend release 12
is frontend release 11 rebuilt with patched npm dependencies; `npm audit` and
`pip-audit` both report no known vulnerabilities. The full 312-test
backend suite against real PostgreSQL and 116 frontend tests passed, along with type,
lint, dependency-audit and secret/code scanning gates. See the
[release evidence](docs/evidence/assistant-release-20261210.md).

What the release proves in production today:

- A visitor can ask the help assistant and receive a cited answer from approved
  articles; requests for secrets, other tenants or actions are refused.
- The owner signs in with Google; console and API access is session, role and tenant
  checked, and previous access keys are rejected after rotation.
- A real Retell web call (2026-10-25) joined audio, checked availability and booked an
  appointment; the worker completed the Google Calendar and CRM jobs. See the
  [voice evidence](docs/evidence/voice-calls-20261025.md).
- Bookings, cancellations and follow-ups run through a durable worker with receipts,
  retries and explicit unknown-delivery states; a booking cancellation on 2026-12-10
  removed its calendar event with a verified receipt.

Owner voice calls are capped at three minutes, one at a time, and require a current
provider billing check carried by the release. Follow-up email runs in capture mode.

## Scale and availability targets

The architecture plan targets **1M+ registered accounts**, **1M+ active dashboard
sessions** and **1M+ simultaneous voice calls**, plus a declared mixed workload, reached
through measured stages (1K → 10K → 100K → 1M+). Availability objectives are **99.5%**
for the current single-server stage (24-hour recovery point, 4-hour recovery time) and
**99.9%** once a second failure domain exists (15-minute recovery point, 60-minute
recovery time). These are engineering targets
with defined indicators and exit evidence; they become claims only when measured. See
the [capacity roadmap](docs/capacity/scaling-roadmap.md),
[reliability plan](docs/reliability.md) and [delivery roadmap](docs/roadmap.md).

## Start developing

Prerequisites: Node 24.15+ within Node 24, Python 3.12–3.14 and PostgreSQL.
From the repository root:

```sh
npm ci
npm run dev
python -m venv .venv
# Activate the environment using your platform's standard command.
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
```

Populate an ignored `.env.local` from `.env.example`, configure a local PostgreSQL
instance and unique local credentials, then run:

```sh
python -m voicebridge.cli migrate --env-file .env.local
python -m voicebridge.cli seed --env-file .env.local
python -m voicebridge.cli api --env-file .env.local
```

Run `python -m voicebridge.cli worker --env-file .env.local` in a separate process.
Configure frontend API URL/origins from `.env.example` and open Business engine.
Keep real transports disabled in local development until their integration
acceptance. Backend tests have their own environment requirements described in
[testing](docs/testing.md).

## Guides

| Area                          | Documentation                                                                                                         |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Frontend/backend setup        | [Frontend](apps/web/README.md), [backend](apps/api/README.md)                                                         |
| Full documentation            | [Documentation index](docs/README.md)                                                                                 |
| Architecture and contracts    | [Architecture](docs/architecture.md), [API](docs/api/README.md)                                                       |
| Legal/privacy and security    | [Legal register](docs/legal-and-privacy.md), [security model](docs/security-model.md), [reporting](SECURITY.md)       |
| AI assistant                  | [Assistant specification](docs/assistant-spec.md), [AI governance](docs/ai-governance.md)                             |
| Scale and uptime targets      | [Scaling](docs/capacity/scaling-roadmap.md), [reliability](docs/reliability.md)                                       |
| Deployment and recovery       | [Deployment](deploy/README.md), [operations](docs/core-engine-operations.md), [runbooks](docs/operations-runbooks.md) |
| Delivery and contribution     | [Roadmap](docs/roadmap.md), [build plan](BUILD-PLAN.md), [contributing](CONTRIBUTING.md)                              |
| Rights and dependencies       | [LICENSE](LICENSE), [notices](THIRD-PARTY-NOTICES.md)                                                                 |

## Verification

```sh
npm test
npm run typecheck
npm run lint
npm run format:check
npm run presentation
npm run test:presentation
npm run test:release
npm run test:core-contracts
python -m pytest
python -m mypy
python -m ruff check apps/api tests
python -m bandit -q -ll -r apps/api
python -m pip_audit -r requirements-runtime.lock --no-deps --disable-pip
python -m build --no-isolation
```

CI uses standard public-repository runners; it does not invoke paid providers or
deploy services. Credentials, recovery records, browser captures and Google Doc/PDF
exports stay outside Git. Historical evidence remains dated to its actual scope.

## Public documentation program

[Documentation index](docs/README.md) covers architecture, HTTP/MCP contracts,
configuration, providers, legal/privacy applicability, security, monitoring,
runbooks and release evidence. [Future scaling](docs/capacity/scaling-roadmap.md)
separates stored accounts, active sessions, simultaneous calls and mixed workloads.
[Reliability](docs/reliability.md) defines 99.5% and 99.9% objectives, indicators,
measurement and recovery acceptance. [Operations](docs/operations-runbooks.md)
and [publication criteria](docs/publication-20261015-spec.md) describe safe delivery.
