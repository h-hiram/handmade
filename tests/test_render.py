# Rendered-page mode. Skipped when Playwright or a Chrome browser is not available.

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # run tests without installing

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "landing"
RUNTIME = ROOT / "tests" / "fixtures" / "runtime"


def _browser_available() -> bool:
    try:
        from handmade.render import collect
        collect(RUNTIME)
        return True
    except Exception:
        return False


AVAILABLE = _browser_available()


class PageListTests(unittest.TestCase):
    # No browser needed: the list of pages to open, and how several pages merge into one result.
    def test_routes_and_urls_resolve_against_the_base(self):
        from handmade.render import page_urls
        urls = page_urls("http://localhost:3000", ["/pricing", "signup", "https://other.test/x", "/pricing", " "])
        self.assertEqual(urls, ["http://localhost:3000", "http://localhost:3000/pricing",
                                "http://localhost:3000/signup", "https://other.test/x"])

    def fake(self, url: str, font: str) -> dict:
        el = {"sel": "p", "tag": "p", "text": "hello world", "role": "", "href": False, "alt": False, "src": "",
              "altText": "", "x": 0, "y": 0, "w": 100, "h": 20, "font": font, "fontOk": True, "fontSize": "16px",
              "fontWeight": "400", "color": "rgb(36, 20, 30)", "bg": "rgba(0, 0, 0, 0)", "bgImage": "none",
              "effBg": "rgb(248, 246, 248)", "clip": "", "fill": "", "shadow": "none", "textShadow": "none",
              "filter": "none", "backdrop": "none", "radius": ["0px"] * 4, "border": "0px rgb(0, 0, 0)",
              "padding": ["0px"] * 4, "gap": "normal normal", "align": "start", "parent": "body",
              "parentIndex": 0, "siblings": 1}
        vp = {"title": "t", "text": "hello world", "vw": 1440, "els": [el]}
        return {"url": url, "desktop": vp, "phone": vp}

    def test_findings_and_conformance_merge_across_pages(self):
        from handmade.conform import load_system
        from handmade.render import render_conformance, render_scan
        pages = [self.fake("http://app/", "Alegreya Sans"), self.fake("http://app/pricing", "Inter")]
        report = render_scan("", data=pages)
        self.assertEqual(report.files, ["http://app/", "http://app/pricing"])
        self.assertEqual({f.file for f in report.findings if f.tell == "type.generic-font"}, {"http://app/pricing"})
        conf = render_conformance("", load_system(EXAMPLE / "handmade.system.json"), data=pages)
        self.assertFalse(conf.passed)
        self.assertEqual([o.value for o in conf.hard_offenders], ["inter"])
        self.assertIn("http://app/pricing", conf.hard_offenders[0].file)


class RenderSecurityTests(unittest.TestCase):
    # No browser needed: URL and file:// guards must block SSRF and out-of-project reads.
    def test_loopback_urls_allowed_and_remote_blocked(self):
        from handmade.render import validate_render_url
        validate_render_url("http://127.0.0.1:3000/")
        validate_render_url("http://[::1]:5173/pricing")
        validate_render_url("http://localhost:8080/")
        for bad in ("http://169.254.169.254/latest/meta-data/", "http://10.0.0.1/",
                    "https://example.com/", "javascript:alert(1)", "data:text/html,<h1>x</h1>"):
            with self.assertRaises(ValueError, msg=bad):
                validate_render_url(bad)
        # CLI --allow-remote allows http/https remote URLs, still rejects non-http schemes.
        validate_render_url("https://example.com/", allow_remote=True)
        with self.assertRaises(ValueError):
            validate_render_url("javascript:alert(1)", allow_remote=True)

    def test_file_url_is_confined_to_project_root_with_symlinks(self):
        import tempfile
        from handmade.render import validate_render_url
        real_root = Path(tempfile.mkdtemp()).resolve()
        (real_root / "index.html").write_text("<h1>Hi</h1>", encoding="utf-8")
        outside = Path(tempfile.mkdtemp()).resolve() / "secret.html"
        outside.write_text("secret", encoding="utf-8")
        link_parent = Path(tempfile.mkdtemp()).resolve()
        sym_root = link_parent / "proj"
        sym_root.symlink_to(real_root)
        # Inside project (even via symlinked root) -> allowed.
        validate_render_url((real_root / "index.html").as_uri(), project_root=sym_root)
        validate_render_url((sym_root / "index.html").as_uri(), project_root=real_root)
        # Outside project (e.g. /etc/hosts or another folder) -> blocked.
        with self.assertRaises(ValueError):
            validate_render_url(outside.as_uri(), project_root=sym_root)
        with self.assertRaises(ValueError):
            validate_render_url("file:///etc/hosts", project_root=sym_root)


