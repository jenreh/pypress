# pypress — refined implementation prompt

## Context
`/Users/jens/Workspace/projekte/pypress` was just generated from the Copier template `gh:jenreh/project-kit-template` (python, `include_docs: true`). It holds only scaffolding: `pypress/__init__.py` (`__version__ = "1.0.0"`), `tests/test_smoke.py`, `docs/index.md`, `pyproject.toml`, `AGENTS.md`/`CLAUDE.md`, `Taskfile.dist.yml` + `taskfiles/Taskfile.qa.yml`, CI in `.github/workflows/01_ci.yml`. Git is initialised on `main` with no commits.

The goal is a small Python CLI that serves a folder of Markdown files as a documentation site in the browser, with **no build step**: the `.md` files are never converted to `.html` on disk. The look is inspired by the VitePress site of `runic` (top bar, left page nav, right "On this page" nav), but must be our own design, not a copy. Test targets:
- `docs/` in this repo (dogfooding: `pypress docs` must work in the project itself).
- `/Users/jens/Workspace/projekte/runic/docs`: a real VitePress folder (root `index.md` with big frontmatter, `installation.md`, subdirs `ogm/`, `migration/`, `rag/`, `::: danger` containers, plus `node_modules/`, `.vitepress/`, `public/` that must be ignored).

Decisions already made by the user:
- Markdown is rendered **in the browser** by a bundled JS renderer. Python only scans, indexes, and serves.
- **All assets vendored** in the package (JS, CSS, fonts). Works offline. No CDN.
- v1 includes **live reload**, **search (⌘K / Ctrl+K)** and **VitePress compatibility** (frontmatter, `:::` containers). No static export.
- The index lives at **`<docs>/pypress.json`**, visible and hand-editable; updates keep the user's edits.

## Task
Build `pypress` in the existing project. `pypress docs` scans `docs/` for Markdown files, creates or updates `docs/pypress.json`, starts a local web server, and opens the browser at the home page (`docs/index.md`). Every page uses one layout template shipped inside the package: top nav bar with the subdirectories, left sidebar with the pages of the selected subdirectory, centre content, right table of contents from the page headings. Light and dark mode, clean dimmed colours, modern readable design for developers.

## Project rules to follow (from `AGENTS.md` / `CLAUDE.md`, do not restate them in code)
- Python 3.14, `uv`, line length 88, type annotations on all functions, files ≤ 1000 lines.
- `logging` only: `logger.debug` default, `logger.info` for startup/URL, no `print`, no f-strings in logger calls.
- **No hexagonal layering here.** The template's `AGENTS.md` asks for it, but the user decided it is overkill for this tool. Use a flat KISS module layout (§1) and update `AGENTS.md` §2, §5 and §6 so they no longer demand hexagonal layers.
- **Clean Code Developer principles** (load the `python-clean-code` and `python-coding` skills before coding): SRP and separation of concerns per module, single level of abstraction per function, small pure functions for all parsing, merging and slug logic (no I/O inside them), I/O only at the edges (`scanner`, `index_file`, `server`, `watcher`, `cli`), dependency direction one way (`cli → server → index → markdown/models`), Tell Don't Ask, information hiding (private helpers with `_`), YAGNI: no Protocols, base classes, registries or config objects unless two real users exist. Prefer functions and frozen dataclasses/pydantic models over classes with state.
- Tests first; `task test` (pytest --cov, `fail_under = 80`), `task lint`, `task format`, `task typecheck` must pass. pytest-asyncio is in `auto` mode.
- Add dependencies only with `uv add`, remove with `uv remove`.
- Conventional Commits. Do not commit unless asked.
- Finish with the `code-review` skill and the DoD checklist in `AGENTS.md` §9 (README updated, `AGENTS.md` §6 architecture tree filled in).

## Requirements

