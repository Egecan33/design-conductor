#!/usr/bin/env python3
"""Check source files against the machine-checkable rulings in references/rulings.md.

Usage: rulings_lint.py PATH [PATH ...] --surface product|marketing [--json] [--strict]
Exit 0: clean (or warnings only). Exit 1: at least one error, or any finding with --strict.
A line containing `conductor-ignore` (optionally `conductor-ignore: RULE`) is skipped.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

EXTS = {".css", ".scss", ".less", ".html", ".htm", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".astro"}
SCRIPT_EXTS = {".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".astro"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "out", "coverage", "vendor", ".impeccable"}

DURATION_CEILING_MS = {"product": 500, "marketing": 800}
FONT_FLOOR_PX = {"product": 12, "marketing": 13}
TRACKING_FLOOR_EM = -0.04
PRODUCT_BOUNCE_MAX = 0.2

RULES = {
    "transition-all": ("warn", "R02", "`transition: all` animates properties you did not choose; list them"),
    "ease-in": ("error", "R04", "`ease-in` delays the moment the user is watching; use ease-out"),
    "bounce-curve": ("warn", "R01", "cubic-bezier overshoots (a control point leaves 0..1)"),
    "spring": ("error", "R01", "springs are not used on a marketing surface"),
    "bounce-value": ("warn", "R01", "bounce above 0.2; bounce is 0 unless a fling carried momentum"),
    "long-duration": ("warn", "R02", "duration above the surface ceiling"),
    "scale-zero": ("warn", "R02", "`scale(0)` pops from nothing; start from 0.9-0.97 with opacity 0"),
    "layout-transition": ("warn", "R02", "transition on a layout property; animate transform or opacity"),
    "reduced-motion-kill": ("error", "R08", "global 0.01ms reduced-motion override removes useful feedback"),
    "no-reduced-motion": ("error", "R08", "motion found but no reduced-motion handling in the scanned files"),
    "tiny-text": ("warn", "R11", "font-size under the surface floor"),
    "tight-tracking": ("warn", "R12", "letter-spacing tighter than -0.04em"),
    "pure-black": ("info", "R14", "pure black; use a near-black ink on large surfaces"),
    "zoom-locked": ("error", "R16", "viewport blocks pinch zoom"),
}

RE_TIME = re.compile(r"(?<![\w.-])(\d*\.?\d+)(ms|s)\b")
RE_BEZIER = re.compile(r"cubic-bezier\(\s*(-?\d*\.?\d+)\s*,\s*(-?\d*\.?\d+)\s*,\s*(-?\d*\.?\d+)\s*,\s*(-?\d*\.?\d+)\s*\)")
RE_CSS_MOTION_PROP = re.compile(r"(?<![\w-])(transition|animation)(-duration|-timing-function|-property)?\s*:")
RE_EASE_IN = re.compile(r"(?<![\w-])ease-in(?![\w-])")
RE_TRANSITION_ALL = re.compile(r"(?<![\w-])transition(-property)?\s*:\s*all\b")
RE_LAYOUT_PROP = re.compile(r"(?<![\w-])(width|height|top|left|right|bottom|margin|padding)(?![\w-])")
RE_TRANSITION_DECL = re.compile(r"(?<![\w-])transition(-property)?\s*:\s*([^;{}]*)")
RE_SCALE_ZERO = re.compile(r"scale\(\s*0(\.0+)?\s*\)")
RE_KILL = re.compile(r"(?<![\d.])0?\.0+1m?s\b")
RE_FONT_SIZE = re.compile(r"font-size\s*:\s*(\d*\.?\d+)px")
RE_TRACKING = re.compile(r"letter-spacing\s*:\s*(-\d*\.?\d+)em")
RE_BLACK = re.compile(r"(?<![\w-])(color|background|background-color)\s*:\s*(#000000|#000|black|rgb\(\s*0\s*,\s*0\s*,\s*0\s*\))(?![\w])", re.I)
RE_ZOOM = re.compile(r"user-scalable\s*=\s*(no|0)\b|maximum-scale\s*=\s*1(\.0+)?(?![\d.])", re.I)
RE_SPRING = re.compile(r"type\s*:\s*[\"']spring[\"']|\bwithSpring\(|\buseSpring\(")
RE_BOUNCE = re.compile(r"\bbounce\s*:\s*(\d*\.?\d+)")
RE_JS_DURATION = re.compile(r"\bduration\s*:\s*(\d*\.?\d+)\b")
RE_HAS_MOTION = re.compile(r"@keyframes|(?<![\w-])(transition|animation)\s*:|\bmotion\.\w+|\bwithTiming\(|\bwithSpring\(")
RE_REDUCED = re.compile(r"prefers-reduced-motion|useReducedMotion|useReducedMotionConfig|ReduceMotion|data-motion|isReduceMotionEnabled")
RE_IGNORE = re.compile(r"conductor-ignore(?:\s*:\s*([\w-]+))?")


def iter_files(paths: list[Path]):
    for path in paths:
        if path.is_file():
            if path.suffix.lower() in EXTS:
                yield path
            continue
        for root, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                if Path(name).suffix.lower() in EXTS and not name.endswith(".min.js") and not name.endswith(".min.css"):
                    yield Path(root) / name


def to_ms(value: str, unit: str) -> float:
    return float(value) * (1000 if unit == "s" else 1)


def lint_line(line: str, surface: str, is_script: bool) -> list[tuple[str, str]]:
    """Return (rule, detail) pairs for one line."""
    hits: list[tuple[str, str]] = []
    css_motion = bool(RE_CSS_MOTION_PROP.search(line))

    if RE_TRANSITION_ALL.search(line):
        hits.append(("transition-all", ""))
    if css_motion and RE_EASE_IN.search(line):
        hits.append(("ease-in", ""))
    for m in RE_BEZIER.finditer(line):
        y1, y2 = float(m.group(2)), float(m.group(4))
        if y1 > 1 or y2 > 1 or y1 < 0 or y2 < 0:
            hits.append(("bounce-curve", m.group(0)))
    if css_motion and "infinite" not in line:
        ceiling = DURATION_CEILING_MS[surface]
        times = [to_ms(v, u) for v, u in RE_TIME.findall(line)]
        if times and max(times) > ceiling:
            hits.append(("long-duration", f"{max(times):g}ms > {ceiling}ms"))
    decl = RE_TRANSITION_DECL.search(line)
    if decl:
        prop = RE_LAYOUT_PROP.search(decl.group(2))
        if prop:
            hits.append(("layout-transition", prop.group(1)))
    if RE_SCALE_ZERO.search(line):
        hits.append(("scale-zero", ""))
    if RE_KILL.search(line) and ("transition" in line or "animation" in line):
        hits.append(("reduced-motion-kill", ""))
    m = RE_FONT_SIZE.search(line)
    if m and 0 < float(m.group(1)) < FONT_FLOOR_PX[surface]:
        hits.append(("tiny-text", f"{m.group(1)}px < {FONT_FLOOR_PX[surface]}px"))
    m = RE_TRACKING.search(line)
    if m and float(m.group(1)) < TRACKING_FLOOR_EM:
        hits.append(("tight-tracking", f"{m.group(1)}em"))
    if RE_BLACK.search(line):
        hits.append(("pure-black", ""))
    if "viewport" in line and RE_ZOOM.search(line):
        hits.append(("zoom-locked", ""))

    if is_script:
        if surface == "marketing" and RE_SPRING.search(line):
            hits.append(("spring", ""))
        m = RE_BOUNCE.search(line)
        if m:
            bounce = float(m.group(1))
            if surface == "marketing" and bounce > 0:
                hits.append(("spring", f"bounce {bounce:g}"))
            elif surface != "marketing" and bounce > PRODUCT_BOUNCE_MAX:
                hits.append(("bounce-value", f"bounce {bounce:g}"))
        if not css_motion and "infinite" not in line.lower() and "repeat" not in line:
            m = RE_JS_DURATION.search(line)
            if m:
                raw = float(m.group(1))
                ms = raw * 1000 if raw < 20 else raw  # motion uses seconds, Reanimated milliseconds
                if ms > DURATION_CEILING_MS[surface]:
                    hits.append(("long-duration", f"{ms:g}ms > {DURATION_CEILING_MS[surface]}ms"))
    return hits


def lint(paths: list[Path], surface: str) -> list[dict]:
    findings: list[dict] = []
    has_motion = False
    has_reduced = False
    first_motion: tuple[str, int] | None = None

    for path in iter_files(paths):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        is_script = path.suffix.lower() in SCRIPT_EXTS
        if RE_REDUCED.search(text):
            has_reduced = True
        for number, line in enumerate(text.splitlines(), 1):
            if len(line) > 2000:
                continue
            if not has_motion and RE_HAS_MOTION.search(line):
                has_motion = True
                first_motion = (str(path), number)
            ignore = RE_IGNORE.search(line)
            if ignore and not ignore.group(1):
                continue
            for rule, detail in lint_line(line, surface, is_script):
                if ignore and ignore.group(1) == rule:
                    continue
                severity, ruling, message = RULES[rule]
                if rule == "reduced-motion-kill" and surface == "marketing":
                    severity = "info"  # taste-skill's kit ships this block and forbids editing it (R08)
                findings.append({
                    "file": str(path), "line": number, "rule": rule, "severity": severity,
                    "ruling": ruling, "message": message + (f" ({detail})" if detail else ""),
                })

    if has_motion and not has_reduced and first_motion:
        severity, ruling, message = RULES["no-reduced-motion"]
        findings.append({"file": first_motion[0], "line": first_motion[1], "rule": "no-reduced-motion",
                         "severity": severity, "ruling": ruling, "message": message})
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", type=Path)
    ap.add_argument("--surface", choices=sorted(DURATION_CEILING_MS), default="product")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="warnings also fail")
    ap.add_argument("--list-rules", action="store_true")
    args = ap.parse_args(argv)

    if args.list_rules:
        for name, (severity, ruling, message) in RULES.items():
            print(f"{name}\t{severity}\t{ruling}\t{message}")
        return 0
    if not args.paths:
        ap.error("give at least one path")
    missing = [str(p) for p in args.paths if not p.exists()]
    if missing:
        print(f"not found: {', '.join(missing)}", file=sys.stderr)
        return 2

    findings = lint(args.paths, args.surface)
    if args.json:
        print(json.dumps({"surface": args.surface, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"{f['file']}:{f['line']} {f['severity']} {f['rule']} [{f['ruling']}] {f['message']}")
        counts = {s: sum(1 for f in findings if f["severity"] == s) for s in ("error", "warn", "info")}
        print(f"{args.surface}: {counts['error']} errors, {counts['warn']} warnings, {counts['info']} notes")

    failing = {"error"} | ({"warn"} if args.strict else set())
    return 1 if any(f["severity"] in failing for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
