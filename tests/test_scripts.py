import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(rel: str):
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lint = load("skills/design-conductor/scripts/rulings_lint.py")
doctor = load("skills/design-conductor/scripts/doctor.py")
dtcg = load("skills/design-token-bridge/scripts/tokens_to_dtcg.py")


def rules(line: str, surface: str = "product", script: bool = False) -> list[str]:
    return [rule for rule, _ in lint.lint_line(line, surface, script)]


class LintLine(unittest.TestCase):
    def test_clean_transition(self):
        self.assertEqual(rules("transition: transform 200ms cubic-bezier(0.23, 1, 0.32, 1);"), [])

    def test_transition_all(self):
        self.assertIn("transition-all", rules("transition: all 0.2s ease;"))

    def test_ease_in_but_not_ease_in_out(self):
        self.assertIn("ease-in", rules("transition: opacity 200ms ease-in;"))
        self.assertNotIn("ease-in", rules("transition: opacity 200ms ease-in-out;"))
        self.assertNotIn("ease-in", rules("--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);"))

    def test_bounce_curve(self):
        self.assertIn("bounce-curve", rules("transition: transform .3s cubic-bezier(0.34, 1.56, 0.64, 1);"))
        self.assertNotIn("bounce-curve", rules("transition: transform .3s cubic-bezier(0.32, 0.72, 0, 1);"))

    def test_duration_ceiling_depends_on_surface(self):
        line = "transition: transform 700ms ease-out;"
        self.assertIn("long-duration", rules(line, "product"))
        self.assertNotIn("long-duration", rules(line, "marketing"))
        self.assertIn("long-duration", rules("animation: rise 1.2s ease-out;", "marketing"))

    def test_infinite_loops_are_not_timed(self):
        self.assertNotIn("long-duration", rules("animation: spin 2s linear infinite;"))

    def test_seconds_and_delay_do_not_confuse(self):
        self.assertEqual(rules("transition: opacity 0.2s ease-out 0.05s;"), [])

    def test_layout_transition(self):
        self.assertIn("layout-transition", rules("transition: height 200ms ease-out;"))
        self.assertNotIn("layout-transition", rules("transition: transform 200ms ease-out;"))
        self.assertNotIn("layout-transition", rules("height: 200px;"))

    def test_scale_zero(self):
        self.assertIn("scale-zero", rules("transform: scale(0);"))
        self.assertNotIn("scale-zero", rules("transform: scale(0.95);"))

    def test_reduced_motion_kill(self):
        self.assertIn("reduced-motion-kill", rules("transition-duration: 0.01ms !important;"))
        self.assertNotIn("reduced-motion-kill", rules("transition-duration: 0.1s;"))

    def test_font_floor_by_surface(self):
        self.assertIn("tiny-text", rules("font-size: 11px;"))
        self.assertNotIn("tiny-text", rules("font-size: 12px;"))
        self.assertIn("tiny-text", rules("font-size: 12px;", "marketing"))

    def test_tracking(self):
        self.assertIn("tight-tracking", rules("letter-spacing: -0.06em;"))
        self.assertNotIn("tight-tracking", rules("letter-spacing: -0.02em;"))

    def test_pure_black(self):
        self.assertIn("pure-black", rules("color: #000;"))
        self.assertNotIn("pure-black", rules("color: #0001;"))
        self.assertNotIn("pure-black", rules("border-color: #000;"))

    def test_zoom_lock(self):
        self.assertIn("zoom-locked", rules('<meta name="viewport" content="width=device-width, user-scalable=no">'))
        self.assertIn("zoom-locked", rules('<meta name="viewport" content="initial-scale=1, maximum-scale=1">'))
        self.assertNotIn("zoom-locked", rules('<meta name="viewport" content="width=device-width, initial-scale=1">'))
        self.assertNotIn("zoom-locked", rules('<meta name="viewport" content="maximum-scale=10">'))

    def test_springs_by_surface(self):
        line = 'transition={{ type: "spring", duration: 0.5, bounce: 0.3 }}'
        self.assertIn("spring", rules(line, "marketing", script=True))
        self.assertEqual(rules(line, "product", script=True), ["bounce-value"])
        self.assertEqual(rules('transition={{ type: "spring", duration: 0.4, bounce: 0 }}', "product", script=True), [])

    def test_script_duration_units(self):
        self.assertIn("long-duration", rules("transition={{ duration: 0.8 }}", script=True))
        self.assertIn("long-duration", rules("withTiming(1, { duration: 900 })", script=True))
        self.assertNotIn("long-duration", rules("withTiming(1, { duration: 300 })", script=True))


