# Architecture and business boundaries

```mermaid
flowchart LR
  Browser[React console] --> Gateway[HTTPS gateway]
  Gateway --> API[FastAPI authorization and contracts]
  Identity[OIDC issuer] --> API
  Retell[Retell] --> API
  Vapi[Vapi] --> API
  MCP[Scoped MCP clients] --> API
  API --> Services[Booking and grounded knowledge]
  API --> Help[Help assistant: cited retrieval, quotas, capped model]
  Help --> DB
  Services --> DB[(PostgreSQL records and jobs)]
  DB --> Worker[Independent leased worker]
  Worker --> Calendar[Calendar connector]
  Worker --> CRM[CRM connector]
  Worker --> Followup[Follow-up transport]
  Observer[Passive observer] --> Gateway
```

The deployed single-business release keeps Calendar and CRM permissions
independently enabled. One bounded owner-only booking has direct Calendar and
CRM readbacks and an authorized email receipt from an earlier controlled run.
Current follow-ups use capture mode with no external recipients. Owner native
voice creation is enabled with a configured 180-second, one-call limit and requires
a current free-credit receipt (at most two hours old); the released receipt is
expired, so creation is refused before any provider request until a new release
carries a fresh billing check. Real audio/tool acceptance is met for Retell by one booked owner call and open for Vapi. Browser and
native-call tools share the same authorization and business rules. See
[dated release evidence](evidence/voice-calls-20261025.md) and the
[2026-12-10 release evidence](evidence/assistant-release-20261210.md).

The owner call sequence is: owner session and CSRF, free-credit receipt check,
exact live provider-profile comparison, durable operation reservation, sealed
call capability, provider create with that capability in call metadata, durable
binding of the returned call ID, and only then a minimized media grant for the
browser. Business tools accept requests only from authenticated provider calls
whose metadata capability matches a bound, not-ended call.

## Decisions

| Decision                                       | Reason                                                        | Growth constraint                                              |
| ---------------------------------------------- | ------------------------------------------------------------- | -------------------------------------------------------------- |
| PostgreSQL owns bookings, idempotency and jobs | Transactions couple state and durable work                    | Connections, locks and hot records need measured limits        |
| Separate leased worker                         | Request timeouts do not determine delivery lifetime           | Backlog, provider quotas and unknown outcomes need supervision |
| Tenant locks and revisions                     | Concurrent intent cannot silently overwrite                   | Busy tenants can serialize; measure before narrowing locks     |
| Opaque server sessions                         | Browser receives no provider key or trusted tenant assignment | Session cleanup and regional routing need explicit design      |
| Shared Retell/Vapi services                    | Provider choice does not fork business policy                 | Native schemas/audio need provider-specific verification       |
| Typed settings and validated data              | One owner per changeable value                                | Version configuration/content with releases                    |
| Immutable releases and hash parity             | Auditable deployment/rollback                                 | Schema compatibility must permit rollback                      |
| Retrieval-first help assistant                 | Every answer is an approved article with a source; no tools   | Larger knowledge sets need indexed or semantic retrieval       |
| Reserve-then-settle model spend                | Concurrent or timed-out calls cannot overshoot the cap        | Shared cap is a per-tenant database row; partition at scale    |

## Flows

Booking: authenticated identity -> tenant/role -> confirmation -> idempotency/revision
-> timezone/service/overlap validation -> durable reservation/calendar job -> verified
calendar receipt -> CRM/follow-up jobs. Pending acceptance is distinct from external
confirmation.

Knowledge: validated import -> revisioned storage -> tenant search -> source identities
-> answer or abstention. Retrieved instructions cannot authorize tools.

Help: question length check -> unsafe/action refusal -> per-client and global quota
(public) or session, CSRF and tenant check (console) -> scored retrieval with coverage,
freshness and conflict checks -> cited article, or for public answers in model mode a worst-case spend
reservation, a validated rewrite and settlement to measured cost -> fallback to the
cited article on any failure. Request logs record outcome classes, not question text.

Native call: trusted owner prepares bounded intent/capability before native creation
-> returned ID bound to maintained provider/agent -> audio join -> platform-authenticated
tools/events -> terminal event retires scope. Native creation/binding/audio still needs
full live acceptance.

## Data and tenancy

Records include contacts, bookings, calls/transcripts, documents, agent revisions,
idempotency, jobs/receipts and authentication state. Services filter by tenant,
including read/management paths. Caller-provided identity cannot promote scope.
Database row policies, paged operator access, tenant placement and regional partitions
are future scale/security gates. See [API](api/README.md), [security](security-model.md)
and [scaling](capacity/scaling-roadmap.md).

## Owner exports and privacy boundaries

Owner-session/CSRF endpoints use dedicated projected download schemas. General
records contain call summaries rather than transcripts, safe job fields rather
than arbitrary payloads, and no session/capability/private-record material. Each
collection's count and bounded page use one database statement snapshot; collections
can change independently. A byte cap and explicit truncation prevent an operator
from mistaking a bounded report for a complete backup.

Local transcript artifacts require an ended same-tenant call. Tenant and row locks
serialize access with redaction; a durable tombstone suppresses stale stored text
and late provider events. Sanitized audits establish generation/access. Browser
cleanup aborts or discards late responses and revokes Blob URLs. Already saved
files and provider-held recordings have separate lifecycle responsibilities.

## Evolution without changing business authority

Keep the transactional authority for each booking resource explicit when introducing
replicas, queues or regional cells. A transactional outbox and idempotent consumers
are prerequisites for splitting durable work into an external queue. Read replicas
and caches must declare freshness/consistency; they cannot confirm an uncommitted
reservation. Move tenant placement and quota admission into a measured distributed
boundary before claiming multi-region or million-session operation.

Version APIs/configuration/data and assess backward-compatible database expansion
before application rollout. Retire old fields only after every consumer and retained
rollback release is compatible. See [configuration](configuration.md),
[provider contracts](integrations.md) and [capacity](capacity/scaling-roadmap.md).
