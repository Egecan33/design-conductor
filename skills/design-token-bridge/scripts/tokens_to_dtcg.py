#!/usr/bin/env python3
"""Turn CSS custom properties into a Design Tokens (DTCG) JSON file and check contrast pairs.

Usage:
  tokens_to_dtcg.py tokens.css [more.css] [-o tokens.json]
  tokens_to_dtcg.py tokens.css --contrast ink:ground --contrast muted:ground:4.5

Reads `--name: value` declarations in `:root`, `html` and `[data-theme=...]` blocks.
A `--contrast fg:bg[:min]` pair names two custom properties (without the dashes);
the default minimum is 4.5. Exit 1 if any pair is under its minimum.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

RE_COMMENT = re.compile(r"/\*.*?\*/", re.S)
RE_BLOCK = re.compile(r"([^{}]+)\{([^{}]*)\}")
RE_DECL = re.compile(r"(--[\w-]+)\s*:\s*([^;]+);?")
RE_HEX = re.compile(r"^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$", re.I)
RE_FUNC = re.compile(r"^(rgba?|hsla?|oklch)\(([^)]+)\)$", re.I)
RE_DIM = re.compile(r"^(-?\d*\.?\d+)(px|rem)$")
RE_TIME = re.compile(r"^(-?\d*\.?\d+)(ms|s)$")
RE_BEZIER = re.compile(r"^cubic-bezier\(([^)]+)\)$")
RE_NUM = re.compile(r"^-?\d*\.?\d+$")
RE_VAR = re.compile(r"^var\(\s*(--[\w-]+)\s*\)$")
ROOT_SELECTOR = re.compile(r":root|^html\b|\[data-theme")
GENERIC_FAMILIES = {"serif", "sans-serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace", "cursive"}


def parse_css(text: str) -> dict[str, str]:
    """Return custom properties from root-level blocks; the first definition of a name wins."""
    tokens: dict[str, str] = {}
    for selector, body in RE_BLOCK.findall(RE_COMMENT.sub("", text)):
        if not ROOT_SELECTOR.search(selector.strip()):
            continue
        for name, value in RE_DECL.findall(body):
            tokens.setdefault(name, value.strip())
    return tokens


def _channel(part: str, scale: float) -> float:
    part = part.strip()
    return float(part[:-1]) / 100 * scale if part.endswith("%") else float(part)


def _split(args: str) -> tuple[list[str], str | None]:
    alpha = None
    if "/" in args:
        args, alpha = args.split("/", 1)
    parts = [p for p in re.split(r"[,\s]+", args.strip()) if p]
    if alpha is None and len(parts) == 4:
        alpha = parts.pop()
    return parts, alpha


def _hsl_to_rgb(h: float, s: float, l: float) -> tuple[float, float, float]:
    def f(n: float) -> float:
        k = (n + h / 30) % 12
        a = s * min(l, 1 - l)
        return l - a * max(-1, min(k - 3, 9 - k, 1))
    return f(0), f(8), f(4)


def _oklch_to_rgb(l: float, c: float, h: float) -> tuple[float, float, float]:
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    l_, m_, s_ = l + 0.3963377774 * a + 0.2158037573 * b, l - 0.1055613458 * a - 0.0638541728 * b, l - 0.0894841775 * a - 1.2914855480 * b
    l3, m3, s3 = l_ ** 3, m_ ** 3, s_ ** 3
    linear = (
        4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3,
        -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3,
        -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3,
    )

    def gamma(x: float) -> float:
        x = min(1.0, max(0.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return tuple(gamma(x) for x in linear)  # type: ignore[return-value]


def parse_color(value: str) -> tuple[float, float, float, float] | None:
    """Return sRGB components in 0..1 plus alpha, or None if the value is not a colour."""
    value = value.strip()
    m = RE_HEX.match(value)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h)
        nums = [int(h[i:i + 2], 16) / 255 for i in range(0, len(h), 2)]
        return nums[0], nums[1], nums[2], nums[3] if len(nums) == 4 else 1.0
    m = RE_FUNC.match(value)
    if not m:
        return None
    try:
        parts, alpha_raw = _split(m.group(2))
        alpha = _channel(alpha_raw, 1) if alpha_raw else 1.0
        kind = m.group(1).lower()
        if len(parts) != 3:
            return None
        if kind.startswith("rgb"):
            r, g, b = (_channel(p, 255) / 255 for p in parts)
        elif kind.startswith("hsl"):
            r, g, b = _hsl_to_rgb(float(parts[0].replace("deg", "")) % 360, _channel(parts[1], 1), _channel(parts[2], 1))
        else:
            r, g, b = _oklch_to_rgb(_channel(parts[0], 1), _channel(parts[1], 0.4), float(parts[2].replace("deg", "")))
    except ValueError:
        return None
    return r, g, b, alpha


def to_hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(min(1, max(0, c)) * 255):02x}" for c in rgb)


def luminance(rgb: tuple[float, float, float]) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: tuple[float, float, float], bg: tuple[float, float, float]) -> float:
    hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def resolve(name: str, tokens: dict[str, str], depth: int = 0) -> str | None:
    value = tokens.get(name)
    while value is not None and depth < 10:
        m = RE_VAR.match(value)
        if not m:
            return value
        value, depth = tokens.get(m.group(1)), depth + 1
    return value


def to_token(value: str, tokens: dict[str, str]) -> dict | None:
    m = RE_VAR.match(value)
    if m:
        target = m.group(1)
        if target in tokens:
            return {"$value": "{" + ".".join(target[2:].split("-")) + "}"}
        return None
    color = parse_color(value)
    if color:
        r, g, b, a = color
        token = {"colorSpace": "srgb", "components": [round(c, 4) for c in (r, g, b)], "hex": to_hex((r, g, b))}
        if a < 1:
            token["alpha"] = round(a, 4)
        return {"$type": "color", "$value": token}
    m = RE_DIM.match(value)
    if m:
        return {"$type": "dimension", "$value": {"value": float(m.group(1)), "unit": m.group(2)}}
    m = RE_TIME.match(value)
    if m:
        return {"$type": "duration", "$value": {"value": float(m.group(1)), "unit": m.group(2)}}
    m = RE_BEZIER.match(value)
    if m:
        try:
            points = [float(p) for p in m.group(1).split(",")]
        except ValueError:
            return None
        return {"$type": "cubicBezier", "$value": points} if len(points) == 4 else None
    if RE_NUM.match(value):
        return {"$type": "number", "$value": float(value)}
    if "," in value or value.strip("\"'").lower() in GENERIC_FAMILIES:
        families = [f.strip().strip("\"'") for f in value.split(",")]
        if all(re.match(r"^[\w .-]+$", f) for f in families):
            return {"$type": "fontFamily", "$value": families if len(families) > 1 else families[0]}
    return None


def build(tokens: dict[str, str]) -> tuple[dict, list[str]]:
    """Nest tokens by the dash-separated segments of their names. Return the tree and skipped names."""
    tree: dict = {}
    skipped: list[str] = []
    for name in sorted(tokens):
        token = to_token(tokens[name], tokens)
        if token is None:
            skipped.append(name)
            continue
        node = tree
        segments = name[2:].split("-")
        for i, segment in enumerate(segments):
            last = i == len(segments) - 1
            child = node.get(segment)
            if last:
                if isinstance(child, dict) and "$value" not in child:
                    child["$root"] = token  # a group already lives here
                else:
                    node[segment] = token
            else:
                if isinstance(child, dict) and "$value" in child:
                    child = {"$root": child}  # a token already lives here; keep it as the group's root
                    node[segment] = child
                elif child is None:
                    child = {}
                    node[segment] = child
                node = child
    _point_aliases_at_tokens(tree, tree)
    return tree, skipped


def _point_aliases_at_tokens(node: dict, tree: dict) -> None:
    """An alias to a name that is both a token and a group must point at the group's `$root`."""
    for key, child in node.items():
        if not isinstance(child, dict):
            continue
        value = child.get("$value")
        if isinstance(value, str) and value.startswith("{"):
            target = tree
            for segment in value[1:-1].split("."):
                target = target.get(segment, {}) if isinstance(target, dict) else {}
            if isinstance(target, dict) and "$value" not in target and "$root" in target:
                child["$value"] = value[:-1] + ".$root}"
        elif "$value" not in child:
            _point_aliases_at_tokens(child, tree)