class LintFiles(unittest.TestCase):
    def run_lint(self, files: dict[str, str], surface: str = "product"):
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in files.items():
                path = Path(tmp) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            return lint.lint([Path(tmp)], surface)

    def test_missing_reduced_motion_is_reported_once(self):
        found = self.run_lint({"a.css": ".a{transition: opacity 150ms ease-out}\n.b{transition: opacity 150ms ease-out}"})
        self.assertEqual([f["rule"] for f in found], ["no-reduced-motion"])

    def test_reduced_motion_anywhere_satisfies(self):
        found = self.run_lint({
            "a.css": ".a{transition: opacity 150ms ease-out}",
            "b.css": "@media (prefers-reduced-motion: reduce){.a{transition:none}}",
        })
        self.assertEqual(found, [])

    def test_ignore_comment_and_skipped_dirs(self):
        found = self.run_lint({
            "a.css": "@media (prefers-reduced-motion: reduce){}\n.a{transform: scale(0)} /* conductor-ignore: scale-zero */\n.b{transform: scale(0)}",
            "node_modules/x/y.css": ".c{transition: all 1s ease-in}",
        })
        self.assertEqual([(f["rule"], f["line"]) for f in found], [("scale-zero", 3)])

    def test_reduced_motion_kill_is_a_note_on_marketing(self):
        files = {"a.css": "@media (prefers-reduced-motion: reduce){*{transition-duration: .001ms !important}}"}
        self.assertEqual([f["severity"] for f in self.run_lint(files, "product")], ["error"])
        self.assertEqual([f["severity"] for f in self.run_lint(files, "marketing")], ["info"])

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.css"
            path.write_text("@media (prefers-reduced-motion: reduce){}\n.a{color:#000}\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(lint.main([str(path)]), 0)
                path.write_text("@media (prefers-reduced-motion: reduce){}\n.a{transition: all .2s}\n", encoding="utf-8")
                self.assertEqual(lint.main([str(path)]), 0)
                self.assertEqual(lint.main([str(path), "--strict"]), 1)
                path.write_text(".a{transition: opacity .2s ease-in}\n", encoding="utf-8")
                self.assertEqual(lint.main([str(path)]), 1)

    def test_every_rule_names_a_ruling_that_exists(self):
        rulings = (ROOT / "skills/design-conductor/references/rulings.md").read_text(encoding="utf-8")
        for name, (severity, ruling, _) in lint.RULES.items():
            self.assertIn(severity, ("error", "warn", "info"), name)
            self.assertIn(f"| {ruling} |", rulings, name)


class Doctor(unittest.TestCase):
    def test_finds_packs_by_skill_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in (".claude/skills/impeccable", ".claude/plugins/cache/emilkowalski/emil/1.0.0/skills/emil-design-eng"):
                (root / rel).mkdir(parents=True)
                (root / rel / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
            (root / ".claude/skills/taste-skill").mkdir(parents=True)  # no SKILL.md: not installed
            found = doctor.find([root])
            self.assertTrue(found["impeccable"] and found["emil"])
            self.assertEqual(found["taste"], [])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = doctor.main(["--root", str(root), "--json", "--lock", str(ROOT / "sources.lock.json")])
            report = json.loads(out.getvalue())
            self.assertEqual(code, 1)
            self.assertEqual([e["installed"] for e in report], [True, True, False])
            self.assertTrue(all(len(e["pinned"]["commit"]) == 40 for e in report))


class Tokens(unittest.TestCase):
    CSS = """
    /* --color-ghost: #fff; */
    :root {
      --color-ink: #1a1a1a;
      --color-ground: oklch(1 0 0);
      --color-muted: rgb(150 150 150);
      --color-veil: rgb(0 0 0 / 0.5);
      --color-accent: hsl(220 90% 50%);
      --color-link: var(--color-accent);
      --space-4: 16px;
      --duration-press: 120ms;
      --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
      --font-body: "Söhne", system-ui, sans-serif;
      --shadow-card: 0 1px 2px rgb(0 0 0 / 0.1);
      --text: 1rem;
      --text-lg: 1.25rem;
    }
    .card { --color-ink: #ff0000; }
    """

    def setUp(self):
        self.tokens = dtcg.parse_css(self.CSS)
        self.tree, self.skipped = dtcg.build(self.tokens)

    def test_only_root_blocks_and_no_comments(self):
        self.assertEqual(self.tokens["--color-ink"], "#1a1a1a")
        self.assertNotIn("--color-ghost", self.tokens)

    def test_types(self):
        color = self.tree["color"]
        self.assertEqual(color["ink"]["$value"]["hex"], "#1a1a1a")
        self.assertEqual(color["ground"]["$value"]["hex"], "#ffffff")
        self.assertEqual(color["veil"]["$value"]["alpha"], 0.5)
        self.assertEqual(color["accent"]["$value"]["hex"], "#0d59f2")
        self.assertEqual(color["link"]["$value"], "{color.accent}")
        self.assertEqual(self.tree["space"]["4"], {"$type": "dimension", "$value": {"value": 16.0, "unit": "px"}})
        self.assertEqual(self.tree["duration"]["press"]["$value"], {"value": 120.0, "unit": "ms"})
        self.assertEqual(self.tree["ease"]["out"]["$value"], [0.23, 1.0, 0.32, 1.0])
        self.assertEqual(self.tree["font"]["body"]["$value"], ["Söhne", "system-ui", "sans-serif"])
        self.assertEqual(self.skipped, ["--shadow-card"])

    def test_token_and_group_with_one_name(self):
        self.assertEqual(self.tree["text"]["$root"]["$value"]["value"], 1.0)
        self.assertEqual(self.tree["text"]["lg"]["$value"]["value"], 1.25)

    def test_alias_to_a_name_that_is_also_a_group(self):
        tree, _ = dtcg.build({"--p-accent": "#0055ff", "--p-accent-ink": "#ffffff", "--accent": "var(--p-accent)", "--on": "var(--p-accent-ink)"})
        self.assertEqual(tree["accent"]["$value"], "{p.accent.$root}")
        self.assertEqual(tree["on"]["$value"], "{p.accent.ink}")

    def test_contrast_known_values(self):
        self.assertAlmostEqual(dtcg.contrast((0, 0, 0), (1, 1, 1)), 21.0, places=2)
        grey = dtcg.parse_color("#767676")[:3]
        self.assertAlmostEqual(dtcg.contrast(grey, (1, 1, 1)), 4.54, places=2)

    def test_oklch_conversion(self):
        r, g, b, _ = dtcg.parse_color("oklch(0.628 0.2577 29.23)")  # sRGB red
        self.assertAlmostEqual(r, 1.0, places=2)
        self.assertLess(g, 0.03)
        self.assertLess(b, 0.03)

    def test_pairs(self):
        results, problems = dtcg.check_pairs(
            ["color-ink:color-ground:7", "color-muted:color-ground", "color-link:color-ground:3",
             "color-veil:color-ground", "space-4:color-ground", "bad"], self.tokens)
        self.assertEqual([(r["pair"], r["pass"]) for r in results],
                         [("color-ink:color-ground", True), ("color-muted:color-ground", False), ("color-link:color-ground", True)])
        self.assertEqual(len(problems), 3)

    def test_cli_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            css = Path(tmp) / "t.css"
            css.write_text(self.CSS, encoding="utf-8")
            out = Path(tmp) / "t.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(dtcg.main([str(css), "-o", str(out)]), 0)
                self.assertEqual(dtcg.main([str(css), "--contrast", "color-muted:color-ground"]), 1)
            self.assertIn("color", json.loads(out.read_text(encoding="utf-8")))


class Themes(unittest.TestCase):
    def ratios(self, css: str, pair: str = "ink:ground") -> dict[str, bool]:
        results, problems = dtcg.check_themes([pair], dtcg.parse_layers([css]))
        self.assertEqual(problems, [])
        return {r["theme"]: r["pass"] for r in results}

    def run_cli(self, css: str, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.css"
            path.write_text(css, encoding="utf-8")
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = dtcg.main([str(path), *args])
        return code, out.getvalue(), err.getvalue()

    def test_dark_theme_in_the_same_file_is_checked(self):
        for selector in ('[data-theme="dark"]', "[data-theme=dark]", ":root[data-theme='dark']", ".dark", "html.dark", "body.dark", ":where(.dark)"):
            with self.subTest(selector):
                css = ":root{--ink:#111;--ground:#fff}" + selector + "{--ink:#333;--ground:#111}"
                self.assertEqual(self.ratios(css), {"default": True, "dark": False})

    def test_dark_media_block_is_a_theme_wherever_it_sits(self):
        dark = "@media (prefers-color-scheme: dark){:root:not([data-theme=light]){--ink:#eee;--ground:#111}}"
        light = ":root{--ink:#999;--ground:#fff}"
        for css in (dark + light, light + dark):
            self.assertEqual(self.ratios(css), {"default": False, "@media dark": True})

    def test_theme_inherits_what_it_does_not_change(self):
        css = ":root{--p:#111;--ink:var(--p);--ground:#fff}.dark{--ground:#222}.light{--p:#000}"
        self.assertEqual(self.ratios(css), {"default": True, "dark": False, "light": True})

    def test_named_theme_inside_a_dark_media_block(self):
        css = (":root{--ink:#111;--ground:#fff}[data-theme=auto]{--ink:#222}"
               "@media (prefers-color-scheme: dark){[data-theme=auto]{--ground:#111}}")
        self.assertEqual(self.ratios(css), {"default": True, "auto": True, "auto @media dark": False})

    def test_selector_list_and_nesting(self):
        listed = ":root,[data-theme=light]{--ink:#111;--ground:#fff}"
        self.assertEqual(self.ratios(listed), {"default": True, "light": True})
        nested = ":root{--ink:#111;--ground:#fff;&.dark{--ground:#222}@media (prefers-color-scheme:dark){--ground:#333}}"
        self.assertEqual(self.ratios(nested), {"default": True, "dark": False, "@media dark": False})
        layered = "@layer base{:root{--ink:#111;--ground:#fff}.dark{--ground:#222}}"
        self.assertEqual(self.ratios(layered), {"default": True, "dark": False})

    def test_component_scope_inside_a_theme_is_not_the_theme(self):
        css = ":root{--ink:#111;--ground:#fff}[data-theme=dark] .card{--ground:#111}.dark .card{--ground:#111}"
        self.assertEqual(self.ratios(css), {"default": True})

    def test_conditional_values_only_fill_gaps(self):
        css = ("@media (min-width:600px){:root{--ink:#eee;--gap:8px}}:root[data-density=compact]{--ink:#eee}"
               ":root{--ink:#111;--ground:#fff}")
        self.assertEqual(self.ratios(css), {"default": True})
        self.assertEqual(dtcg.parse_css(css)["--gap"], "8px")
        layers = dtcg.parse_layers([css + ".dark{--ink:#eee}"])
        self.assertEqual(layers["dark"]["--gap"], "8px")

    def test_later_declaration_wins_within_a_theme(self):
        self.assertEqual(self.ratios(":root{--ink:#eee;--ink:#111;--ground:#fff}"), {"default": True})

    def test_pair_defined_only_in_themes(self):
        css = ":root{--gap:4px}[data-theme=light]{--ink:#111;--ground:#fff}[data-theme=dark]{--ink:#333;--ground:#111}"
        self.assertEqual(self.ratios(css), {"light": True, "dark": False})

    def test_pair_missing_from_one_theme_is_a_problem(self):
        css = "[data-theme=light]{--ink:#111;--ground:#fff}[data-theme=dark]{--ground:#111}"
        _, problems = dtcg.check_themes(["ink:ground"], dtcg.parse_layers([css]))
        self.assertEqual(problems, ["ink:ground: --ink is not a colour token [dark]"])

    def test_unknown_name_is_reported_once(self):
        css = ":root{--ink:#111}.dark{--ink:#eee}"
        _, problems = dtcg.check_themes(["ink:nope"], dtcg.parse_layers([css]))
        self.assertEqual(problems, ["ink:nope: --nope is not a colour token"])

    def test_cli_names_the_theme_and_fails(self):
        css = ":root{--ink:#111;--ground:#fff}.dark{--ink:#333;--ground:#111}"
        code, out, _ = self.run_cli(css, "--contrast", "ink:ground")
        self.assertEqual(code, 1)
        self.assertEqual([line.split()[0] for line in out.splitlines()], ["pass", "FAIL"])
        self.assertTrue(out.splitlines()[1].endswith("[dark]"))
        self.assertEqual(self.run_cli(css, "--contrast", "ink:ground", "--theme", "default")[0], 0)

    def test_cli_exports_one_theme(self):
        css = ":root{--ink:#111;--gap:4px}.dark{--ink:#eee}"
        _, out, err = self.run_cli(css)
        self.assertEqual(json.loads(out)["ink"]["$value"]["hex"], "#111111")
        self.assertIn("dark", err)
        _, out, _ = self.run_cli(css, "--theme", "dark")
        self.assertEqual(json.loads(out)["ink"]["$value"]["hex"], "#eeeeee")
        self.assertIn("gap", json.loads(out))
        self.assertEqual(self.run_cli(css, "--theme", "sepia")[0], 2)


if __name__ == "__main__":
    unittest.main()
