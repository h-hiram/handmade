# `handmade init` and the fallback that adds instructions when an AI skips the brief.

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))  # run tests without installing

from handmade.editors import MARKER, init, write_instructions  # noqa: E402
from handmade.mcp import call_tool  # noqa: E402


def project(*folders: str) -> Path:
    root = Path(tempfile.mkdtemp())
    for name in folders:
        (root / name).mkdir(parents=True)
    return root


class InitTests(unittest.TestCase):
    def test_vscode_keeps_other_servers(self):
        root = project(".vscode")
        (root / ".vscode" / "mcp.json").write_text('{"servers": {"other": {"command": "x"}}}', encoding="utf-8")
        init(root, ["vscode"])
        data = json.loads((root / ".vscode" / "mcp.json").read_text(encoding="utf-8"))
        self.assertIn("other", data["servers"])
        self.assertEqual(data["servers"]["handmade"]["type"], "stdio")
        settings = json.loads((root / ".vscode" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["chat.mcp.autostart"], "newAndOutdated")

    def test_settings_with_comments_and_urls_are_preserved(self):
        root = project(".vscode")
        original = (
            '{\n'
            '  // my settings\n'
            '  "api.url": "http://localhost:3000", // keep url intact\n'
            '  /* block comment */\n'
            '  "editor.fontSize": 14\n'
            '}\n'
        )
        (root / ".vscode" / "settings.json").write_text(original, encoding="utf-8")
        done = init(root, ["vscode"])
        updated = (root / ".vscode" / "settings.json").read_text(encoding="utf-8")
        self.assertIn("// my settings", updated)
        self.assertIn("// keep url intact", updated)
        self.assertIn("/* block comment */", updated)
        self.assertIn('"api.url": "http://localhost:3000"', updated)
        self.assertIn('"chat.mcp.autostart": "newAndOutdated"', updated)
        self.assertFalse(any("skipped" in line for line in done))

    def test_settings_with_trailing_comma_bom_and_crlf(self):
        root = project(".vscode")
        original = '\ufeff{\r\n  // keep bom and crlf\r\n  "editor.tabSize": 2,\r\n}\r\n'
        (root / ".vscode" / "settings.json").write_bytes(original.encode("utf-8"))
        init(root, ["vscode"])
        raw = (root / ".vscode" / "settings.json").read_bytes().decode("utf-8")
        self.assertTrue(raw.startswith("\ufeff"))
        self.assertIn("\r\n", raw)
        self.assertNotIn("\n", raw.replace("\r\n", ""))
        self.assertIn("// keep bom and crlf", raw)
        self.assertIn('"chat.mcp.autostart": "newAndOutdated"', raw)

    def test_settings_updates_existing_key_without_losing_comments(self):
        root = project(".vscode")
        original = '{\n  // keep me\n  "chat.mcp.autostart": "none",\n}\n'
        (root / ".vscode" / "settings.json").write_text(original, encoding="utf-8")
        init(root, ["vscode"])
        updated = (root / ".vscode" / "settings.json").read_text(encoding="utf-8")
        self.assertIn("// keep me", updated)
        self.assertIn('"chat.mcp.autostart": "newAndOutdated"', updated)
        self.assertNotIn('"none"', updated)

    def test_broken_settings_jsonc_is_skipped(self):
        root = project(".vscode")
        broken = '{\n  "unclosed": /* oops\n'
        (root / ".vscode" / "settings.json").write_text(broken, encoding="utf-8")
        done = init(root, ["vscode"])
        self.assertEqual((root / ".vscode" / "settings.json").read_text(encoding="utf-8"), broken)
        self.assertTrue(any("skipped" in line for line in done))

    def test_init_adds_handmade_dir_to_gitignore_once(self):
        root = project(".vscode")
        (root / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
        init(root, ["vscode"])
        init(root, ["vscode"])
        lines = (root / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines, ["node_modules/", ".handmade/"])

    def test_cursor_and_claude(self):
        root = project()
        init(root, ["cursor", "claude"])
        self.assertIn("handmade", json.loads((root / ".cursor" / "mcp.json").read_text(encoding="utf-8"))["mcpServers"])
        self.assertIn("handmade", json.loads((root / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"])

    def test_init_writes_no_instruction_files(self):
        root = project(".vscode")
        init(root, ["vscode"])
        self.assertFalse((root / ".github" / "copilot-instructions.md").exists())


class UvxTests(unittest.TestCase):
    def test_one_off_uvx_run_points_the_editor_at_uvx(self):
        from unittest import mock
        import handmade.editors as editors
        with mock.patch.object(editors.sys, "executable", "/home/a/.cache/uv/archive-v0/abc/bin/python"), \
                mock.patch.object(editors.shutil, "which", return_value="/usr/local/bin/uvx"):
            self.assertEqual(editors.mcp_command(), ("uvx", ["--from", "handmade", "handmade-mcp"]))


class FallbackTests(unittest.TestCase):
    def test_instructions_are_written_once(self):
        root = project(".vscode")
        (root / ".github").mkdir()
        (root / ".github" / "copilot-instructions.md").write_text("# Our rules\n", encoding="utf-8")
        self.assertEqual(len(write_instructions(root)), 1)
        text = (root / ".github" / "copilot-instructions.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Our rules"))
        self.assertIn(MARKER, text)
        self.assertEqual(write_instructions(root), [])

    def test_check_without_a_brief_sends_the_ai_back(self):
        root = project(".vscode")
        (root / "index.html").write_text("<h1>Fades and line-ups</h1>", encoding="utf-8")
        text = call_tool("handmade_check", {"path": str(root)})
        self.assertTrue(text.startswith("handmade check: FAIL"))
        self.assertIn("handmade_design_brief", text)
        self.assertTrue((root / ".github" / "copilot-instructions.md").is_file())

    def test_nothing_is_written_when_no_editor_is_present(self):
        root = project()
        (root / "index.html").write_text("<h1>Fades and line-ups</h1>", encoding="utf-8")
        text = call_tool("handmade_check", {"path": str(root)})
        self.assertTrue(text.startswith("handmade check: FAIL"))
        self.assertNotIn("added its instructions", text)
        self.assertEqual(sorted(p.name for p in root.iterdir()), ["index.html"])

    def test_a_folder_without_ui_files_is_not_a_skipped_brief(self):
        root = project(".vscode")
        (root / "notes.md").write_text("# notes\n", encoding="utf-8")
        text = call_tool("handmade_check", {"path": str(root)})
        self.assertTrue(text.startswith("No UI files found"))
        self.assertFalse((root / ".github").exists())

    def test_a_url_without_a_system_asks_for_system_path(self):
        from handmade.mcp import _brief_skipped
        text = _brief_skipped("http://localhost:3000", is_url=True)
        self.assertIn("system_path", text)
        self.assertNotIn("added its instructions", text)


if __name__ == "__main__":
    unittest.main()
