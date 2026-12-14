#!/usr/bin/env python3
"""Report which upstream design packs are installed. Reads folders, runs nothing."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

PACKS = {
    "emil": {
        "repo": "emilkowalski/skills",
        "markers": ["emil-design-eng", "review-animations"],
        "install": "npx skills@latest add emilkowalski/skills",
    },
    "impeccable": {
        "repo": "pbakaus/impeccable",
        "markers": ["impeccable"],
        "install": "npx impeccable install",
    },
    "taste": {
        "repo": "Leonxlnx/taste-skill",
        "markers": ["taste-skill", "design-taste-frontend"],
        "install": 'npx skills add https://github.com/Leonxlnx/taste-skill --skill "design-taste-frontend"',
    },
}

SKILL_DIRS = [".claude/skills", ".agents/skills", ".codex/skills", ".agent/skills"]
PLUGIN_DIRS = [".claude/plugins"]
MAX_DEPTH = 7


def skill_folders(base: Path):
    """Yield every folder under base that holds a SKILL.md, without following links out."""
    if not base.is_dir():
        return
    base_depth = len(base.parts)
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git")]
        if len(Path(root).parts) - base_depth >= MAX_DEPTH:
            dirs[:] = []
        if "SKILL.md" in files:
            yield Path(root)


def find(roots: list[Path]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {key: [] for key in PACKS}
    for root in roots:
        for rel in SKILL_DIRS + PLUGIN_DIRS:
            for folder in skill_folders(root / rel):
                for key, pack in PACKS.items():
                    if folder.name in pack["markers"]:
                        found[key].append(str(folder))
    return found


def load_lock(path: Path | None) -> dict:
    if not path:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {s["id"]: s for s in data.get("sources", [])}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", action="append", type=Path,
                    help="folder to search instead of home and the current project (repeatable)")
    ap.add_argument("--lock", type=Path, help="sources.lock.json to print pinned versions from")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    roots = args.root or [Path.home(), Path.cwd()]
    found = find(roots)
    lock = load_lock(args.lock)

    report = []
    for key, pack in PACKS.items():
        entry = {
            "pack": pack["repo"],
            "installed": bool(found[key]),
            "paths": sorted(set(found[key])),
            "install": pack["install"],
        }
        if key in lock:
            entry["pinned"] = {"version": lock[key].get("version"), "commit": lock[key].get("commit")}
        report.append(entry)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for entry in report:
            state = "installed" if entry["installed"] else "missing"
            print(f"{entry['pack']}: {state}")
            for path in entry["paths"][:3]:
                print(f"  {path}")
            if "pinned" in entry:
                print(f"  rulings written against {entry['pinned']['version']} ({entry['pinned']['commit'][:7]})")
            if not entry["installed"]:
                print(f"  install (ask the user first): {entry['install']}")
    return 0 if all(e["installed"] for e in report) else 1


if __name__ == "__main__":
    sys.exit(main())
