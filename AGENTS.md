# pypress

Serve a folder of Markdown files as a documentation site, no build step.

## Before you write code

- Never guess. If you are unsure about a library, API, tool or behavior, read
  the docs first (Context7 or a matching skill), because training data can be
  out of date. If you still can't confirm it, say so.
- Before you write, change or review Python, load the `python-coding` and
  `python-clean-code` skills. They hold this project's style and design rules.

## Commands

- `task test`: pytest, coverage must stay at 80% or more.
- `task lint`: ruff (rewrites files) and ty.
- `task serve-docs`: serve `docs/` with pypress and live reload.
- `task build-docs`: write `docs/` as a static site to `site/`.
- `task vendor`: download the pinned browser assets into `pypress/static`.
- Add dependencies with `uv add`, so uv.lock stays in step.

## Things the code doesn't tell you

- Branch names follow BRANCHING.md, because GitHub rejects others.
- Skills that belong to this project live in `.agents/skills/`.
- Log with `logging`, never `print`, and pass values as arguments instead of
  using f-strings. Use `debug` by default, `info` for important events,
  `warning` and `error` only for problems.
- Keep files at 1000 lines or less.

## Architecture

- Modules are flat, with one job each. Parsing, merging and slug logic stay in
  pure modules (`markdown`, `index`, `nav`, `theme`, `seo`) that do no I/O.
- Dependencies go one way:
  `cli → server|build → index_file → index → markdown → models`. `server` and
  `build` share `render`.
- Add a Protocol, base class, registry or config object only when two real users
  exist.
- Markdown is rendered only in the browser. Python writes layout shells, never
  Markdown rendered to HTML.
- The slug rule lives twice, in `markdown.py` and `static/js/slug.js`.
  `tests/fixtures/slugs.json` keeps them identical.
- `layout.html.j2` uses the class names and `data-v-vp-*` scope ids of the
  vendored theme (`static/vendor/theme/theme.css`, built by
  `scripts/build_theme.mjs`). Change markup and CSS together. Colors live in
  `static/css/pypress.css`.
- `pypress.json` belongs to the user. pypress creates it once when it is missing.
  After that it only removes nav and sidebar links to missing pages at start, and
  while serving it hides them without writing the file.
- `.pypress/index.json` is a generated cache of the page index.

## Security

- No credentials or default passwords in code.
- Don't log secret values.
- Bind ports to 127.0.0.1 unless a deployment needs more.
- In workflows, pass GitHub event data to `run:` through `env:`, to prevent
  script injection.
- Pin actions by SHA, images by version and hooks by frozen SHA.
- Go through the checklist in SECURITY.md before a deployment.

## Documentation

- In Markdown, link every embedded file (images, diagrams and other assets) with
  its full GitHub URL, never with a relative path:
  `https://github.com/jenreh/pypress/blob/main/<path>?raw=true`.
  The file then also shows outside the repository, for example on a package page.
  Pages in `docs/` are the exception: they are a pypress site, so use relative
  paths there, and add each new page to the sidebar in `docs/pypress.json`.
- Draw diagrams as SVG files in `docs/` and embed them as images. Keep
  them professional, clean and high quality: a consistent grid, palette and
  font, readable labels, aligned connectors and no overlaps. Render each diagram
  and look at it before you commit it.

## Commits and releases

- Write Conventional Commits (`<type>(<scope>): <summary>`), because release
  notes and the version number come from them. A hook and CI check this.
- Mark every breaking change with `!` after the type and add a
  `BREAKING CHANGE: <what breaks>` footer, because the hook can't detect one
  from the diff. Breaking means a user or client has to change something: a CLI
  command or option, a setting, a default such as a port, an API, or stored data
  that an older version wrote.
- Release with `task release:build -- [major|minor|patch]`. Without an argument
  it suggests the version from the commits and asks. Don't write release notes by hand.

## Working style

- Work test-driven for every new behavior and bug fix, using the
  `test-driven-development` skill. Write the test first, run it and see it fail
  for the expected reason, then write the code that makes it pass. A test that
  never failed doesn't show that it checks anything.
- If an existing test fails, fix the code unless the test contradicts the
  intended behavior.
- Keep diffs small. Update README or docs/ when behavior changes.
- After a complex change, such as one across several modules or with new
  classes or branching, always check whether the code can be simplified, using
  the `code-simplifier` skill. Simpler code is easier to review. Run `task test`
  again afterwards.
