# Voice evidence review — 2026-12-09

An independent reviewer (fresh context, read-only) assessed whether the five real
Retell web calls of 2026-10-25 close three build-plan criteria. None closes. The
accepted count stays at 26/50.

| Criterion | Verdict | Reason |
| --- | --- | --- |
| P4.2 voice works on browser and phone path, with recordings | Not met | All five calls were browser calls; no phone number was used. The live agent used a Retell stock voice, not the custom ElevenLabs voice accepted under P4.1. Screen recordings exist privately but are not authorized evidence of the custom voice. |
| P4.5 duration, concurrency, destination and start permissions | Partial | The 180-second cap, one-call lease, owner session and free-credit receipt are enforced in code and unit tests, and the billing check and owner approval preceded the calls. No real call exercised a refusal or cut-off, there is no destination limit for a future phone path, and the five-call window was a manual limit. |
| P5.1 real call checks calendar, confirms and books with matching IDs | Partial | Call 5 checked availability, the caller confirmed and booking `5f37df2c` was stored; the calendar job completed at the matching time. The Google event ID was not compared with the database row and console, and the confirmation transcript lines were not cited. The caller was a synthesized voice through speakers. |

## Remaining work

- **P4.2:**
  1. Point the Retell agent at the custom ElevenLabs voice through a reviewed profile change and a new release.
  2. Make a browser call, and a phone call once its cost is approved.
  3. Keep authorized recordings of both calls.
- **P4.5:**
  1. Real-flow checks for the cut-off, a refused second call and a refused stale receipt.
  2. A destination allow-list for the phone path.
  3. The recorded cost warning for each billable window.
  4. Enforce the call count per window in code, or document it as a manual control.
- **P5.1:**
  1. Read back the stored Google event ID for the booking and compare event ID, service, start time and time zone with Calendar.
  2. Capture the console view.
  3. Cite the transcript confirmation.
