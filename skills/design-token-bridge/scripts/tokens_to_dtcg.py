#!/usr/bin/env python3
"""Turn CSS custom properties into a Design Tokens (DTCG) JSON file and check contrast pairs.

Usage:
  tokens_to_dtcg.py tokens.css [more.css] [-o tokens.json]
  tokens_to_dtcg.py tokens.css --contrast ink:ground --contrast muted:ground:4.5
  tokens_to_dtcg.py tokens.css --theme dark -o tokens.dark.json

Reads `--name: value` declarations in `:root` and `html` blocks, and in theme blocks:
`[data-theme=NAME]`, `.dark`, `.light` and `@media (prefers-color-scheme: ...)`.
A `--contrast fg:bg[:min]` pair names two custom properties (without the dashes);
the default minimum is 4.5. Every theme is checked. Exit 1 if any pair is under its minimum.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

RE_COMMENT = re.compile(r"/\*.*?\*/", re.S)
RE_DECL = re.compile(r"(--[\w-]+)\s*:\s*([^;]+);?")
RE_HEX = re.compile(r"^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$", re.I)
RE_FUNC = re.compile(r"^(rgba?|hsla?|oklch)\(([^)]+)\)$", re.I)
RE_DIM = re.compile(r"^(-?\d*\.?\d+)(px|rem)$")
RE_TIME = re.compile(r"^(-?\d*\.?\d+)(ms|s)$")
RE_BEZIER = re.compile(r"^cubic-bezier\(([^)]+)\)$")
RE_NUM = re.compile(r"^-?\d*\.?\d+$")
RE_VAR = re.compile(r"^var\(\s*(--[\w-]+)\s*\)$")
RE_UNWRAP = re.compile(r":(?:where|is)\(([^()]*)\)")
RE_NOT = re.compile(r":not\([^()]*\)")
RE_THEME = re.compile(r"""\[data-theme\s*=\s*["']?([\w-]+)["']?\s*\]|\.(dark|light)(?![\w-])""")
RE_ROOT = re.compile(r":root|\[data-theme\]|^html(?![\w-])")
RE_SCHEME = re.compile(r"^@media\s+(?:screen\s+and\s+)?\(\s*prefers-color-scheme\s*:\s*(dark|light)\s*\)$", re.I)
DEFAULT = "default"
GENERIC_FAMILIES = {"serif", "sans-serif", "monospace", "system-ui", "ui-sans-serif", "ui-serif", "ui-monospace", "cursive"}


def _blocks(text: str):
    """Yield (open preludes, declarations) for every run of declarations, following nested blocks."""
    stack: list[str] = []
    start = 0
    for brace in re.finditer(r"[{}]", text):
        segment, start = text[start:brace.start()], brace.end()
        if brace.group() == "{":
            declarations, _, prelude = segment.rpartition(";")
            yield tuple(stack), declarations
            stack.append(" ".join(prelude.split()))
        else:
            yield tuple(stack), segment
            if stack:
                stack.pop()


def _scopes(stack: tuple[str, ...]) -> set[tuple[str, bool]]:
    """Return (theme, conditional) for each root-level scope a block applies to."""
    scheme, conditional = "", False
    selectors: list[str] = []
    for prelude in stack:
        if prelude.startswith("@"):
            m = RE_SCHEME.match(prelude)
            if m:
                scheme = f"@media {m.group(1).lower()}"
            elif not prelude.startswith("@layer"):
                conditional = True
            continue
        parts = [part.strip() for part in RE_UNWRAP.sub(r"\1", prelude).split(",")]
        if selectors:  # native nesting: without `&` the inner selector is a descendant
            parts = [p.replace("&", outer) if "&" in p else f"{outer} {p}" for outer in selectors for p in parts]
        selectors = parts

    scopes = set()
    for selector in selectors:
        selector = RE_NOT.sub("", selector)
        names = [a or b for a, b in RE_THEME.findall(selector)]
        rest = RE_THEME.sub("", selector)
        if not names and not RE_ROOT.search(rest):
            continue
        rest = re.sub(r"^body(?![\w-])", "", RE_ROOT.sub("", rest))
        if re.search(r"[\s>+~]", rest):
            continue  # a component inside the root, not the root
        theme = " ".join([*dict.fromkeys(names), *([scheme] if scheme else [])])
        scopes.add((theme or DEFAULT, conditional or bool(rest)))
    return scopes


def parse_layers(texts: list[str]) -> dict[str, dict[str, str]]:
    """Return the full token set of each theme: the default values with the theme's own on top.

    Within a theme the later declaration wins, as in CSS. Values behind another condition
    (a width query, `@supports`, an extra attribute) only fill names the theme does not have.
    """
    own: dict[str, dict[str, str]] = {DEFAULT: {}}
    conditional: list[tuple[str, str, str]] = []
    for text in texts:
        for stack, body in _blocks(RE_COMMENT.sub("", text)):
            declarations = RE_DECL.findall(body)
            if not declarations:
                continue
            for theme, is_conditional in sorted(_scopes(stack)):
                layer = own.setdefault(theme, {})
                for name, value in declarations:
                    if is_conditional:
                        conditional.append((theme, name, value.strip()))
                    else:
                        layer[name] = value.strip()

    layers = {}
    for theme in own:
        merged = dict(own[DEFAULT])
        named, at, scheme = theme.partition("@media ")
        if at:
            merged.update(own.get(at + scheme, {}))
            merged.update(own.get(named.strip(), {}))
        merged.update(own[theme])
        layers[theme] = merged
    for theme, name, value in conditional:
        layers[theme].setdefault(name, value)
    for theme, name, value in conditional:
        if theme == DEFAULT:
            for layer in layers.values():
                layer.setdefault(name, value)
    return layers


def flatten(layers: dict[str, dict[str, str]]) -> dict[str, str]:
    """Return the default values, plus names that only a theme defines."""
    tokens: dict[str, str] = {}
    for layer in layers.values():
        for name, value in layer.items():
            tokens.setdefault(name, value)
    return tokens


def parse_css(text: str) -> dict[str, str]:
    return flatten(parse_layers([text]))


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


def check_themes(pairs: list[str], layers: dict[str, dict[str, str]]) -> tuple[list[dict], list[str]]:
    """Check each pair in every theme. A problem that all themes share is reported once."""
    results, problems = [], []
    for pair in pairs:
        names = ["--" + raw.lstrip("-") for raw in pair.split(":")[:2]]
        themes = [
            theme for theme, tokens in layers.items()
            if theme != DEFAULT or any(name in tokens for name in names)
        ] or [DEFAULT]  # colours that live only in the themes have no default to check
        found = {theme: check_pairs([pair], layers[theme]) for theme in themes}
        for theme, (rows, _) in found.items():
            results += [{**row, "theme": theme} for row in rows]
        for problem in dict.fromkeys(p for _, ps in found.values() for p in ps):
            where = [theme for theme, (_, ps) in found.items() if problem in ps]
            problems.append(problem if len(where) == len(themes) else f"{problem} [{', '.join(where)}]")
    return results, problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("css", nargs="+", type=Path)
    ap.add_argument("-o", "--output", type=Path, help="write the token JSON here instead of stdout")
    ap.add_argument("--contrast", action="append", default=[], metavar="FG:BG[:MIN]")
    ap.add_argument("--theme", help=f"export and check only this theme ({DEFAULT!r} for the values outside any theme)")
    args = ap.parse_args(argv)

    texts = []
    for path in args.css:
        if not path.is_file():
            print(f"not found: {path}", file=sys.stderr)
            return 2
        texts.append(path.read_text(encoding="utf-8", errors="replace"))

    layers = parse_layers(texts)
    if args.theme:
        if args.theme not in layers:
            print(f"no theme {args.theme!r}; found: {', '.join(layers)}", file=sys.stderr)
            return 2
        layers = {args.theme: layers[args.theme]}
    tokens = flatten(layers)
    if len(layers) > 1 and (args.output or not args.contrast):
        others = ", ".join(theme for theme in layers if theme != DEFAULT)
        print(f"exported the {DEFAULT} values; use --theme for: {others}", file=sys.stderr)

    tree, skipped = build(tokens)
    payload = json.dumps(tree, indent=2) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
        print(f"wrote {args.output}: {len(tokens) - len(skipped)} tokens, {len(skipped)} skipped", file=sys.stderr)
    elif not args.contrast:
        sys.stdout.write(payload)
    if skipped:
        print("skipped (no DTCG type): " + ", ".join(skipped), file=sys.stderr)

    results, problems = check_themes(args.contrast, layers)
    for r in results:
        print(f"{'pass' if r['pass'] else 'FAIL'} {r['pair']} {r['ratio']}:1 (min {r['min']:g}:1)" + (f" [{r['theme']}]" if len(layers) > 1 else ""))
    for p in problems:
        print(f"error {p}", file=sys.stderr)
    return 1 if problems or any(not r["pass"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
