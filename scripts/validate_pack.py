#!/usr/bin/env python3
"""Check the pack is internally consistent: frontmatter, links, word budgets, lock file, README numbers."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_WORD_LIMIT = 900
ROUTER_WORD_LIMIT = 500
RE_LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
RE_RULING = re.compile(r"^\| (R\d{2}) \|", re.M)


def frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        return {}
    block = text.split("---\n", 2)[1]
    return {k.strip(): v.strip() for k, v in (line.split(":", 1) for line in block.splitlines() if ":" in line)}


def numbers() -> dict[str, int]:
    sys.path.insert(0, str(ROOT / "skills/design-conductor/scripts"))
    import rulings_lint  # noqa: E402
    rulings = (ROOT / "skills/design-conductor/references/rulings.md").read_text(encoding="utf-8")
    return {
        "skills": len(list((ROOT / "skills").glob("*/SKILL.md"))),
        "rulings": len(RE_RULING.findall(rulings)),
        "lint rules": len(rulings_lint.RULES),
    }


def main() -> int:
    errors: list[str] = []
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))

    for path in skills:
        text = path.read_text(encoding="utf-8")
        meta = frontmatter(text)
        name = path.parent.name
        if meta.get("name") != name:
            errors.append(f"{name}: frontmatter name is {meta.get('name')!r}")
        desc = meta.get("description", "")
        if not desc.startswith("Use when"):
            errors.append(f"{name}: description must start with 'Use when'")
        if len(desc) > 1024:
            errors.append(f"{name}: description is {len(desc)} characters")
        words = len(text.split("---\n", 2)[-1].split())
        limit = ROUTER_WORD_LIMIT if name == "design-conductor" else SKILL_WORD_LIMIT
        if words > limit:
            errors.append(f"{name}: body is {words} words, limit {limit}")

    for path in [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("skills/**/*.md")]:
        for target in RE_LINK.findall(path.read_text(encoding="utf-8")):
            if "://" in target or target.startswith("mailto:"):
                continue
            if not (path.parent / target).exists():
                errors.append(f"{path.relative_to(ROOT)}: broken link {target}")

    rulings = RE_RULING.findall((ROOT / "skills/design-conductor/references/rulings.md").read_text(encoding="utf-8"))
    expected = [f"R{i:02d}" for i in range(1, len(rulings) + 1)]
    if rulings != expected:
        errors.append(f"rulings are not numbered in order: {rulings}")

    lock = json.loads((ROOT / "sources.lock.json").read_text(encoding="utf-8"))
    for source in lock["sources"]:
        if not re.fullmatch(r"[0-9a-f]{40}", source.get("commit", "")):
            errors.append(f"lock: {source.get('id')} has no full commit")
        if not source.get("license"):
            errors.append(f"lock: {source.get('id')} has no license")
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for source in lock["sources"]:
        if source["repo"] not in notices:
            errors.append(f"notices: {source['repo']} is not credited")

    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    listed = sorted(Path(s).name for plugin in market["plugins"] for s in plugin["skills"])
    if listed != [p.parent.name for p in skills]:
        errors.append(f"marketplace lists {listed}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for label, count in numbers().items():
        if not re.search(rf"\b{count} {label}\b", readme):
            errors.append(f"README does not say '{count} {label}'")

    for error in errors:
        print(f"FAIL {error}")
    if not errors:
        print("ok: " + ", ".join(f"{count} {label}" for label, count in numbers().items()))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
