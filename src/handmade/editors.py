# Connect handmade to AI editors with one command and repair the setup when an AI skips it.
#
# `handmade init` writes the MCP config for VS Code, Cursor and Claude Code.
# Instruction files are not written up front. They are written only when handmade sees
# that an AI built UI without asking for a brief first (see write_instructions).

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

EDITORS = ("vscode", "cursor", "claude")
ROOT_MARKERS = (".git", ".vscode", ".cursor", ".claude", "package.json", "composer.json", "pyproject.toml",
                "angular.json", "handmade.system.json")
MARKER = "<!-- handmade -->"

INSTRUCTIONS = f"""{MARKER}
## UI work (handmade)

For any UI work, use the handmade MCP tools:

1. Call handmade_design_brief with the user's request before writing any UI code.
   If it answers NEEDS INPUT, ask the user those questions in your own words.
   Then call it again with their replies in `answers`. Never answer the questions yourself.
2. Build exactly what the brief says. Save the design system with save_system_to set to the project folder.
3. Call handmade_check on what you built. Fix every FAIL and check again.
   Do not say the work is done until handmade_check returns PASS.
"""

CURSOR_RULE = f"""---
description: Design-first UI with handmade
alwaysApply: true
---

{INSTRUCTIONS}"""


def mcp_command() -> tuple[str, list[str]]:
    # A one-off `uvx handmade init` runs from uv's cache, which can be cleaned at any time.
    # Point the editor at uvx itself then, so the server is fetched again when needed.
    if "archive-v" in sys.executable.replace("\\", "/") and shutil.which("uvx"):
        return "uvx", ["--from", "handmade", "handmade-mcp"]
    # Otherwise prefer the handmade-mcp that belongs to this Python, so the editor runs this exact install.
    here = Path(sys.executable).parent
    for name in ("handmade-mcp", "handmade-mcp.exe"):
        if (here / name).is_file():
            return str(here / name), []
    found = shutil.which("handmade-mcp")
    if found:
        return str(Path(found).resolve()), []
    return sys.executable, ["-m", "handmade.mcp"]


def project_root(path: str | Path) -> Path:
    start = Path(path).resolve()
    folder = start if start.is_dir() else start.parent
    for candidate in (folder, *folder.parents[:4]):
        if any((candidate / m).exists() for m in ROOT_MARKERS):
            return candidate
    return folder


def detect(root: Path, default: bool = True) -> list[str]:
    # Editors with a footprint in the project. With default=True, an empty result becomes VS Code.
    found = []
    if (root / ".vscode").is_dir() or (root / ".github").is_dir():
        found.append("vscode")
    if (root / ".cursor").is_dir():
        found.append("cursor")
    if (root / ".claude").is_dir() or (root / "CLAUDE.md").is_file() or (root / ".mcp.json").is_file():
        found.append("claude")
    return found or (["vscode"] if default else [])


def _strip_jsonc(text: str) -> str | None:
    # Remove // and /* */ comments and trailing commas outside string literals.
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            start = i
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    i += 1
                    break
                i += 1
            out.append(text[start:i])
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] not in ("\r", "\n"):
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            if end == -1:
                return None
            i = end + 2
        else:
            out.append(ch)
            i += 1
    no_comments = "".join(out)
    # Second pass: drop trailing commas before } or ] outside strings.
    clean: list[str] = []
    i, n = 0, len(no_comments)
    while i < n:
        ch = no_comments[i]
        if ch == '"':
            start = i
            i += 1
            while i < n:
                if no_comments[i] == "\\":
                    i += 2
                    continue
                if no_comments[i] == '"':
                    i += 1
                    break
                i += 1
            clean.append(no_comments[start:i])
        elif ch == ",":
            j = i + 1
            while j < n and no_comments[j] in " \t\r\n":
                j += 1
            if j < n and no_comments[j] in "}]":
                i += 1
                continue
            clean.append(ch)
            i += 1
        else:
            clean.append(ch)
            i += 1
    return "".join(clean)


