# The gate must pass a page built from its system and fail any disguised departure from it.

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # run tests without installing

from handmade.check import run_check  # noqa: E402
from handmade.conform import load_system  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "landing"


class GateTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        shutil.copy(EXAMPLE / "after.html", self.dir / "index.html")
        shutil.copy(EXAMPLE / "handmade.system.json", self.dir / "handmade.system.json")
        self.page = (self.dir / "index.html").read_text(encoding="utf-8")

    def tamper(self, old: str, new: str) -> None:
        self.assertIn(old, self.page)
        (self.dir / "index.html").write_text(self.page.replace(old, new, 1), encoding="utf-8")

    def assert_fails(self, category: str | None = None):
        result = run_check(self.dir)
        self.assertFalse(result.passed, result.text())
        if category:
            self.assertLess(result.conformance.percent(category) if result.conformance else 0, 100, result.text())
        return result

    def test_clean_example_passes(self):
        result = run_check(self.dir)
        self.assertTrue(result.passed, result.text())

    def test_renamed_purple_variable_fails(self):
        self.tamper("--accent: #a43c7d;", "--accent: #7c3aed;")
        self.assert_fails("colors")

    def test_purple_hidden_in_oklch_fails(self):
        self.tamper("--accent: #a43c7d;", "--accent: oklch(0.55 0.25 285);")
        self.assert_fails("colors")

    def test_near_miss_color_fails(self):
        self.tamper("--accent: #a43c7d;", "--accent: #b04a8a;")
        self.assert_fails("colors")

    def test_swapped_font_fails_even_as_a_variant(self):
        self.tamper('font-family: "Alegreya Sans", sans-serif;', 'font-family: "Inter Variable", sans-serif;')
        self.assert_fails("fonts")

    def test_off_scale_font_size_fails(self):
        self.page = self.page.replace("h1 { font-size: 48px;", "h1 { font-size: 64px;")
        (self.dir / "index.html").write_text(self.page.replace(".fine { font-size: 16px;", ".fine { font-size: 15px;")
                                             .replace(".how h2 { font-size: 32px;", ".how h2 { font-size: 36px;"), encoding="utf-8")
        self.assert_fails("font sizes")

    def test_off_system_radius_fails(self):
        self.page = self.page.replace("border-radius: 8px", "border-radius: 20px").replace("border-radius: 12px", "border-radius: 20px")
        (self.dir / "index.html").write_text(self.page, encoding="utf-8")
        self.assert_fails("radii")

    def test_tailwind_palette_class_fails(self):
        self.tamper('<a class="primary"', '<a class="primary bg-violet-600"')
        self.assert_fails("colors")

    def test_one_sneaky_glow_fails(self):
        self.tamper('<a class="primary" href="#signup">', '<a class="primary" style="box-shadow: 0 0 24px #a43c7d" href="#signup">')
        self.assert_fails()

    def test_one_emoji_fails(self):
        self.tamper("Start a free month</a>", "Start a free month 🚀</a>")
        self.assert_fails()

    def test_one_glass_panel_fails(self):
        self.tamper(".ledger { background: var(--on-accent);",
                    ".ledger { backdrop-filter: blur(12px); background: rgba(255,255,255,.4);")
        self.assert_fails()

    def test_missing_system_still_checks_defaults(self):
        (self.dir / "handmade.system.json").unlink()
        result = run_check(self.dir)
        self.assertIsNone(result.conformance)
        self.assertTrue(result.passed)
        self.assertIn("no handmade.system.json found", result.text())

    def test_ai_page_fails_on_everything(self):
        shutil.copy(EXAMPLE / "before.html", self.dir / "index.html")
        result = run_check(self.dir)
        self.assertFalse(result.passed)
        for cat in ("fonts", "colors", "font sizes", "radii", "spacing"):
            self.assertLess(result.conformance.percent(cat), 90, cat)

    def test_system_can_be_read_from_a_prompt_file(self):
        data = load_system(EXAMPLE / "prompt.md")
        saved = json.loads((EXAMPLE / "handmade.system.json").read_text(encoding="utf-8"))
        saved.pop("brief", None)  # the user's answers are saved with the system, but are not part of it
        self.assertEqual(data, saved)


class BuiltFromTheBriefTests(unittest.TestCase):
    # A page built exactly to a generated brief must pass. In 0.3.1 the system's own warning-soft and
    # accent-2 colors tripped the cream-and-terracotta signature tell.
    SAAS = ROOT / "examples" / "saas"

    def test_saas_example_passes(self):
        result = run_check(self.SAAS / "after.html")
        self.assertTrue(result.passed, result.text())
        self.assertNotIn("color.tasteful-default", {f.tell for f in result.report.findings})

    def test_saas_ai_page_fails(self):
        result = run_check(self.SAAS / "before.html")
        self.assertFalse(result.passed)
        self.assertLess(result.report.score, 40)

    def test_a_pale_notice_and_a_rust_second_accent_are_not_the_cream_palette(self):
        from handmade.scan import scan
        folder = Path(tempfile.mkdtemp())
        (folder / "a.css").write_text(
            ":root{--paper:#f6f7f8;--surface:#ebedf0;--accent:#2c6faa;--accent-2:#ad573e;--warning-soft:#fbf4e9}"
            "body{background:var(--paper)} .panel{background:var(--surface)} .card{background:#fefefe}"
            ".notice{background:var(--warning-soft)} .link{color:var(--accent-2)}", encoding="utf-8")
        self.assertNotIn("color.tasteful-default", {f.tell for f in scan(folder).findings})


