# Routing: task to upstream skill

Names are the upstream skills' own `name` fields at the commits pinned in `sources.lock.json`. As Claude Code plugins they are namespaced: `emil:<name>`, `taste-skill:design-taste-frontend`, `/impeccable <command>`.

Load one row's skill, not the whole pack.

## By task

| Task | `marketing` | `product` | `native` |
|---|---|---|---|
| Plan before code | taste `design-taste-frontend` (it deals palette, type, hero) | `/impeccable shape` | `/impeccable shape` |
| Build a page or screen | taste `design-taste-frontend` | `/impeccable` (plain build) | Emil `write-swift`, `animate-expo` |
| Compare several directions | Emil `prototype` | Emil `prototype`, `/impeccable live` | Emil `prototype` |
| Pick a component library | Emil `pick-ui-library` | Emil `pick-ui-library` | — |
| One animation | taste `references/motion.md` | Emil `animate` | Emil `animate-expo` |
| Several elements moving together | taste `references/moments.md` | Emil `choreograph` | Emil `animate-expo` |
| Drag, swipe, sheet | Emil `gestures` | Emil `gestures` | Emil `animate-expo` |
| Toasts | — | Emil `ask-sonner` | — |
| Typography | taste `references/layout-v4.md` | `/impeccable typeset` | `/impeccable typeset` |
| Colour | taste `references/system.md` | `/impeccable colorize` | `/impeccable colorize` |
| Layout and spacing | taste `references/layout-v4.md`, `sections.md` | `/impeccable layout` | `/impeccable adapt` |
| Copy | taste `references/copy.md` | `/impeccable clarify` | `/impeccable clarify` |
| Empty states, first run | `/impeccable onboard` | `/impeccable onboard` | `/impeccable onboard` |
| Errors, i18n, edge cases | `/impeccable harden` | `/impeccable harden` | `/impeccable harden` |
| Phone feel on the web | Emil `mobile-native` | Emil `mobile-native` | — |

## By review or fix

| Symptom or request | Skill |
|---|---|
| "Review the design" (UX, hierarchy) | `/impeccable critique` |
| "Audit" (a11y, performance, theming, responsive) | `/impeccable audit` |
| Review motion code | Emil `review-animations` |
| Motion audit of a whole codebase, as a plan | Emil `improve-animations` |
| Where would motion help | Emil `find-animation-opportunities` |
| Too much motion | Emil `remove-animations` |
| Dropped frames, jank | Emil `animation-performance` |
| Animation jumps when interrupted | Emil `interrupt-ui` |
| Layout shift | Emil `fix-layout-shift` |
| Breaks with long names, zero items, RTL | Emil `break-ui` |
| Looks generic or AI-made | `marketing`: taste gate. `product`: `npx impeccable detect`, then `/impeccable bolder` or `distill` |
| Too loud / too safe | `/impeccable quieter` / `/impeccable bolder` |
| Final pass before shipping | `/impeccable polish`, then `rulings_lint.py` |
| Turn this session's corrections into rules | Emil `learn-taste` (see R17 for where it writes) |

## Covered by this pack

| Task | Skill |
|---|---|
| In-game HUD, menus, damage numbers, timers | `game-hud-design` |
| Any chart or stat tile | `chart-design` |
| One token file for all packs, DTCG export, contrast check | `design-token-bridge` |

## Order for a full feature

1. Name the surface.
2. Plan with the owner.
3. Build with the owner; motion through Emil's skills inside the owner's bounds.
4. Break it: `break-ui`, `interrupt-ui`, `fix-layout-shift`.
5. `rulings_lint.py`, then the owner's gate.
6. `learn-taste` to keep what was corrected.
