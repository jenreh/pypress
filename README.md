<div align="center">

# pypress

  **Serve a folder of Markdown files as a documentation site. No build step.**

  ![Version](https://img.shields.io/badge/version-1.1.0-blue)
  [![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE.md)
  [![Python](https://img.shields.io/badge/python-3.14%2B-orange)](https://www.python.org)

  [Install](#install) • [Usage](#usage) • [Configuration](#configuration) • [Development](#development)

</div>

---

pypress scans a folder of Markdown files, writes a small page index, starts a
local web server and opens the site in your browser. The `.md` files are never
converted to HTML on disk: the browser renders them with a bundled
`markdown-it`.

![Your docs folder goes into pypress, which serves a live preview or builds a static site](https://github.com/jenreh/pypress/blob/main/docs/diagrams/overview.svg?raw=true)

- A clean default theme: nav bar, sidebar, "On this page" outline, previous/next links and footer.
- Live reload: save a file and the open page updates.
- Search over titles and headings with <kbd>⌘K</kbd> / <kbd>Ctrl K</kbd>.
- Light and dark mode.
- Search engines and link previews: canonical URLs, `sitemap.xml`, `robots.txt`, Open Graph
  tags and your own `head` tags.
- Markdown extras: frontmatter, `::: tip | info | warning | danger | details`
  containers, GitHub alerts (`> [!NOTE]`), code line numbers and `{1,3-4}` line
  highlights, Mermaid diagrams (```` ```mermaid ````), and the layouts `home`,
  `doc` and `page`.
- One config file: `pypress.json`, shaped like a VitePress config, sets the nav
  bar, sidebar, logo, social links, footer and extra CSS. pypress creates it if
  it is missing.
- Works offline. All scripts, styles and fonts are vendored in the package.

![pypress](https://github.com/jenreh/pypress/blob/main/docs/pypress.png?raw=true)

## Install

pypress needs Python 3.14 or newer. The package on PyPI is called
`pypress-toolkit`, and the command it installs is `pypress`:

```sh
uv tool install pypress-toolkit
```

To try it without installing:

```sh
uvx --from pypress-toolkit pypress docs
```

## Usage

```sh
pypress docs
```

| Option | Default | Meaning |
| --- | --- | --- |
| `DOCS_DIR` | `.` | Folder with Markdown files. |
| `--host` | `127.0.0.1` | Interface to bind. |
| `--port` | `8000` | Port; the next free one is used if it is busy. |
| `--open` / `--no-open` | open | Open the browser. |
| `--watch` / `--no-watch` | watch | Live reload on file changes. |
| `--index-only` | off | Write the page index (and a missing `pypress.json`) and exit. |
| `--build OUT` | | Write the site as static files to `OUT` and exit. |
| `--llms-txt` | off | With `--build`, also write `llms.txt` and Markdown copies of the pages. |
| `--log-level` | `info` | `debug`, `info`, `warning` or `error`. |
| `--version` | | Print the version. |

`index.md` is the home page. Without it, the home page lists all pages. Each
other root page and each first level folder gets a link in the top bar; deeper
folders become groups in the sidebar.

Hidden files and folders, folders whose name starts with `_`, `node_modules` and
`public` are not read as pages. See
[docs/api/cli.md](docs/api/cli.md).

`pypress docs --build site` writes a static copy of the site to `site/`. Its
links are relative, so it works on any web server, below any path, and when
opened from disk.

## Configuration

pypress uses two files in the docs folder:

- `pypress.json` is your site config, shaped like a VitePress config. When it
  is missing, pypress creates it with the site title, the nav and sidebar
  built from your folders, and a footer. After that pypress only removes links to pages
  that no longer exist:

  ```json
  {
    "title": "My Docs",
    "titleTemplate": ":title - My Docs",
    "styles": ["custom.css"],
    "themeConfig": {
      "logo": "/logo.svg",
      "nav": [
        {"text": "Guide", "link": "/guide/", "activeMatch": "^/guide/"},
        {"text": "More", "items": [{"text": "Changelog", "link": "/changelog"}]}
      ],
      "sidebar": {
        "/guide/": [{"text": "Basics", "items": [{"text": "Install", "link": "/guide/install"}]}]
      },
      "socialLinks": [{"icon": "github", "link": "https://github.com/you/repo"}],
      "footer": {"message": "Released under the MIT License."}
    }
  }
  ```

  New pages appear in a configured `nav` or `sidebar` only after you add them.
  Remove those keys to let pypress build them from your folders again. Saving
  the file reloads open pages.
- `.pypress/index.json` is the page index: titles, order and headings of all
  pages. pypress writes it and parses only files whose size or modification
  time changed. It is a cache; add `.pypress/` to your `.gitignore`.

An old `pypress.json` that still holds the page list is converted once at start.

See [docs/operations/configuration.md](docs/operations/configuration.md) for details.

## Development

Install [`uv`](https://docs.astral.sh/uv/getting-started/installation/) and
[`task`](https://taskfile.dev/installation/), then:

```sh
task init         # Python, dependencies, pre-commit hooks
task serve-docs   # serve this project's docs with pypress
task test         # pytest with coverage
task lint         # ruff + ty
task vendor       # re-download the pinned browser assets
node scripts/build_theme.mjs ../site/node_modules  # rebuild the vendored theme CSS
```

The project docs in [docs/](docs/index.md) describe the
[CLI](docs/api/cli.md), the [frontmatter keys](docs/api/frontmatter.md),
the [config and index files](docs/operations/configuration.md), the
[architecture](docs/architecture/05-building-blocks.md) and the
[changelog](docs/release/changelog.md). Vendored assets and their licences
are listed in [pypress/static/vendor/VENDOR.md](pypress/static/vendor/VENDOR.md).

## Security

pypress binds to `127.0.0.1` by default and only serves files inside the docs
folder. Markdown may contain raw HTML, so only serve folders you trust. See
[SECURITY.md](SECURITY.md).

## Branching

See [BRANCHING.md](BRANCHING.md) for the repository branch naming policy.