class NotAColorTests(unittest.TestCase):
    # Words and hex-looking fragments inside url() and quotes are not colors (a 0.3.1 false FAIL).
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        shutil.copy(EXAMPLE / "after.html", self.dir / "index.html")
        shutil.copy(EXAMPLE / "handmade.system.json", self.dir / "handmade.system.json")

    def offenders(self, css: str) -> list[str]:
        (self.dir / "extra.css").write_text(css, encoding="utf-8")
        result = run_check(self.dir)
        return [o.value for o in result.conformance.offenders if o.category == "colors"]

    def test_named_color_inside_url_is_ignored(self):
        self.assertEqual(self.offenders(".logo { background-image: url(/img/black-logo.png); }"), [])

    def test_hex_looking_fragment_inside_url_is_ignored(self):
        self.assertEqual(self.offenders(".icon { background: url(sprite.svg#bad) no-repeat; mask: url(a.svg#cafe); }"), [])

    def test_words_in_quotes_are_ignored(self):
        self.assertEqual(self.offenders('.promo::before { content: "Black Friday"; }'), [])

    def test_font_named_like_a_color_is_not_a_color(self):
        self.assertEqual(self.offenders(".x { font-family: Plum, serif; transition: color 0.2s; }"), [])

    def test_real_colors_next_to_a_url_still_count(self):
        self.assertEqual(self.offenders(".x { background: #7c3aed url(bg.png); }"), ["#7c3aed"])


class UrlAndPagesTests(unittest.TestCase):
    # A URL has no folder, so the working directory stands in for it. Pages need the browser.
    def setUp(self):
        import os
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.old_cwd = os.getcwd()
        os.chdir(self.dir)

    def tearDown(self):
        import os
        os.chdir(self.old_cwd)

    def test_url_check_finds_the_system_in_the_working_directory(self):
        from handmade.check import system_for
        self.assertIsNone(system_for("http://localhost:3000"))
        shutil.copy(EXAMPLE / "handmade.system.json", self.dir / "handmade.system.json")
        self.assertEqual(system_for("http://localhost:3000"), self.dir / "handmade.system.json")
        self.assertEqual(system_for("http://localhost:3000", "x.json"), Path("x.json"))

    def test_pages_need_render(self):
        with self.assertRaises(ValueError):
            run_check(EXAMPLE / "after.html", pages=["/pricing"])

    def test_markdown_format(self):
        shutil.copy(EXAMPLE / "after.html", self.dir / "index.html")
        shutil.copy(EXAMPLE / "handmade.system.json", self.dir / "handmade.system.json")
        result = run_check(self.dir)
        md = result.markdown()
        self.assertIn("## handmade check: PASS", md)
        self.assertIn("**AI defaults:** ok", md)
        self.assertIn("| fonts |", md)
        from handmade.cli import main
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["check", str(self.dir), "--format", "md"]), 0)
        self.assertIn("## handmade check: PASS", out.getvalue())

    def test_summary_never_claims_a_system_that_was_not_checked(self):
        shutil.copy(EXAMPLE / "after.html", self.dir / "index.html")
        text = run_check(self.dir).text()
        self.assertIn("The design system was not checked", text)
        self.assertNotIn("everything comes from the design system", text)

    def test_bad_system_file_is_an_error_not_a_crash(self):
        shutil.copy(EXAMPLE / "after.html", self.dir / "index.html")
        (self.dir / "handmade.system.json").write_text('{"not": "a system"}', encoding="utf-8")
        with self.assertRaises(ValueError):
            run_check(self.dir)
        from handmade.cli import main
        import contextlib, io
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(main(["check", str(self.dir)]), 2)
            self.assertEqual(main(["check", str(self.dir), "--system", "nope.json"]), 2)
        self.assertIn("not a handmade design system", err.getvalue())
        self.assertIn("not found", err.getvalue())


class StockPhotoPermissionTests(unittest.TestCase):
    def project(self, alt: str, photos: str | None) -> Path:
        import tempfile
        from handmade.system import build_system
        folder = Path(tempfile.mkdtemp())
        (folder / "index.html").write_text(f'<img src="https://images.unsplash.com/photo-1?w=800" alt="{alt}">',
                                           encoding="utf-8")
        data = build_system("warm", 7).to_dict()
        if photos:
            data["brief"] = {"answers": {"photos": photos}, "vague": {}, "source": {}}
        (folder / "handmade.system.json").write_text(json.dumps(data), encoding="utf-8")
        return folder

    def tells(self, folder: Path) -> set[str]:
        return {f.tell for f in run_check(folder).report.findings}

    def test_agreed_stock_photo_with_a_description_passes(self):
        self.assertNotIn("copy.stock-photos", self.tells(self.project("A barber fading a client's hair", "stock")))

    def test_agreed_stock_photo_without_a_description_fails(self):
        self.assertIn("copy.stock-photos", self.tells(self.project("Barber", "stock")))

    def test_stock_photo_without_agreement_fails(self):
        self.assertIn("copy.stock-photos", self.tells(self.project("A barber fading a client's hair", None)))


class RegistryMetadataTests(unittest.TestCase):
    # The MCP Registry rejects a publish when these drift apart.
    def test_server_json_matches_the_package(self):
        import re
        root = Path(__file__).resolve().parents[1]
        server = json.loads((root / "server.json").read_text(encoding="utf-8"))
        version = re.search(r'^version = "([^"]+)"', (root / "pyproject.toml").read_text(encoding="utf-8"), re.M).group(1)
        self.assertEqual(server["version"], version)
        self.assertEqual(server["packages"][0]["version"], version)
        self.assertLessEqual(len(server["description"]), 100)
        self.assertIn(f"mcp-name: {server['name']}", (root / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
