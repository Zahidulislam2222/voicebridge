# VoiceBridge design guide

How to use the existing design system. Token values live only in the source files
below; this guide explains usage and never repeats a value.

## Where the tokens live

| Surface                                                   | Token source                                                                        | Prefix                                                                                                                                        |
| --------------------------------------------------------- | ----------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Operator dashboard and authenticated console (`#/engine`) | `apps/web/src/styles.css` `:root`                                                   | `--ink`, `--muted`, `--line`, `--surface`, `--navy`, `--blue`, `--blue-light`, `--success`, `--warning`, `--danger`, `--radius`, `--duration` |
| Public site (eight public pages)                          | `apps/web/src/components/public-site.css` `.public-site`                            | `--site-*`                                                                                                                                    |
| Console-specific layout                                   | `apps/web/src/components/core-console.css`                                          | reuses dashboard tokens; defines none                                                                                                         |
| Fonts                                                     | `apps/web/public/fonts/` (DM Sans body, Manrope headings), declared in `styles.css` | —                                                                                                                                             |
| Hero visual parameters                                    | validated site data in `apps/web/src/data/site.json`                                | —                                                                                                                                             |

The visual direction and asset provenance are in
[docs/design/visual-direction.md](docs/design/visual-direction.md).

## Rules

- Reuse a token before adding one. A new colour, radius or duration goes into the
  owning token block above, never inline in a component.
- Status colours are semantic: `--success` for a confirmed provider outcome,
  `--warning` for pending, unknown or degraded states, `--danger` for failures and
  destructive actions. Never show success for a state the backend has not confirmed.
- Motion uses `--duration`, has a pause control where it loops, and honours reduced
  motion live, not only at mount.
- Visible copy uses product terms (VoiceBridge, Northline). It never claims
  submission, pricing, testimonials, compliance, capacity or uptime that the
  system has not verified.

## Components

Shared primitives are in `apps/web/src/components/ui.tsx`: `Icon`, `Brand`,
`Button`, `Badge` (tones map to the semantic status tokens), `Empty`, `Notice`,
`Modal` (native dialog with confirmation for destructive actions) and `Field`
(label, hint and error wiring). New screens compose these before adding markup.

Every data view needs loading, empty, error, permission-denied and retry states,
keyboard access with a visible focus ring, and labels readable by screen readers.

## Help assistant (planned, build-plan Phase 11)

The assistant panel uses the same dashboard tokens and primitives. It labels
itself as AI, shows cited sources as links, offers a stop control while a reply
streams, and degrades to retrieval-only results without changing layout.
