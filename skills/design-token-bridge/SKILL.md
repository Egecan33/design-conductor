---
name: design-token-bridge
description: Use when a project has design tokens in more than one place (CSS custom properties, a DESIGN.md, a pack's own system.css, motion tokens in component files), when exporting tokens for Figma, Style Dictionary or another tool in DTCG format, or when checking colour token pairs for contrast.
---

# Design token bridge

Each upstream pack brings its own tokens: taste-skill ships a `system.css`, impeccable keeps tokens in `DESIGN.md` frontmatter and `.impeccable/design.json`, Emil's skills define motion tokens (`--ease-out`, `--ease-drawer`). Used together they produce three sources for one value. This skill keeps one.

## One source

The source of truth is one CSS file of custom properties on `:root` (plus `[data-theme]` blocks for themes). Everything else is generated from it or points to it.

| Token group | Naming | Filled from |
|---|---|---|
| Colour | `--color-<role>`: `ground`, `surface`, `ink`, `muted`, `accent`, `danger`, `success` | The surface owner's palette step |
| Type | `--font-<role>`, `--text-<step>`, `--leading-<step>` | The surface owner's type step |
| Space | `--space-<n>` on a 4px base | The surface owner; taste-skill's scale is 4, 8, 12, 16, 24, 32, 48, 64, 96, 128 |
| Radius | `--radius-<size>` | The surface owner |
| Motion | `--ease-out`, `--ease-in-out`, `--ease-drawer`, `--duration-<role>` | Rulings R02 and R03: one ease-out per project |

Name by role, not by value: `--color-ink`, not `--gray-900`. A role survives a rebrand; a value name does not.

## Steps

1. **Collect.** Find every place a value is defined: `grep -rn -- '--[a-z-]*:' src`, the pack files above, hard-coded hex or `ms` values in components.
2. **Merge.** Where two sources disagree, the project's shipped value wins; where nothing is shipped, the surface owner's value wins (see `rulings.md` in `design-conductor`).
3. **Write** the one CSS file. Point `DESIGN.md` at it instead of repeating values.
4. **Export** for other tools:

```bash
python3 scripts/tokens_to_dtcg.py src/styles/tokens.css -o tokens.json
```

The output follows the Design Tokens Community Group format: `$type` and `$value`, colours as sRGB components with a hex, dimensions and durations as value plus unit, `cubicBezier` as four numbers, `var(--x)` as an alias. Hex, `rgb()`, `hsl()` and `oklch()` are read. Names nest on dashes: `--color-ink` becomes `color.ink`. Values with no token type (shadows, `calc()`, `clamp()`) are listed on stderr and left out. The export holds the default values; run it again with `--theme dark -o tokens.dark.json` for each theme.

5. **Check contrast** on the pairs that carry text:

```bash
python3 scripts/tokens_to_dtcg.py src/styles/tokens.css \
  --contrast color-ink:color-ground \
  --contrast color-muted:color-ground:4.5 \
  --contrast color-accent:color-ground:3
```

Each line prints `pass` or `FAIL` with the ratio; the exit code is 1 if any pair is under its minimum. Minimums come from ruling R13: 4.5 for text, 7 for ink on a marketing page, 3 for large text and non-text marks. Every theme in the file is checked and named at the end of its line:

```
pass color-ink:color-ground 18.88:1 (min 4.5:1) [default]
FAIL color-ink:color-ground 1.49:1 (min 4.5:1) [dark]
```

A theme is a `[data-theme=NAME]`, `.dark` or `.light` block, or `@media (prefers-color-scheme: ...)` (named `@media dark`). It inherits every default value it does not change. `--theme dark` limits the check to one theme.

## Rules

- A component never holds a raw colour, duration or curve. If a value is needed twice it is a token; if it is needed once it is still a token when a pack's checker measures it.
- Themes change values, never names.
- Generated files (`tokens.json`, platform outputs) are not edited by hand; regenerate them.
