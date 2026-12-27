# Changelog

## Unreleased

## 0.4.0

**Changed (default behavior)**

- **Ask less (hybrid defaults mode):** `handmade prompt` and `handmade_design_brief` no longer run a full interview by default. When the product is known, they build straight away and list unstated `audience` and `goal` under `## Assumptions (not confirmed by the user)` (never as facts, never with digits or currencies), keeping prices, hours, names and stats as marked slots. They ask one question only when the product itself is unknown. Pass `--defaults` / `use_defaults=true` to build immediately, or `--interview` / `interview=true` for the full interview. `handmade check` repeats active assumptions on PASS, and saved assumptions stay separate from confirmed answers in `handmade.system.json`.

**Added**

- **Visual review & screenshots:** `handmade check --render --screenshots` captures viewport-sized desktop (up to 3 tiles) and phone PNGs to `.handmade/screenshots/`. In MCP, `handmade_check` returns PNGs as native `image` content blocks with a written yes/no advice checklist on the first PASS or when `review=true`, and degrades gracefully with an install note when Chrome/Playwright is unavailable.
- **Security guards:** Rendered mode resolves hostnames and allows only loopback addresses by default (with `--allow-remote` for the CLI), confines `file://` URLs to the project folder, and re-checks redirects on top-level navigations without blocking Google Fonts or subresources. MCP `save_system_to` requires `project_path`/`path` and writes only `handmade.system.json` or files inside `.handmade/`.
- **JSONC & Windows support:** `handmade init` preserves comments, trailing commas, BOM and CRLF in `.vscode/settings.json`, adds `.handmade/` to `.gitignore`, and `handmade-mcp` writes LF-only UTF-8 stdout on Windows. Added `.gitattributes` and a Windows/macOS/Linux CI matrix with a live `handmade init` + `handmade-mcp` smoke step.
- Svelte `class:` directive extraction (both `class:name={value}` and shorthand `class:name`) in `src/handmade/extract.py`, with unit tests and a red-team trick fixture `tests/fixtures/tricks/svelte-class-directive`.
- `nonprofit` domain in `src/handmade/brief.py` covering missions, impact metrics and proof, and primary actions.
- `--format md` and `--format markdown` output for `handmade check` with GitHub-flavored markdown tables for pull requests and CI reports.

**Fixed**

- macOS symlink path mismatch in `UrlAndPagesTests` where `/var` vs `/private/var` caused test failure.

## 0.3.2

Bug fixes for 0.3.1. Nothing new to learn, except `--page`.

**Fixed**

- A rendered check of a URL (`handmade check --render http://...`) never loaded the design system, then printed PASS and said everything came from it. It now reads `handmade.system.json` from the folder you run it in, or from `--system`. When no system is checked, the summary says so.
- Words and hex-looking fragments inside `url()` and quoted strings were read as colors. `url(black-logo.png)` added black twice and `url(sprite.svg#bad)` counted as purple, so a passing page failed the check. A font called "Plum" or `transition: color` no longer count either.
- `--mood` was ignored without a word when a saved `handmade.system.json` existed. The saved mood still wins, so every screen matches, but the command now says so and names `--fresh`.
- `handmade check` printed a Python traceback for a missing or broken system file. It now prints one line and exits with 2.
- `handmade fix` and the `handmade_fix_plan` tool generated a new design system even when the project had one saved. They now reuse the saved one, so screens that already pass keep passing.
- The request reader took "tracking sales" as the product in "a dashboard for tracking sales", and "photographer based" in "a photographer based in Mombasa". Tasks after "for" are skipped and "based in" belongs to the place.
- `handmade scan --format json` printed nothing when no UI files were found. It now prints the empty report and still exits with 2.
- A page built exactly to a generated brief could fail its own gate: the system's pale `warning-soft` background and rust `accent-2` tripped the "cream and terracotta" signature tell. Cream now has to be a real share of the page's backgrounds and terracotta the main accent.

**Check several pages at once**

- `handmade check --render http://localhost:3000 --page /pricing --page /signup` opens every page in one browser session. One PASS covers them all and each finding names its page. The same for `handmade scan --render`.
- The MCP tool `handmade_check` takes `pages` for the same thing, and tells the agent to pass `system_path` for a URL.

**MCP**

- `handmade_check` wrote instruction files into any project without a design system, even a folder with no UI files, and created `.github/` when it could not tell which editor was in use. It now writes only for an editor that is already set up in the project, never on a guess, and a folder without UI files gets "No UI files found" instead.
- Every tool has a title and annotations that say whether it only reads or can write files.
- The last two tool parameters without descriptions (`format` and `min_score`) now have them. A test keeps every parameter described.
- `prompts/list` and `resources/list` answer with empty lists instead of "method not found", which some clients logged as an error.

**Release**

- `python scripts/bump_version.py X.Y.Z` sets the version in `pyproject.toml`, `__init__.py`, `server.json` and the changelog in one step. A test fails when they disagree.
- The release workflow refuses a tag that does not match `pyproject.toml`, and moves the `v0` tag after each release, so a workflow can pin `h-hiram/handmade@v0`.

**Docs**

