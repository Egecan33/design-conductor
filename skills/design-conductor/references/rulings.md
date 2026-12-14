# Rulings

Where the three packs give different values for one decision, this table is the answer. Find the row, read the column for your surface, cite the id.

Sources are upstream files at the commits in `sources.lock.json`. Emil = `emilkowalski/skills`, Imp = `pbakaus/impeccable` (`skill/reference/`), Taste = `Leonxlnx/taste-skill` (`skills/taste-skill/`).

Two rules sit above every row:

- **Existing beats default.** A token, font or curve the project already ships wins over any pack's default. Rulings fill decisions the project has not made.
- **Stricter accessibility wins.** If two values apply and one is safer for a user with low vision, a motor impairment or vestibular sensitivity, use that one.

## Motion

| Id | Decision | Upstream positions | `marketing` | `product`, `native`, `game` |
|---|---|---|---|---|
| R01 | Springs and bounce | Emil: springs with bounce 0.1–0.3 (`gestures`, `emil-design-eng`); Emil `apple-design`: bounce 0 by default. Imp: no bounce or elastic by reflex (`animate.md`). Taste: no bounce, no overshoot (`references/motion.md`) | No springs. Curves from R03 only | Springs only on elements the finger moved (drag, swipe, sheet release), starting from release velocity. Bounce 0. Bounce up to 0.2 only when a fling carried momentum. Nothing a button or key triggered bounces |
| R02 | Duration | Emil: UI under 300ms; modals, drawers, sheets, toasts are the exception (`animate`). Imp: 100–150 feedback, 150–300 state, 300–500 overlay, 500–800 focal entrance (`animate.md`). Taste: hover 150 in / 120 out, press 90, panel 200, slide 240 (`references/motion.md`) | Taste's tokens exactly; its checker measures them | Feedback 100–160ms, state change 150–250ms, overlays and sheets 200–500ms: default 300ms to open, 200ms for a small popover or floating drawer. Nothing over 500ms. The 500–800ms focal entrance is for first run and marketing only. `game`: result feedback follows the table in `game-hud-design` |
| R03 | Ease-out curve | Emil `cubic-bezier(0.23, 1, 0.32, 1)`, drawer `(0.32, 0.72, 0, 1)` (`animate`). Imp `(0.16, 1, 0.3, 1)` (`animate.md`). Taste `(.2,.8,.2,1)` UI, `(.22,1,.36,1)` entrance (`references/motion.md`) | Taste's two curves | One ease-out token per project. No token yet: Emil's, with the drawer curve for sheets. All three are the same family; mixing them in one product is the error |
| R04 | `ease-in` | Emil: never on UI (`review-animations/STANDARDS.md`). Others silent | Never for an element entering or responding | Same |
| R05 | Exit vs enter | Emil and Imp: exit faster. Taste: hover out 120 vs in 150 | Agreement: exit is 70–85% of enter | Same |
| R06 | What never animates | Emil: anything triggered 100+ times a day or from the keyboard (`animate`). Taste: every page needs a hero entrance and 1–2 moments (`references/gate.md`) | Taste: the entrance and moments are required | Emil: keyboard actions, command palettes, tab switches and table data do not animate. Chart data does not animate on update, sort or filter; one draw-in of 300ms or less on first load is the ceiling (`chart-design`). No entrance animation on a view opened daily |
| R07 | Stagger | Emil: 30–80ms steps, total under 300ms (`choreograph`). Imp: no identical section fades (`animate.md`). Taste: h1 lines 80ms apart, no scroll reveals (`references/motion.md`) | Taste: hero lines only, no scroll reveals | Emil's values, on the first load of a list only, never on re-sort or filter |
| R08 | Reduced motion | Emil: fewer and gentler, not zero; keep opacity, drop transform (`animate`). Imp: intentional alternative; a global `0.01ms` kill is flagged (`audit.md`). Taste: its kit's `system.css` sets durations to `.001ms` under reduced motion for everything outside card loops, and its gate does not allow kit files to be edited | The kit's block stays as shipped; your own additions on the page fade in 200ms or less instead of jumping | Replace movement with a fade of 200ms or less. No global `0.01ms` override. Gesture tracking stays; flings and bounce go |

