# Setup

The conductor links three upstream packs; it carries none of their files. Each stays installed from its own repository, so updates and licences stay with their authors.

## Check what is installed

```bash
python3 scripts/doctor.py            # this machine and the current project
python3 scripts/doctor.py --json     # for scripts
```

It looks for each pack's skills under `~/.claude/skills`, `~/.claude/plugins`, `~/.agents/skills`, `~/.codex/skills` and the same folders in the project, and prints the install command for each missing pack. It reads folders only and runs nothing.

## Install commands (from each pack's README)

| Pack | Command |
|---|---|
| emilkowalski/skills | `npx skills@latest add emilkowalski/skills` or `/plugin marketplace add emilkowalski/skills` then `/plugin install emil@emilkowalski` |
| pbakaus/impeccable | `npx impeccable install` then `/impeccable init`, or `/plugin marketplace add pbakaus/impeccable` |
| Leonxlnx/taste-skill | `npx skills add https://github.com/Leonxlnx/taste-skill --skill "design-taste-frontend"` or `/plugin marketplace add Leonxlnx/taste-skill` then `/plugin install taste-skill@taste-skill` |

Installing runs third-party code. Ask the user before running any of these; do not run them on your own initiative.

A missing pack is not a blocker. Route to the next owner in this order and say so in the output: `marketing` taste → impeccable; `product` impeccable → Emil's `emil-design-eng` plus the rulings; motion Emil → impeccable `animate`.

## Hooks and project files

| Pack | What it adds to a project | Conductor rule |
|---|---|---|
| taste-skill | A Stop hook that runs its gate; needs Node 22+ and Chrome | Arm it on `marketing` work only (R18) |
| impeccable | `PRODUCT.md`, `DESIGN.md`, `.impeccable/`, an optional edit hook | Owner of `DESIGN.md` (R17) |
| Emil | `learn-taste` may write to `DESIGN.md`, a project skill or a lint rule | Appends under `## Learned rules` (R17) |

## Pinned versions

`sources.lock.json` in the repository root records the commit of each pack the rulings and routing were written against. When an upstream moves, `python3 scripts/doctor.py --lock <path>` reports installed versions next to the pinned ones where the pack exposes a version.
