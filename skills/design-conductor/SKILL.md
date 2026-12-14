---
name: design-conductor
description: Use when a UI, frontend, animation or visual design task could be handled by more than one installed design pack (emilkowalski/skills, impeccable, taste-skill), when those packs give different numbers for the same decision, or when the task is a game HUD, a chart or design tokens that none of them cover.
---

# Design Conductor

Three design packs, one decision. Each upstream pack is strong in its own territory and they disagree on shared ground: springs, durations, fonts, contrast, line length, modals. This skill names the surface, hands the task to the pack that owns it, and settles the disagreements with a fixed ruling so you do not re-read three packs to reach one number.

## Step 1: name the surface

Pick exactly one. The surface decides everything after it.

| Surface | It is | Owner |
|---|---|---|
| `marketing` | Landing, company, product or shop site that a visitor reads once | taste-skill (`design-taste-frontend`) |
| `product` | Logged-in app, dashboard, tool, settings, anything used daily | impeccable (`/impeccable`, Operate mode) |
| `native` | React Native, Expo, Swift | Emil `animate-expo`, `write-swift`; impeccable `ios.md`, `android.md` |
| `game` | In-game HUD, menus, overlays | `game-hud-design` in this pack |

Motion and gestures on any surface: Emil's skills say how to build it; the surface owner's numbers bound it (see rulings).

Charts on any surface: `chart-design`. Tokens shared between packs: `design-token-bridge`.

## Step 2: route

Read [references/routing.md](references/routing.md) for the exact upstream skill or command per task (build, review, fix, polish, copy, performance). Load only that one upstream skill.

If the owner pack is missing, run `python3 scripts/doctor.py` from this skill's folder; it prints what is installed and the install command for what is absent. [references/setup.md](references/setup.md) has the details and the hook rules.

## Step 3: apply the rulings

When two packs give different values, do not average them and do not pick by preference. Look up the row in [references/rulings.md](references/rulings.md) and use the value for your surface. The short form:

- A marketing page built with taste-skill follows taste-skill's numbers exactly; its gate checks them.
- A product surface never inherits taste-skill's site bans (modals, accordions, sticky, dark, Inter, 7:1). Those are scoped to pages a visitor reads once.
- Springs belong to gestures. Bounce is 0 unless a fling carried momentum into the animation.
- An existing project token or font beats every pack's default.
- The stricter accessibility value wins wherever two apply.

## Step 4: check

After editing, from this skill's folder:

```bash
python3 scripts/rulings_lint.py <path> --surface product
```

It checks the machine-checkable rulings (motion, type floor, viewport) and prints `file:line rule message`. Then run only the surface owner's own gate: taste-skill's gate on `marketing`, `npx impeccable detect` on `product`. Never both on the same files.

## Output shape

State decisions as a table: decision, value, ruling id (for example `R01`) or upstream file. A decision with no ruling and no upstream source is marked `own judgment`.
