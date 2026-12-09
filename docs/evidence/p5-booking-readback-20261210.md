# P5.1 booking readback — 2026-12-10

Read-only comparison of the first voice booking across the live database, Google Calendar and the call transcript. Nothing was written to any system.

## What was compared

| Field | Live database (appointment `5f37df2c…`) | Google Calendar event | Match |
| --- | --- | --- | --- |
| Event ID | `external_id` equals the appointment ID | Event ID equals the appointment ID | Yes |
| Status | confirmed | confirmed | Yes |
| Service | Appliance repair | Summary "Appliance repair" | Yes |
| Start | 2026-10-27 14:00 UTC | 2026-10-27 10:00 −04:00 | Yes, same instant |
| Time zone | Business zone America/New_York | Event zone Asia/Dhaka | **No — defect** |

The booking came from Retell call `intent-e49b24e3…`, which ended on 2026-10-25 at 07:07 UTC.

## Transcript confirmation

The stored transcript of that call contains the read-back and the explicit confirmation before the booking was made:

- Assistant: "…available on Tuesday, October 27, 2026, at 10:00 AM New York time (UTC-4). Would you like to confirm this booking?"
- Caller: "Yes. That's correct. Please book it."
- Assistant, after the booking: "…appointment for Tuesday, October 27, 2026, at 10:00 AM New York time (UTC-4) is confirmed."

## Defect found

The connector sent only an offset date-time, so Google stored the event in the calendar owner's zone. The instant is correct, but a person opening the event sees Dhaka time. The connector now sends the business IANA zone with start and end. A regression test checks the request body (`test_event_writes_carry_the_business_time_zone`). The fix reaches the live system in the next guarded release. See `DEFECT-LOG.md`.

## Still open for P5.1

1. A capture of the same booking in the signed-in console. This needs the owner's login at the end sitting.
2. A new booking after the release, to confirm that the event carries America/New_York.
3. The caller was a synthesized voice played through speakers, not a live person. This limit still applies.
