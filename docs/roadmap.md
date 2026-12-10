# Delivery roadmap

The [build plan](../BUILD-PLAN.md) contains fifty implementation and thirty readiness
criteria. Existing local/deployed stages have separate focused acceptance records.
The single-business release has verified backend/frontend publication and bounded
owner-only Calendar/CRM/email evidence. Real native voice, complete operator UI
journeys, compatible-client MCP, provider deletion/backup replay and final
release closeout remain open in the
[single-business acceptance](pilot-completion-spec.md). A successful deployment
does not close those unrelated criteria.

Status 2026-12-10: backend release 26 and frontend release 12 are live. They add the
help assistant, live operator console routing, privacy and terms pages, business
time-zone calendar events, retry-safe follow-up delivery, a per-provider call budget,
application key rotation and patched dependencies. Acceptance stands at 27/50
implementation criteria and 12/18 global-rule alignment criteria; the 30 readiness
criteria remain open. Next acceptance: owner listening on real Retell and Vapi calls,
the custom ElevenLabs voice decision, the Google OAuth production publish, and a new
unseen evaluation set for the help assistant (current held-out result 7/8 against a
90% target). See the [release evidence](evidence/assistant-release-20261210.md).

Status 2026-10-25: after backend releases 21 to 23, the fifth bounded owner Retell
web call (text-to-speech caller voice) joined audio, checked availability, booked and
completed its Calendar and CRM jobs. The five approved calls are used and the receipt
has expired, so new calls need a fresh billing check and release. Next acceptance:
the Vapi path, a pre-call Google token check and hours retrieval. See the
[current release evidence](evidence/voice-calls-20261025.md).

The October 13 owner-only Retell web call never joined browser media. Later provider
readback showed `error user not joined`, duration zero and cost zero; the owner
operation reached DONE and released its slot. Vapi has not been attempted and
the saved free-credit receipt is stale. The deployed exact-call recovery extension
adds provider-confirmed terminal reads for future delayed webhooks; its separate
[acceptance](native-reconciliation-spec.md) does not close real audio gates.
The next audio gates are the bounded Vapi tool check and owner listening, which
the owner deferred on October 15. Publication and deployment dates
are recorded in the [October 15 recovery evidence](evidence/tenant-export-release-20261015.md), with the [October 13 owner release](evidence/owner-release-20261013.md) retained as history;
no completion due date has been agreed for the open voice and customer-readiness
gates. Future capacity dates depend on measured provider limits, workload and
funding decisions, so assigning a calendar deadline now would be unsupported.

| Workstream      | Foundation                                       | Next acceptance                                                       |
| --------------- | ------------------------------------------------ | --------------------------------------------------------------------- |
| Business engine | Persistent bookings, knowledge, jobs and tools   | Broader delivery receipts and ambiguous-delivery recovery             |
| Frontend        | Public/operator pages and HTTP console           | Authenticated live native-state journey, then more durable flows      |
| Native voice    | Retell/Vapi profiles/auth/lifecycle              | Intent/native bind/audio/tool/end-call flows on both platforms        |
| Custom voice    | ElevenLabs settings boundary                     | Rights, quality, pronunciation, latency and compatibility             |
| Identity        | Owner OIDC and revocable sessions                | Customer onboarding, MFA/recovery and role administration             |
| Legal/privacy   | Applicability register and local redaction       | Customer decisions, provider deletion, backup replay and contracts    |
| Capacity        | Guarded measurements                             | 1K -> 10K -> 100K -> 1M+ sessions; separate voice/mixed stages        |
| Reliability     | Immutable releases, parity, observer and restore | Redundancy, full 99.5%/99.9% SLO windows, off-device backup, RPO/RTO  |
| Security        | Config/secret checks, scanners and access tests  | Penetration review, distributed limits and rotation drills            |
| Help assistant  | Cited retrieval, refusals, quotas, capped model  | Unseen evaluation set at or above 90%; console model mode after review |
| Delivery        | Public source/docs and free CI                   | Versioned evidence, compatibility and reproducible handoff            |

Order: native/connector correctness -> customer identity/data lifecycle -> pagination/
limits/telemetry -> replicas -> database/worker failover -> staged capacity. High
voice concurrency requires provider/telephony capacity agreements.
The future capacity program treats one million registered accounts, one million
active dashboard sessions and one million simultaneous voice calls as separate
targets, with an additional mixed workload. The 99.5% current-stage and 99.9% production
objectives require defined indicators and full observation; neither is achieved.
Dates and instance counts cannot substitute for exit evidence. Each milestone
records release/workload/tests/review/dependencies. Chargeable tests need approval.