class VisualReviewTests(unittest.TestCase):
    # Visual review behavior with a mocked missing browser and mocked PNG tiles (no real Chrome required).
    def test_missing_browser_returns_note_with_install_command_not_exception(self):
        from unittest import mock
        from handmade.check import run_check
        from handmade.render import BrowserUnavailableError, INSTALL_BROWSER_CMD
        import handmade.render as render_mod

        with mock.patch.object(render_mod, "collect_many",
                               side_effect=BrowserUnavailableError(f"No Chrome. Install with: {INSTALL_BROWSER_CMD}")):
            res = run_check(EXAMPLE / "after.html", render=True, screenshots=True)
            self.assertFalse(res.rendered)
            self.assertIn(INSTALL_BROWSER_CMD, res.visual_note)
            self.assertIn("Visual review skipped", res.text())
            self.assertIn(INSTALL_BROWSER_CMD, res.text())
            # Also works cleanly for a localhost URL when no browser is available.
            url_res = run_check("http://127.0.0.1:3000", render=True)
            self.assertFalse(url_res.rendered)
            self.assertIn(INSTALL_BROWSER_CMD, url_res.visual_note)

    def test_mcp_visual_review_image_blocks_first_pass_and_review_flag(self):
        import base64
        import tempfile
        from unittest import mock
        from handmade.mcp import _VISUAL_SENT, call_tool_content
        import handmade.render as render_mod

        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        tmp = Path(tempfile.mkdtemp()).resolve()
        shot_desktop = tmp / ".handmade" / "screenshots" / "page-1-desktop-1.png"
        shot_phone = tmp / ".handmade" / "screenshots" / "page-1-phone.png"
        shot_desktop.parent.mkdir(parents=True, exist_ok=True)
        shot_desktop.write_bytes(png_bytes)
        shot_phone.write_bytes(png_bytes)

        el = {"sel": "p", "tag": "p", "text": "hello world", "role": "", "href": False, "alt": False, "src": "",
              "altText": "", "x": 0, "y": 0, "w": 100, "h": 20, "font": "Alegreya Sans", "fontOk": True,
              "fontSize": "16px", "fontWeight": "400", "color": "rgb(36, 20, 30)", "bg": "rgba(0, 0, 0, 0)",
              "bgImage": "none", "effBg": "rgb(248, 246, 248)", "clip": "", "fill": "", "shadow": "none",
              "textShadow": "none", "filter": "none", "backdrop": "none", "radius": ["0px"] * 4,
              "border": "0px rgb(0, 0, 0)", "padding": ["0px"] * 4, "gap": "normal normal", "align": "start",
              "parent": "body", "parentIndex": 0, "siblings": 1}
        vp = {"title": "t", "text": "hello world", "vw": 1440, "els": [el]}
        fake_data = [{"url": (EXAMPLE / "after.html").as_uri(), "desktop": vp, "phone": vp,
                      "screenshots": [str(shot_desktop), str(shot_phone)]}]

        _VISUAL_SENT.clear()
        with mock.patch.object(render_mod, "collect_many", return_value=fake_data):
            first = call_tool_content("handmade_check", {"path": str(EXAMPLE / "after.html"), "render": True})
            self.assertEqual(first[0]["type"], "text")
            self.assertIn("Visual review (advice, not a gate)", first[0]["text"])
            self.assertIn("yes or no", first[0]["text"])
            self.assertIn("If you cannot view attached images", first[0]["text"])
            self.assertEqual(first[1]["type"], "image")
            self.assertEqual(first[1]["mimeType"], "image/png")
            self.assertTrue(base64.b64decode(first[1]["data"]).startswith(b"\x89PNG\r\n\x1a\n"))
            # Second PASS without review=True does not resend images.
            second = call_tool_content("handmade_check", {"path": str(EXAMPLE / "after.html"), "render": True})
            self.assertEqual(len(second), 1)
            # Explicit review=True sends images again.
            third = call_tool_content("handmade_check", {"path": str(EXAMPLE / "after.html"), "render": True, "review": True})
            self.assertGreaterEqual(len(third), 2)
            self.assertEqual(third[1]["type"], "image")

    @unittest.skipUnless(AVAILABLE, "Playwright with Chrome or Chromium is not available")
    def test_real_browser_mcp_image_block_decodes_to_png(self):
        import base64
        import shutil
        import tempfile
        from handmade.mcp import _VISUAL_SENT, call_tool_content
        tmp = Path(tempfile.mkdtemp()).resolve()
        shutil.copy(EXAMPLE / "after.html", tmp / "index.html")
        shutil.copy(EXAMPLE / "handmade.system.json", tmp / "handmade.system.json")
        _VISUAL_SENT.clear()
        content = call_tool_content("handmade_check", {"path": str(tmp / "index.html"), "render": True, "review": True})
        self.assertGreaterEqual(len(content), 2)
        self.assertEqual(content[1]["type"], "image")
        self.assertEqual(content[1]["mimeType"], "image/png")
        self.assertTrue(base64.b64decode(content[1]["data"]).startswith(b"\x89PNG\r\n\x1a\n"))

    @unittest.skipUnless(AVAILABLE, "Playwright with Chrome or Chromium is not available")
    def test_real_browser_guard_nav_blocks_redirect_to_remote_url(self):
        import tempfile
        from handmade.render import collect

        tmp = Path(tempfile.mkdtemp()).resolve()
        page = tmp / "redirect.html"
        page.write_text(
            '<!doctype html><html><head><meta http-equiv="refresh" content="0;url=https://example.com/"></head>'
            '<body><script>window.location.replace("https://example.com/");</script></body></html>',
            encoding="utf-8",
        )
        with self.assertRaises(ValueError) as ctx:
            collect(page, project_root=tmp)
        self.assertIn("blocked non-local URL", str(ctx.exception))


