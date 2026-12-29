# Design Conductor

**One router over the three best design skill packs, with a ruling for every place they disagree.**

[emilkowalski/skills](https://github.com/emilkowalski/skills), [impeccable](https://github.com/pbakaus/impeccable) and [taste-skill](https://github.com/Leonxlnx/taste-skill) each make a coding agent better at design. Install all three and the agent meets three answers to one question:

| Decision | Emil | impeccable | taste-skill |
|---|---|---|---|
| Spring bounce | 0.1–0.3 | not by reflex | no bounce, no overshoot |
| Ease-out curve | `(0.23, 1, 0.32, 1)` | `(0.16, 1, 0.3, 1)` | `(.2, .8, .2, 1)` |
| Body text contrast | — | 4.5:1 | 7:1 |
| Line length | 65ch | 45–75ch | 62 characters |
| Inter | — | flagged, can be allowed | never |
| Modals and sheets | builds them | bottom sheets on phones | none on a page |

Design Conductor reads the task, names the surface, sends the work to the pack that owns it, and answers each conflict from a fixed table. The agent loads one short skill and one row instead of three packs.

## What is in it

4 skills, 18 rulings, 14 lint rules, no dependencies.

| Skill | Use |
|---|---|
| [`design-conductor`](skills/design-conductor/SKILL.md) | Names the surface (`marketing`, `product`, `native`, `game`), routes to the exact upstream skill or command, applies the rulings |
| [`game-hud-design`](skills/game-hud-design/SKILL.md) | In-game UI: glance budget, thumb reach, damage numbers, timers, feedback on the game's clock |
| [`chart-design`](skills/chart-design/SKILL.md) | Charts and stat tiles: form by question, series colour, direct labels, axes, tooltips |
| [`design-token-bridge`](skills/design-token-bridge/SKILL.md) | One token source for all packs, DTCG export, contrast checks |

The last three cover ground the upstream packs leave open.

### The rulings

[`rulings.md`](skills/design-conductor/references/rulings.md) lists each decision, what every pack says with the file it says it in, and the value to use per surface. A few:

- **R01** Springs belong to gestures. Bounce is 0 unless a fling carried momentum. A marketing page has no springs.
- **R09** A product keeps the body font it ships; a new marketing page does not use Inter.
- **R13** 4.5:1 is the floor for all text; 7:1 for ink on a marketing page and for long reading text.
- **R15** taste-skill's bans on modals, accordions and sticky elements apply to pages a visitor reads once, never to a product.
- **R18** One gate per surface: taste-skill's gate on marketing, `npx impeccable detect` on product.

### The scripts

Plain Python 3.10+, standard library only.

```bash
# which upstream packs are installed, and how to add the rest
python3 skills/design-conductor/scripts/doctor.py

# check code against the machine-checkable rulings
python3 skills/design-conductor/scripts/rulings_lint.py src --surface product

# CSS custom properties to a Design Tokens (DTCG) file, plus contrast pairs in every theme
python3 skills/design-token-bridge/scripts/tokens_to_dtcg.py tokens.css -o tokens.json
python3 skills/design-token-bridge/scripts/tokens_to_dtcg.py tokens.css --contrast color-ink:color-ground:7
python3 skills/design-token-bridge/scripts/tokens_to_dtcg.py tokens.css --theme dark -o tokens.dark.json
```

`rulings_lint.py` prints `file:line severity rule [ruling] message`:

```
src/sheet.css:14 error ease-in [R04] `ease-in` delays the moment the user is watching; use ease-out
src/sheet.tsx:31 warn bounce-value [R01] bounce above 0.2; bounce is 0 unless a fling carried momentum (bounce 0.3)
product: 1 errors, 1 warnings, 0 notes
```

## Install

Claude Code:

```
/plugin marketplace add Egecan33/design-conductor
/plugin install design-conductor@design-conductor
```

Any agent that reads `SKILL.md` folders (Codex, Cursor, Gemini CLI, OpenCode and others):

```bash
npx skills@latest add Egecan33/design-conductor
```

Then install the upstream packs you want. `doctor.py` prints the command for each one that is missing, and the conductor routes around a pack that is absent.

```bash
npx skills@latest add emilkowalski/skills
npx impeccable install
npx skills add https://github.com/Leonxlnx/taste-skill --skill "design-taste-frontend"
```

## Use

Ask for design work as usual. The conductor loads when more than one pack could answer:

> Add a filter bottom sheet with drag-to-dismiss to the dashboard.

```
surface: product → owner: impeccable, motion through Emil `gestures`

| Decision      | Value                                              | Source |
|---------------|----------------------------------------------------|--------|
| Open / close  | 300ms / 220ms, drawer curve                        | R02, R03, R05 |
| After a drag  | spring from release velocity, bounce 0             | R01 |
| Body font     | keep Inter, add an impeccable ignore with a reason | R09 |
| Contrast      | 4.5:1                                              | R13 |
| Sheet allowed | yes                                                | R15 |
```

## How it stays honest

- Upstream packs are linked, never copied. [`sources.lock.json`](sources.lock.json) pins the commits the rulings were written against; [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) credits the authors.
- Every ruling cites the upstream file it comes from.
- The numbers in this README are checked by `scripts/validate_pack.py` in CI.
- What was tested and how is in [`docs/VALIDATION.md`](docs/VALIDATION.md); design decisions are in [`docs/DESIGN.md`](docs/DESIGN.md).

## Related

[70-Token Skills](https://github.com/Egecan33/70-token-skills) keeps 30 more agent skills on disk behind one router that costs about 70 tokens of context.

## Credits

All the craft knowledge routed here belongs to [Emil Kowalski](https://github.com/emilkowalski), [Paul Bakaus](https://github.com/pbakaus) and [Leonxlnx](https://github.com/Leonxlnx). Star their repositories; this one only conducts.

## Licence

MIT. The upstream packs keep their own licences (MIT, Apache-2.0, MIT).
