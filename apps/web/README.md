# VoiceBridge frontend

React, TypeScript and Vite provide the public website and operator workspace.
Three.js renders voice artwork; Motion handles transitions and scroll effects.
Fonts and artwork are served locally. The Business engine console uses generated
OpenAPI types and supports server-session authentication.

Run from the repository root:

```sh
npm ci
npm run dev
npm test
npm run typecheck
npm run lint
npm run format:check
npm run build
```

`npm run presentation` produces the self-contained browser artifact used by release
tooling. `npm run test:presentation`, `npm run test:release` and
`npm run test:core-contracts` validate packaging and client-contract drift.

## Configuration and state

`src/config/settings.ts` is the typed browser configuration boundary;
`config/development.json` owns server defaults. Maintained copy and interface
records belong to validated data files. Never place secrets in `VITE_` variables:
they are included in browser bundles.

Set `VITE_CORE_API_URL` and matching backend origins to connect the console.
Use `VITE_CORE_SESSION_AUTH=true` in a session-authenticated release. The Business
engine persists through HTTP/PostgreSQL. Native call controls are bounded by the
server's provider and owner authorization gates. The browser asks for the
microphone, requests creation, validates the minimized Retell grant and only then
joins audio; it never creates a provider call itself. Owner recovery works
independently through an exact-call check. Real audio acceptance is met for Retell by one booked owner call and open for Vapi.
A signed-in owner or operator is routed from the workspace destinations to the live
console, which includes Voices, Usage and Help pages. The Help page and the public
help panel call the server assistant through the shared core client, show cited
sources and support cancel and reset.

## Accessibility and delivery

Verify keyboard/focus behavior, narrow layouts, reduced motion, readable errors
and actual CSP violation events. Exercise the exact built artifact. The existing
bundle-size warning is tracked for route splitting and deferred visual modules.

Frontend release 12 (2026-12-10, release 11 plus patched npm dependencies) matched
seven frontend files to the server after 116 local tests and packaged browser checks of 21 routes; the live public browser test
then passed with no errors. The earlier release matched seven frontend files to the
server after local 108-test and packaged browser checks. It serves the artwork separately and
compresses eligible HTML. A fresh Google owner sign-in and Calls-panel readback passed. The panel
shows both configured male providers and the retired Retell operation. With
backend release 20 and later the Start control is available to the owner and shows the
server's limit (180 seconds); while the free-credit receipt is expired the server
refuses creation and the panel reports that no call was created. Frontend release
10 is unchanged and its seven live files match. One booked call does not establish voice
reliability or future-scale reliability. See
[current release evidence](../../docs/evidence/assistant-release-20261210.md),
[voice evidence](../../docs/evidence/voice-calls-20261025.md),
[public criteria](../../docs/public-frontend-spec.md),
[operator criteria](../../docs/frontend-spec.md),
[deployment](../../docs/frontend-deployment.md) and
[earlier evidence](../../docs/evidence/pilot-verification.md).

## Private downloads

The authenticated owner can download a bounded current records report and an
ended call's local transcript. Requests use the session/CSRF boundary; response
metadata controls safe JSON filenames. The report includes counts and truncation
and omits call transcripts, raw job payloads and private authorization records.
Logout, session denial and route cleanup cancel or discard pending downloads;
Blob URLs are released. Files already saved require their own private handling.
See [export acceptance](../../docs/tenant-export-spec.md).