### 0. Project setup
1. Dependencies: `uv remove fastmcp aiosqlite pydantic-settings` (template leftovers, unused). Keep `typer`, `rich`, `pydantic`. `uv add starlette uvicorn jinja2 watchfiles pyyaml sse-starlette`. `uv add --dev httpx` for Starlette's `TestClient`.
2. `pyproject.toml`: set `description`, set `[project.scripts] pypress = "pypress.cli:app"`, delete the commented `pypress-mcp` line, add `keywords`. Make sure hatch ships the non-Python files (`pypress/templates/**`, `pypress/static/**`) in the wheel.
3. Replace `tests/test_smoke.py` with real tests once they exist.

### 1. Package layout (flat, KISS)
```
pypress/
  __init__.py        # __version__
  models.py          # pydantic models: Heading, Page, Section, SiteIndex (+ to/from JSON)
  markdown.py        # pure: split frontmatter, title, h2/h3 headings (skips fenced code), slugify
  index.py           # pure: build SiteIndex from scanned pages, merge with stored index
  scanner.py         # I/O: walk docs dir with ignore rules, read files, safe_path() traversal guard
  index_file.py      # I/O: load/save docs/pypress.json (atomic, stable format), sync() = scan+build+merge+save
  server.py          # Starlette app factory: routes, lifespan, SSE broadcast
  watcher.py         # watchfiles.awatch + debounce → calls sync() and broadcasts
  cli.py             # Typer app: argument handling, wiring, uvicorn start
  templates/layout.html.j2
  static/{css,js,vendor,fonts}/
```
About 8 small modules, each one job. The split between pure modules (`markdown`, `index`) and I/O modules is the only "architecture"; it keeps logic testable without fakes or Protocols. If a module grows past ~300 lines, split it by responsibility, not by layer.

### 2. CLI (`pypress/cli.py`, Typer + rich)
1. `pypress DOCS_DIR` (positional, default `.`) serves the folder. Options: `--host` (default `127.0.0.1`), `--port` (default `8000`; if busy, try the next free port and log it), `--open/--no-open` (default open browser), `--watch/--no-watch` (default watch), `--index-only` (sync `pypress.json` and exit), `--version`, `--log-level`.
2. Clear error and non-zero exit if the dir does not exist or has no `.md` files. Warn (do not fail) if `index.md` is missing; the home page then shows a generated overview of sections.
3. On start log one line with the URL (rich is fine for the console handler).

### 3. Scanner and index (`markdown.py`, `index.py`, `scanner.py`, `index_file.py`)
1. Walk recursively for `*.md`. Skip hidden dirs/files, `node_modules`, `.vitepress`, `public`, `_*`-prefixed dirs, and symlinks that resolve outside the root.
2. Per page: relative path, URL (`ogm/concepts.md` → `/ogm/concepts`, `x/index.md` → `/x/`), title (frontmatter `title` → first `# H1` → filename in title case), h2–h3 headings with text and id, `order` from frontmatter if present. Ignore headings inside fenced code. Tolerate broken frontmatter (log a warning, treat as no frontmatter).
3. Sections = root-level pages plus first-level subdirectories. Deeper subdirectories become groups inside their section's sidebar.
4. `pypress.json` schema (document it in `docs/` and README):
   ```json
   {
     "version": 1,
     "title": "Site title",
     "nav": [
       {"type": "page", "path": "installation.md", "title": "Installation", "order": 10, "hidden": false},
       {"type": "section", "dir": "ogm", "title": "OGM", "order": 20, "hidden": false,
        "pages": [{"path": "ogm/quickstart.md", "title": "Quickstart", "order": 10, "hidden": false,
                   "headings": [{"level": 2, "text": "Install", "id": "install"}]}]}
     ]
   }
   ```
   Site title default: H1 of root `index.md`, else the folder name.
5. **Merge rules** (`index.py`, pure function `merge(fresh, stored) -> SiteIndex`, heavily unit-tested): user-owned keys (`title` of site/section/page, `order`, `hidden`) survive for entries that still exist. Generated keys (`headings`) are always refreshed. New files are appended with the next order step (10, 20, …). Deleted files are removed. Default order: `index.md` first, then alphabetical; frontmatter `order` wins for new entries.
6. `index_file.py`: write only if content changed; atomic write (temp file + `os.replace`); stable key order, 2-space indent, trailing newline, so diffs stay clean. Never index `pypress.json` itself.
7. **Slug rule** (identical in Python and JS): lowercase; strip inline markdown and HTML tags; drop characters that are not unicode word chars, spaces or `-`; spaces → `-`; collapse repeated `-`; trim `-`; duplicates get `-1`, `-2`. Keep the cases in `tests/fixtures/slugs.json`; the Python tests use it, and `static/js/slug.js` carries a comment pointing to it.

