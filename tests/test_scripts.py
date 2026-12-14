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


if __name__ == "__main__":
    unittest.main()
