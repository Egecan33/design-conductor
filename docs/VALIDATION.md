# Validation

What was run, on what, and what it showed. Checked 2026-12-14 against the upstream commits in `sources.lock.json`; theme support in `tokens_to_dtcg.py` was added and checked 2026-12-29.

## Automated

| Check | Command | Result |
|---|---|---|
| Unit tests for the three scripts | `python3 -m unittest discover -s tests` | 44 tests pass |
| Pack consistency (frontmatter, links, word budgets, lock file, README numbers, marketplace) | `python3 scripts/validate_pack.py` | passes |

CI runs both on Python 3.10 and 3.13.

## Upstream facts

Three read-only surveys, one per upstream repository, produced the skill names, install commands and numeric rules. Every value quoted in `rulings.md` was then looked up again in the cited upstream file with a text search before the ruling was written. Two statements from the surveys that the search did not confirm (a heading-weight rule and a claim about how taste-skill's gate treats an app) were left out.

The search also showed one thing the surveys missed: taste-skill's kit `system.css` sets durations to `.001ms` under reduced motion, the pattern impeccable's audit flags. R08 records it.

## Agent scenarios

Two scenarios, each run once without this pack (the agent had the three upstream packs) and once with it. Same model, fresh context each time.

**A. Product surface, conflict-heavy.** "Filter bottom sheet with drag-to-dismiss in an analytics dashboard: duration, easing or spring, bounce, keep Inter or not, contrast, line length, reduced motion, is a sheet allowed."

| | Without | With |
|---|---|---|
| Files opened to decide | upstream files across all three packs, 5 tool calls | `SKILL.md` and `rulings.md`, 2 tool calls |
| Decisions | same values on every point | same values, each with a ruling id |
| Total tokens for the run | about 96,000 | about 75,000 |

The agent without the pack reached the same answers; it did so by reading and reconciling the packs itself. The pack's effect here is fewer files, a citeable id per decision, and the same answer each time.

**B. Game HUD and charts, gap-heavy.** "In-match HUD for a mobile card battler" and "win-rate line chart for 5 decks plus a usage bar chart".

| | Without | With |
|---|---|---|
| HUD sizes, placement, timer warning, damage-number life | marked "no pack covers this, my own judgment" | cited from `game-hud-design` |
| Chart colours, labels, gridlines, axes, animation | marked "my own judgment" | cited from `chart-design` |
| Left to judgment | most of both answers | exact palette hex values |

The second runs raised three unclear points, all fixed afterwards: R02 now names a default sheet duration, R06 and `chart-design` now agree on the first-load draw-in, and R02 points game feedback timing at `game-hud-design`.

## Smoke runs on real files

- `rulings_lint.py` on a Next.js application's `src` folder: 25 findings, among them tracking tighter than -0.04em and two long loop animations.
- `rulings_lint.py --surface marketing` on taste-skill's `system.css`: reports the reduced-motion block as a note.
- `tokens_to_dtcg.py` on taste-skill's `system.css`: 84 tokens written, 8 listed as having no token type. The first version wrote 86; the two extra came from `html[data-radius] .card`, a component, not the root.
- `tokens_to_dtcg.py --contrast` on shadcn/ui's `apps/v4/app/globals.css` (commit `00d00f6`), five pairs: the first version checked the light values only. Now the `.dark` block is checked too, and `destructive-foreground:destructive` shows 4.35:1 in the default theme and 1.65:1 in dark. This compares two token values; it does not show where the page uses them together.
- `doctor.py` on a machine with none of the three packs: lists all three as missing with their install commands, exit code 1.

## Scope notes

- Each agent scenario was run once per arm; the figures describe those runs.
- `rulings_lint.py` works line by line. A looping animation whose `infinite` keyword sits on a different line from its duration is reported as a long duration; add `conductor-ignore: long-duration` on that line.
- `doctor.py` recognises a pack by its skill folder name under the usual skill and plugin folders.
- `tokens_to_dtcg.py` reads `:root` and `html` blocks and the theme blocks `[data-theme=NAME]`, `.dark`, `.light` and `@media (prefers-color-scheme: ...)`. Other theme attributes and class names are not recognised as themes.
- Within one theme the later declaration wins; selector specificity and `!important` are not weighed. Values behind another condition (a width query, `@supports`, a second attribute) only fill names the theme lacks, so a high-contrast variant is not checked.
- Contrast needs opaque colours and does not read `light-dark()` or `color-mix()`; such a pair is reported as an error, not passed.
- The gap skills state design rules from general practice; they were exercised in scenario B and not measured against shipped games or dashboards.
- Rulings describe the upstream packs at the pinned commits.