@unittest.skipUnless(AVAILABLE, "Playwright with Chrome or Chromium is not available")
class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from handmade.render import collect
        cls.runtime = collect(RUNTIME)
        cls.before = collect(EXAMPLE / "before.html")
        cls.after = collect(EXAMPLE / "after.html")

    def tells(self, data, ignore=()):
        from handmade.render import render_scan
        return {f.tell for f in render_scan("", ignore=set(ignore), data=data).findings}

    def test_uneven_images_are_caught(self):
        from handmade.render import collect
        data = collect(ROOT / "tests" / "fixtures" / "uneven")
        self.assertIn("layout.uneven-images", self.tells(data))
        self.assertNotIn("layout.uneven-images", self.tells(self.after))

    def test_runtime_tricks_invisible_to_source_are_caught(self):
        from handmade.scan import scan
        self.assertEqual(scan(RUNTIME).findings, [])
        found = self.tells(self.runtime)
        self.assertTrue({"color.purple-gradient", "color.neon-glow", "type.font-not-loaded"} <= found, found)

    def test_ai_page_renders_its_defaults(self):
        found = self.tells(self.before)
        self.assertTrue({"color.purple-gradient", "type.gradient-text", "deco.glassmorphism", "deco.blur-blob",
                         "layout.centered-hero", "layout.three-cards", "a11y.faint-text", "deco.emoji-icons",
                         "copy.hype"} <= found, found)

    def test_redesigned_page_is_clean(self):
        # Fonts come from Google Fonts; a sandbox without network cannot load them.
        self.assertEqual(self.tells(self.after, ignore=("type.font-not-loaded",)), set())

    def test_several_pages_in_one_browser_session(self):
        from handmade.check import run_check
        result = run_check(EXAMPLE / "after.html", system_path=EXAMPLE / "handmade.system.json", render=True,
                           pages=["before.html"], ignore={"type.font-not-loaded"})
        self.assertEqual(len(result.pages), 2)
        self.assertFalse(result.passed)  # the AI page is one of the two, so the whole app fails
        self.assertIn("Checked 2 pages", result.text())
        self.assertTrue(any(f.file.endswith("before.html") for f in result.report.findings))
        self.assertFalse(any(f.file.endswith("after.html") for f in result.report.findings))

    def test_rendered_conformance(self):
        from handmade.conform import load_system
        from handmade.render import render_conformance
        system = load_system(EXAMPLE / "handmade.system.json")
        self.assertTrue(render_conformance("", system, data=self.after).passed)
        before = render_conformance("", system, data=self.before)
        self.assertFalse(before.passed)
        self.assertTrue(before.hard_offenders)


if __name__ == "__main__":
    unittest.main()