def check_pairs(pairs: list[str], tokens: dict[str, str]) -> tuple[list[dict], list[str]]:
    results, problems = [], []
    for pair in pairs:
        parts = pair.split(":")
        if len(parts) not in (2, 3):
            problems.append(f"{pair}: expected fg:bg or fg:bg:min")
            continue
        try:
            minimum = float(parts[2]) if len(parts) == 3 else 4.5
        except ValueError:
            problems.append(f"{pair}: minimum is not a number")
            continue
        colors = []
        for raw in parts[:2]:
            value = resolve("--" + raw.lstrip("-"), tokens)
            color = parse_color(value) if value else None
            if color is None:
                problems.append(f"{pair}: --{raw.lstrip('-')} is not a colour token")
            elif color[3] < 1:
                problems.append(f"{pair}: --{raw.lstrip('-')} is translucent; contrast needs opaque colours")
            else:
                colors.append(color[:3])
        if len(colors) == 2:
            ratio = contrast(colors[0], colors[1])
            results.append({"pair": f"{parts[0]}:{parts[1]}", "ratio": round(ratio, 2), "min": minimum, "pass": ratio >= minimum})
    return results, problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("css", nargs="+", type=Path)
    ap.add_argument("-o", "--output", type=Path, help="write the token JSON here instead of stdout")
    ap.add_argument("--contrast", action="append", default=[], metavar="FG:BG[:MIN]")
    args = ap.parse_args(argv)

    tokens: dict[str, str] = {}
    for path in args.css:
        if not path.is_file():
            print(f"not found: {path}", file=sys.stderr)
            return 2
        for name, value in parse_css(path.read_text(encoding="utf-8", errors="replace")).items():
            tokens.setdefault(name, value)

    tree, skipped = build(tokens)
    payload = json.dumps(tree, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
        print(f"wrote {args.output}: {len(tokens) - len(skipped)} tokens, {len(skipped)} skipped", file=sys.stderr)
    elif not args.contrast:
        sys.stdout.write(payload)
    if skipped:
        print("skipped (no DTCG type): " + ", ".join(skipped), file=sys.stderr)

    results, problems = check_pairs(args.contrast, tokens)
    for r in results:
        print(f"{'pass' if r['pass'] else 'FAIL'} {r['pair']} {r['ratio']}:1 (min {r['min']:g}:1)")
    for p in problems:
        print(f"error {p}", file=sys.stderr)
    return 1 if problems or any(not r["pass"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
