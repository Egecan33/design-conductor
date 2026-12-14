# Design decisions

## D1. Link, do not vendor

The three upstream packs are not copied into this repository.

- taste-skill is about 37 MB with roughly 1,600 asset files; its photographs carry their own licences (Creative Commons, including ShareAlike), which the pack's MIT licence does not cover.
- impeccable ships a compiled detector, per-harness builds and a `NOTICE.md` with further third-party credits.
- All three change often. A copy is stale within days.

So the pack refers to upstream skills by name, cites files, and pins the commits it was written against in `sources.lock.json`.

## D2. The surface decides the owner

Most conflicts between the packs disappear once the surface is named, because each pack was written for a different one: taste-skill for company websites a visitor reads once, impeccable for any interface with a mode per kind of use, Emil's skills for motion and interaction on any of them. The router therefore asks one question first and makes every later answer depend on it.

Four surfaces: `marketing`, `product`, `native`, `game`.

## D3. Rulings are a table, not prose

A ruling has an id, the upstream positions with their files, and one value per surface. An agent can cite `R09` in its output and a reviewer can find the row. Two rules sit above the table: what the project already ships beats any default, and the stricter accessibility value wins.

Rulings follow the surface owner wherever the owner's own checker measures the value (taste-skill's gate), because a ruling that makes the owner's gate fail cannot be followed.

## D4. Gap skills are original

`game-hud-design`, `chart-design` and `design-token-bridge` cover areas where a search of all three upstream packs found no guidance (see `docs/VALIDATION.md`). Their content is written for this pack.

## D5. Scripts are dependency-free and read-only

`doctor.py` reads folders and prints install commands; it installs nothing, because installing runs third-party code and that is the user's decision. `rulings_lint.py` covers only rulings a regular expression can check reliably and names the ruling in each finding. `tokens_to_dtcg.py` converts and checks contrast.

## D6. Context budget

The router body stays under 500 words and loads references only when needed; other skills stay under 900 words. `scripts/validate_pack.py` enforces both.

## Updating when an upstream moves

1. Pull the upstream, diff the files cited in `rulings.md` and `routing.md`.
2. Update the rows and `sources.lock.json` together.
3. Run the tests and `scripts/validate_pack.py`.
