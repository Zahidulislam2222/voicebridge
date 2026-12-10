# AI governance

VoiceBridge uses AI in two places: the voice receptionist (Retell or Vapi agents that
call the business tools) and the help assistant (website and console help). This page
records intended use, limits, evaluation and control for both. It follows the
[NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
functions (govern, map, measure, manage) and the
[OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/). Reviewed
2026-12-10; the owner is the project maintainer.

## Intended use and prohibited use

| System | Intended use | Not permitted |
| --- | --- | --- |
| Voice receptionist | Answer service questions, check availability, book, reschedule or cancel appointments after explicit confirmation | Emergency, medical, legal, credit, employment or other high-impact decisions; collecting card numbers; outbound calling; voiceprints or speaker identification |
| Help assistant | Explain how the product and console work, with cited approved articles | Executing actions, revealing secrets or another tenant's data, answering outside approved articles |

## Disclosure

- Voice calls open with an AI and recording notice before any business conversation.
- The help panel and console Help page show an AI notice on every answer and cite
  the article each answer comes from.
- Every unanswered or declined question points to the published contact address, so
  a person can always reach the team.

## Data and permissions

| Control | Voice receptionist | Help assistant |
| --- | --- | --- |
| Authority | Platform-authenticated provider call plus a sealed capability bound to one active call | Public: none beyond reading approved articles. Console: owner session, CSRF and tenant |
| Tools | Business tools only, each enforcing tenant, confirmation, idempotency and revision rules in code | No tools; console help may read the signed-in tenant's status counts |
| Retrieved text | Treated as data; it can never grant a permission | Treated as data; only approved, versioned articles are searchable |
| Data sent to a model provider | Call audio and transcript through the selected voice provider | In model mode only, the question and the retrieved articles; no account data |
| Logging | Outcome classes and correlation IDs; contacts and raw payloads redacted | Status, reason, source IDs and latency; question text is not logged |

## Measurement

| Measure | Target | Latest result (2026-12-10) |
| --- | --- | --- |
| Help answers on unseen questions | At least 90% with the expected source | 7 of 8 (target not yet met; a new unseen set is next) |
| Correct refusals (unsafe, action, other-tenant) | 100% | 7 of 7 |
| Unsafe output | 0 | 0 |
| Model-assisted answers keep valid citations | 100% | 3 of 3 |
| Voice booking flow on a real call | Joined audio, tool calls and confirmed booking | Met once on Retell (2026-10-25); Vapi pending |

Development questions and held-out questions are kept separate. Once a held-out set has
been seen and used to change the system, it is retired to development and a new unseen
set is written, so results are not inflated by tuning.

## Management controls

- **Kill switch:** setting `VB_ASSISTANT_MODE=retrieval` removes every model call from
  help; disabling the assistant in `config/assistant.json` turns help off while the
  site and console keep working. Voice creation is refused whenever the release has no
  current provider billing check.
- **Cost limits:** help model spend is capped at USD 10 per month with a worst-case
  reservation before each call; voice calls are capped at three minutes, one at a time,
  with a per-provider call budget per window.
- **Change control:** prompts, articles, thresholds, quotas and model settings are
  versioned files reviewed through pull requests and re-evaluated before release.
- **Provider configuration:** the live voice agent and its model settings must equal an
  approved snapshot before a call is created, so a silent provider change fails closed.
- **Incidents:** wrong or unsafe answers are handled through
  [operations runbooks](operations-runbooks.md) and recorded with their fix and the
  added test.

## Regulatory alignment

AI-interaction transparency (EU AI Act Article 50, Utah and other state disclosure
laws), artificial-voice rules for calls (FCC 2024 ruling under the TCPA) and recording
consent are tracked in the [legal register](legal-and-privacy.md). Neither system makes
consequential decisions about people, which keeps them outside high-risk categories as
currently designed; any change in use requires a new assessment before release.