### 4. Web server (`pypress/server.py`, Starlette + uvicorn)
1. `GET /<page-url>` → render `layout.html.j2` (Jinja2) with nav data from the index and embed the **raw** Markdown in `<script type="text/markdown" id="pp-source">` (escape `</script` safely). No Markdown→HTML in Python. Unknown URL → 404 page in the same layout. `/ogm/concepts.md` redirects to `/ogm/concepts`.
2. `GET /_pypress/index.json` → current index (for search and client nav).
3. `GET /_pypress/static/...` → packaged CSS/JS/fonts (`importlib.resources`), with cache headers.
4. Any other existing non-Markdown file under `DOCS_DIR` (images, diagrams) is served as-is, so relative image links work. `/foo.png` falls back to `DOCS_DIR/public/foo.png` (VitePress convention).
5. Path traversal safe via `scanner.safe_path()`: resolve and check every path is under `DOCS_DIR`; return 404 otherwise, including encoded `..`.
6. `GET /_pypress/events` → SSE stream (sse-starlette) for live reload.
7. Lifespan: initial `index_file.sync()`, then (if `--watch`) start `watcher.watch()` as a background task; cancel it on shutdown.

### 5. Live reload
1. `watcher.py`: `watchfiles.awatch` on `DOCS_DIR`, filter to `.md` and asset files, ignore `pypress.json` (our own writes), debounce ~200 ms.
2. On change: run `index_file.sync()`, then broadcast `{"type": "reload", "path": "...", "navChanged": bool}` to all SSE clients.
3. Client: if the changed path is the current page and nav did not change, re-fetch the page source and re-render in place, keeping scroll position; otherwise reload the page. Reconnect automatically when the server restarts.