- Version numbers, test counts, the CI example and the claims about what handmade writes to disk were out of date and are now correct. SECURITY.md lists every file handmade can write.

## 0.3.1

**Setup**

- `handmade init` registers the MCP server for VS Code, Cursor or Claude Code in one step. It keeps existing servers and, for VS Code, turns on server autostart.
- If an agent calls `handmade_check` without a brief, the check fails. It tells the agent to get the brief and rebuild. It also adds handmade's instructions to that editor's rules file. Nothing is written up front.

**Photos**

- The brief asks whether the user has their own photos or agrees to free stock photos.
- A new Images section in the brief describes each photo the page needs: subject, place and people.
- Hotlinked stock photos fail the check unless the user agreed to them or they are marked as placeholders. Agreed stock photos need a description in their alt text.

**New checks**

- Browser-default date, time, file and select controls are flagged.
- Images side by side with different heights are flagged in rendered mode.
- A PASS that still has notes now asks the agent to fix them.

**Better questions**

- A "barber shop" is read as a service business, not a retail shop. A "booking page" or "website" is read as a landing page.
- Example answers now fit the trade. A barber is no longer shown a cake order as an example.

**Design**

- Softer corners. Moods that used square corners now use small radii, and the brief asks for them on buttons, inputs, cards and images.

**Docs**

- Install commands now use PyPI: `pipx install handmade` or `pip install handmade`. A PyPI badge was added.
- A uv section covers `uvx`, `uv tool install` and the MCP server through uvx.
- `uvx handmade init` points the editor at uvx instead of a temporary cache path.
- Skill, Cursor rule and AGENTS.md setup commands work without cloning the repo by hand.
- The README no longer says handmade parses syntax trees. It reads source files with pattern matching.

**Project**

- `server.json` and a release step list handmade in the official MCP Registry as `io.github.h-hiram/handmade`.
- The comma style test was removed. The docstring test stays.

## 0.3.0

**Asks instead of guessing**

- `handmade prompt` reads the product and place from the request and asks only what is missing.
- Questions fit the project. A bakery is asked about best sellers and hours, a clinic about privacy, a SACCO about trust.
- Vague answers such as "everyone" or "modern" get one follow-up. If still vague, they are not used.
- Skipped questions are listed in the brief under "Facts still missing". The AI must ask or leave a marked slot.
- The mood is suggested with a reason and Enter accepts it.
- `--fact key=value` gives any fact from the command line. `--fresh` ignores saved answers.
- Answers are saved in `handmade.system.json`, so the next screen reuses them and the same system.
- MCP: `handmade_design_brief` returns the questions first ("NEEDS INPUT"). The AI asks the user in its own words, then calls again with `answers`.
- A page name in the request wins. "Landing page for my bakery shop" is a landing page, not a shop.

**Finished, not plain**

- A craft standard for every screen type: frame, controls, states, charts and tables.
- New tokens: `raised`, `accent-strong`, `accent-soft`, soft status backgrounds, ten tinted greys and five chart colors.
- Two shadow levels and one depth rule per mood.
- The pilot dashboard and form were rebuilt to this standard. Both pass in source and in the browser.

**Project**

- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md` and `ROADMAP.md`.
- Issue templates for bugs, false alarms, missed tells and ideas. A pull request template.
- Dependabot keeps the workflow actions up to date.
- Code comments use `#` instead of docstrings. A test keeps it that way.

**Fixed**

- Radius counting now resolves `var()` and shorthands, so two radii in variables no longer count as five.
- Rendered mode no longer reads transparent borders as black.
- `benchmark/bench.py prompts` no longer overwrites pilot folders that hold built results.

## 0.2.0

**New**

- `handmade check`: one PASS or FAIL. It combines the AI-default score with a whitelist of the design system.
- Request screening. AI-style asks and "ignore the rules" in a request are replaced or refused. Keep a real brand choice with `--allow`.
- Rendered mode (`--render`). Checks the page in headless Chrome, including runtime styles, real contrast and fonts that failed to load.
- `--save-system` writes `handmade.system.json`. Prompts also carry it as JSON.
- MCP tool `handmade_check`. The skill, the Cursor rule and `AGENTS.md` make the AI loop until PASS.
- The default mood now follows the product's words, so a bakery gets "warm".
- Benchmark kit in `benchmark/`.
- `TESTING.md` and `docs/how-it-works.md`.

**Better detection**

- Colors are judged by hue in any format: hex, `rgb()`, `hsl()`, `oklch()`, named colors and shadcn tokens.
- Reads React style objects, styled-components, Vue `:style`, Angular `[ngStyle]`, Tailwind config colors, Tailwind v4 `@theme` and `var()` chains.
- Font names match across variants, such as "Inter Variable".

**Fixed**

- One off-system violet button could pass the gate.
- A generated accent could match the error red.
- Muted text could fail contrast on tinted panels.
- Rendered findings repeated once per viewport.
- Soft gray shadows counted as glows.
- A broken `pyproject.toml` stopped `pip install`.
- Windows: files and console output now use UTF-8.

## 0.1.0

First version: the scanner with 40 tells, `prompt`, `fix`, `profile`, the MCP server, the agent skill and the GitHub Action.