## Type

| Id | Decision | Upstream positions | `marketing` | `product`, `native`, `game` |
|---|---|---|---|---|
| R09 | Inter and other common faces | Taste: never Inter, Roboto, Open Sans, Lato, Montserrat, Poppins, Space Grotesk, Plus Jakarta Sans (`references/layout-v4.md`). Imp: detector flags Inter as overused; the README shows how to allow a brand font | Not on a new page. Use the dealt pairing | Keep the face the product already ships. Add an impeccable ignore with the reason instead of swapping a working body font |
| R10 | Line length | Taste: at most 62 characters (`references/layout-v4.md`). Emil: `65ch` (`ui-cheatsheet.md`). Imp: 65–75ch (`craft-floor.md`), 45–75ch (`typeset.md`) | 62 characters | 45–75ch, target 65ch |
| R11 | Smallest text | Taste: nothing under 13px. Imp: under 12px flagged. Emil: inputs at least 16px on phones (`mobile-native`) | 13px | 12px, for dense tables and labels only; body 14px or more. Inputs 16px on phones on every surface |
| R12 | Heading tracking | Emil: `-0.02em` on large headings (`ui-cheatsheet.md`). Imp: floor `-0.04em`, `-0.02` to `-0.03em` reads better (`craft-floor.md`) | `-0.02em` default, never tighter than `-0.04em` | Same |

## Colour and components

| Id | Decision | Upstream positions | `marketing` | `product`, `native`, `game` |
|---|---|---|---|---|
| R13 | Body text contrast | Imp: 4.5:1 body, 3:1 large (`craft-floor.md`). Taste: 7:1 ink, 4.5:1 muted (`references/backgrounds.md`) | 7:1 ink, 4.5:1 muted | 4.5:1 floor for all text including placeholders; 7:1 for long reading text. 3:1 for large text, icons and focus rings |
| R14 | Pure black, dark pages | Taste: never `#000`; dark pages are tech only (`references/system.md`, `SKILL.md`). Imp: light or dark follows where the product is used (`colorize.md`) | Taste's rule | Theme follows the use scene and the product's existing themes. A near-black ink instead of `#000` on large surfaces |
| R15 | Modals, sheets, accordions, carousels, sticky elements | Taste: no popups or modals, nothing fixed but the nav, FAQs open in full, no carousel (`references/layout-v4.md`, `system.md`, `sections.md`). Emil builds drawers and sheets (`gestures`). Imp: bottom sheets on phones (`adapt.md`) | Taste's bans | The bans do not apply. Use a sheet or dialog when the task needs protected focus; inline otherwise |
| R16 | Touch targets | Emil: 44×44px, 44pt iOS, 48dp Android (`gestures`, `animate-expo`). Imp: 44px, WCAG 24px minimum (`audit.md`). Taste: buttons 44px tall | Agreement: 44px on touch, 48dp on Android. 24px is the floor for a dense pointer-only tool | Same |

## Tooling

| Id | Decision | Ruling |
|---|---|---|
| R17 | Who writes `DESIGN.md` | impeccable owns the file and its format (`/impeccable document`). Emil's `learn-taste` adds rules under a `## Learned rules` heading and never rewrites other sections. Tokens come from one file (see `design-token-bridge`) |
| R18 | Which gate runs | One gate per surface. `marketing`: taste-skill's gate, which registers a Stop hook and blocks finishing while a build is armed. `product`: `npx impeccable detect`. Taste's gate measures a company website (one section per screen, its own tokens), so it is not run on a product surface; two gates on one file report the same decision against different numbers |