def _parse_jsonc(text: str) -> dict | None:
    body = text[1:] if text.startswith("\ufeff") else text
    if not body.strip():
        return {}
    cleaned = _strip_jsonc(body)
    if cleaned is None:
        return None
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _read_json(path: Path) -> dict | None:
    # Returns {} for a missing file and None for a file we must not touch (broken JSON/JSONC).
    if not path.is_file():
        return {}
    return _parse_jsonc(path.read_text(encoding="utf-8"))


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _scan_top_level(body: str) -> tuple[int, int, int, str, dict[str, tuple[int, int]], str] | None:
    # Scan a JSONC object body for its braces, last token before }, top-level key value spans and indentation.
    i, n = 0, len(body)
    depth = 0
    open_brace = -1
    close_brace = -1
    last_code_end = -1
    last_code_char = ""
    spans: dict[str, tuple[int, int]] = {}
    first_indent = "  "
    saw_key = False
    pending_key: str | None = None
    expecting_colon = False
    in_value = False
    val_start = -1
    val_end = -1

    while i < n:
        ch = body[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == "/" and i + 1 < n and body[i + 1] == "/":
            i += 2
            while i < n and body[i] not in ("\r", "\n"):
                i += 1
            continue
        if ch == "/" and i + 1 < n and body[i + 1] == "*":
            end = body.find("*/", i + 2)
            if end == -1:
                return None
            i = end + 2
            continue
        if ch == '"':
            start = i
            i += 1
            while i < n:
                if body[i] == "\\":
                    i += 2
                    continue
                if body[i] == '"':
                    i += 1
                    break
                i += 1
            if depth == 1:
                if not in_value and not expecting_colon:
                    try:
                        pending_key = json.loads(body[start:i])
                    except json.JSONDecodeError:
                        pending_key = None
                    expecting_colon = True
                    if not saw_key:
                        saw_key = True
                        line_start = body.rfind("\n", 0, start) + 1
                        prefix = body[line_start:start]
                        if prefix and not prefix.strip():
                            first_indent = prefix
                elif in_value:
                    if val_start == -1:
                        val_start = start
                    val_end = i
                last_code_end = i
                last_code_char = '"'
            continue
        if ch in "{[":
            if depth == 0 and ch == "{":
                open_brace = i
                last_code_end = i + 1
                last_code_char = "{"
            elif depth == 1 and in_value and val_start == -1:
                val_start = i
            depth += 1
            i += 1
            continue
        if ch in "}]":
            depth -= 1
            if depth == 0 and ch == "}":
                if in_value and pending_key is not None and val_start != -1:
                    spans[pending_key] = (val_start, val_end)
                close_brace = i
                break
            if depth == 1 and in_value:
                val_end = i + 1
                last_code_end = i + 1
                last_code_char = ch
            i += 1
            continue
        if depth == 1:
            if ch == ":" and expecting_colon:
                expecting_colon = False
                in_value = True
                val_start = -1
                val_end = -1
            elif ch == "," and in_value:
                if pending_key is not None and val_start != -1:
                    spans[pending_key] = (val_start, val_end)
                pending_key = None
                in_value = False
                val_start = -1
                val_end = -1
            elif in_value:
                if val_start == -1:
                    val_start = i
                val_end = i + 1
            last_code_end = i + 1
            last_code_char = ch
        i += 1
    if open_brace == -1 or close_brace == -1:
        return None
    return open_brace, close_brace, last_code_end, last_code_char, spans, first_indent


def _set_jsonc_key(path: Path, key: str, value: str) -> bool:
    # Insert or update one top-level key in a JSON/JSONC file while keeping comments, BOM and line endings.
    if not path.is_file():
        _write_json(path, {key: value})
        return True
    raw = path.read_bytes().decode("utf-8")
    parsed = _parse_jsonc(raw)
    if parsed is None:
        return False
    if key in parsed and parsed[key] == value:
        return True
    bom = "\ufeff" if raw.startswith("\ufeff") else ""
    body = raw[len(bom):]
    nl = "\r\n" if "\r\n" in body else "\n"
    if not body.strip():
        out = bom + "{" + nl + f'  {json.dumps(key)}: {json.dumps(value)}' + nl + "}" + nl
        path.write_bytes(out.encode("utf-8"))
        return True
    scanned = _scan_top_level(body)
    if scanned is None:
        return False
    open_brace, close_brace, last_code_end, last_code_char, spans, indent = scanned
    encoded_val = json.dumps(value)
    if key in spans:
        start, end = spans[key]
        new_body = body[:start] + encoded_val + body[end:]
    else:
        entry = f"{indent}{json.dumps(key)}: {encoded_val}"
        close_line_start = body.rfind("\n", 0, close_brace) + 1
        close_prefix = body[close_line_start:close_brace]
        close_on_own_line = close_line_start > open_brace and not close_prefix.strip()
        insert_at = close_line_start if close_on_own_line else close_brace
        if last_code_char == "{":
            if close_on_own_line:
                new_body = body[:insert_at] + entry + nl + body[insert_at:]
            else:
                new_body = body[:open_brace + 1] + nl + entry + nl + body[close_brace:]
        elif last_code_char == ",":
            if close_on_own_line:
                new_body = body[:insert_at] + entry + nl + body[insert_at:]
            else:
                new_body = body[:close_brace] + nl + entry + nl + body[close_brace:]
        else:
            with_comma = body[:last_code_end] + "," + body[last_code_end:]
            shifted_insert = insert_at + 1
            if close_on_own_line:
                new_body = with_comma[:shifted_insert] + entry + nl + with_comma[shifted_insert:]
            else:
                new_body = with_comma[:shifted_insert] + nl + entry + nl + with_comma[shifted_insert:]
    result = bom + new_body
    check = _parse_jsonc(result)
    if check is None or check.get(key) != value:
        return False
    path.write_bytes(result.encode("utf-8"))
    return True


def _ensure_gitignore(root: Path) -> str | None:
    # Add .handmade/ to .gitignore so local screenshots and scratch files are not committed.
    target = root / ".gitignore"
    if target.is_file():
        raw = target.read_bytes().decode("utf-8")
        lines = [line.strip() for line in raw.splitlines()]
        if ".handmade/" in lines or ".handmade" in lines:
            return None
        nl = "\r\n" if "\r\n" in raw else "\n"
        sep = "" if (not raw or raw.endswith(("\n", "\r"))) else nl
        target.write_bytes((raw + sep + ".handmade/" + nl).encode("utf-8"))
        return f"updated {target} (added .handmade/)"
    target.write_text(".handmade/\n", encoding="utf-8")
    return f"wrote {target} (added .handmade/)"


def init(path: str | Path = ".", editors: list[str] | None = None) -> list[str]:
    # Write the MCP config for each editor. Keeps every other server and setting. Returns what it did.
    root = Path(path).resolve()
    command, args = mcp_command()
    entry = {"command": command, "args": args} if args else {"command": command}
    done = []
    for editor in editors or detect(root):
        if editor == "vscode":
            target = root / ".vscode" / "mcp.json"
            data = _read_json(target)
            if data is None:
                done.append(f"skipped {target}: it is not valid JSON. Add the handmade server by hand.")
            else:
                data.setdefault("servers", {})["handmade"] = {"type": "stdio", **entry}
                _write_json(target, data)
                done.append(f"wrote {target}")
            settings = root / ".vscode" / "settings.json"
            if not _set_jsonc_key(settings, "chat.mcp.autostart", "newAndOutdated"):
                done.append(f"skipped {settings}: it is not valid JSONC. Add \"chat.mcp.autostart\": \"newAndOutdated\" by hand.")
            else:
                done.append(f"wrote {settings} (the server starts on its own when you chat)")
        elif editor in ("cursor", "claude"):
            target = root / (".cursor/mcp.json" if editor == "cursor" else ".mcp.json")
            data = _read_json(target)
            if data is None:
                done.append(f"skipped {target}: it is not valid JSON. Add the handmade server by hand.")
                continue
            data.setdefault("mcpServers", {})["handmade"] = entry
            _write_json(target, data)
            done.append(f"wrote {target}")
        else:
            raise ValueError(f"unknown editor {editor!r}, use one of: {', '.join(EDITORS)}")
    gi = _ensure_gitignore(root)
    if gi:
        done.append(gi)
    return done


def write_instructions(path: str | Path) -> list[Path]:
    # Called when an AI checked UI without a brief: tell that editor's AI to use handmade from now on.
    # Only editors that already have a footprint in the project get a file. Nothing is created on a guess.
    root = project_root(path)
    written = []
    targets = []
    for editor in detect(root, default=False):
        if editor == "vscode":
            targets.append((root / ".github" / "copilot-instructions.md", INSTRUCTIONS))
        elif editor == "cursor":
            targets.append((root / ".cursor" / "rules" / "handmade.mdc", CURSOR_RULE))
        elif editor == "claude":
            targets.append((root / "CLAUDE.md", INSTRUCTIONS))
    for target, text in targets:
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        if MARKER in current:
            continue  # already there, so the AI ignored it; writing it again would not help
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((current.rstrip() + "\n\n" if current.strip() else "") + text, encoding="utf-8")
        written.append(target)
    return written