### 6. Template and client (`pypress/templates`, `pypress/static`)
1. One layout template. Top bar: site title (left), search button with `⌘K` hint, section links (active one highlighted; a section links to its `index.md` or first page), theme toggle. Left sidebar: pages and groups of the active section, current page highlighted; for root-level pages show the root pages list. Right: "On this page" TOC from h2/h3 with scroll-spy. Content width ~72ch.
2. Responsive: below ~1100px hide the right TOC; below ~768px the left sidebar becomes a drawer opened by a hamburger button.
3. Renderer `static/js/app.js`: `markdown-it` (`html: true`, `linkify`, `typographer`) + `markdown-it-container` for `tip`, `info`, `warning`, `danger`, `details` (optional custom title). Highlighting with `highlight.js`; code blocks get line numbers and a copy button, as in the screenshot. Strip YAML frontmatter before rendering. Rewrite relative `.md` links to page URLs (`./drivers.md#x` → `/ogm/drivers#x`). Heading ids via `slug.js`, plus a hover `#` anchor. Mermaid is out of scope: show ` ```mermaid ` blocks as plain code.
4. Search `static/js/search.js`: ⌘K / Ctrl+K opens a modal; simple scored match over page titles and headings from `/_pypress/index.json` (no extra library); arrow keys + Enter navigate; Esc closes; focus is trapped in the modal.
5. Theme: follows `prefers-color-scheme` by default; the toggle stores the choice in `localStorage`; an inline `<head>` script sets the theme class before paint (no flash). highlight.js light and dark themes switch with the same class.
6. Design: before writing CSS, load the `frontend-design` skill (or `jenreh-design:frontend-design`). All colours as CSS custom properties, one set for light, one for dark. Dimmed, low-saturation palette: off-white / soft slate backgrounds in light, deep slate (not pure black) in dark, one muted accent (desaturated teal or indigo) for links and active states, 1px subtle borders, no heavy shadows. Body font Inter, code font JetBrains Mono (both vendored, OFL). Body ~16px, line-height ~1.7. Visible focus states, WCAG AA contrast in both themes, `prefers-reduced-motion` respected.
7. Vendored files in `static/vendor/` with exact versions and licences in `static/vendor/VENDOR.md`. Add `scripts/update_vendor.py` (dev-only) that downloads the pinned versions; ruff per-file ignores for `scripts/*.py` already exist.

### 7. Docs and README
1. Rewrite `docs/index.md` and add a few pages (`docs/usage/cli.md`, `docs/usage/index-file.md`, `docs/design/architecture.md`) so the project's own docs are the demo site.
2. Update `README.md` (keep the version badge line used by bump-my-version) with install, usage, `pypress.json` format.
3. Add a `serve-docs` task to `Taskfile.dist.yml` (`uv run pypress docs`).
4. Fill in the `pypress/` tree in `AGENTS.md` §6.

## Deliverables
- Package code as in §1, templates and static assets as in §6.
- `scripts/update_vendor.py`, `pypress/static/vendor/VENDOR.md`.
- Tests, one file per module, flat in `tests/`: `test_markdown.py` (frontmatter, titles, headings, slugs from `fixtures/slugs.json`), `test_index.py` (build + merge rules, pure, no file system), `test_scanner.py` (ignore rules, `safe_path`, using `tmp_path`), `test_index_file.py` (atomic write, byte-identical re-run, user edits kept), `test_watcher.py`, `test_server.py` (TestClient: pages, 404, redirects, assets, traversal, index.json, frontmatter not leaking into HTML shell), `test_cli.py` (Typer `CliRunner`: `--index-only`, errors, `--version`). No mocks where `tmp_path` works.
- Fixtures: `tests/fixtures/docs/` (index.md, installation.md, `guide/{index,quickstart}.md` with frontmatter, `:::` blocks, code with `#` lines, nested `guide/advanced/x.md`, an image, a `node_modules/` dir to be skipped) and `tests/fixtures/slugs.json`.
- Updated `pyproject.toml`, `uv.lock`, `README.md`, `docs/`, `Taskfile.dist.yml`, `AGENTS.md` §6.

## Success criteria
1. `task test` green with coverage ≥ 80 %; `task lint` and `task typecheck` clean; CI steps (`uv sync --locked`, `ruff check`, `ruff format --check`, `pytest`) would pass.
2. `uv run pypress tests/fixtures/docs --index-only` writes `pypress.json`. Hand-editing a page `title`/`order` and running again keeps the edit; deleting a file removes its entry; running twice without changes leaves the file byte-identical.
3. `uv run pypress docs` serves this repo's docs at `http://127.0.0.1:8000/` with `index.md` as home.
4. `uv run pypress /Users/jens/Workspace/projekte/runic/docs`: top bar shows Installation, Migration, OGM, RAG (not `node_modules`, `.vitepress`, `public`, `diagrams` unless it holds `.md`); `/ogm/concepts` shows the OGM sidebar, the rendered page and the "On this page" TOC; the `::: danger` box in `ogm/async.md` renders as a styled callout; code blocks have highlighting, line numbers and a copy button; the home page shows no raw frontmatter.
5. Editing a `.md` file while the server runs updates the open page within ~1 s without manual refresh.
6. ⌘K finds "Query Builder" and jumps to it. Theme toggle works, survives reload, no flash.
7. Visual check in the browser in both themes at desktop and mobile widths (screenshots); no console errors; no requests to external hosts.
8. `curl --path-as-is http://127.0.0.1:8000/../../etc/passwd` and `%2e%2e` variants return 404.

## Out of scope
- Static site export / build command, any writing of HTML files.
- Server-side Markdown rendering.
- Mermaid, Vue components in Markdown, VitePress `layout: home` hero rendering (render as a normal page, frontmatter stripped).
- Versioning, i18n, auth, deployment, plugin or theme system.
- Full-text body search (titles and headings only in v1).
- MCP server (the template's `pypress-mcp` entry is removed).
