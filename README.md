<div align="center">

# pypress

  **Serve a folder of Markdown files as a documentation site. No build step.**

  ![Version](https://img.shields.io/badge/version-1.0.0-blue)
  [![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE.md)
  [![Python](https://img.shields.io/badge/python-3.14%2B-orange)](https://www.python.org)

  [Install](#install) • [Usage](#usage) • [pypress.json](#pypressjson) • [Development](#development)

</div>

---

pypress scans a folder of Markdown files, writes a small index file, starts a
local web server and opens the site in your browser. The `.md` files are never
converted to HTML on disk: the browser renders them with a bundled
`markdown-it`.

- Top bar with sections, sidebar with the pages of the current section, and an
  "On this page" list from the headings.
- Live reload: save a file and the open page updates.
- Search over titles and headings with <kbd>⌘K</kbd> / <kbd>Ctrl K</kbd>.
- Light and dark mode.
- VitePress compatible: frontmatter, `::: tip | info | warning | danger | details`
  containers, the `layout: home` hero and feature cards, and `sidebar: false` /
  `aside: false`. `node_modules`, `.vitepress` and `public` are skipped.
- Works offline. All scripts and fonts are vendored in the package.

## Install

```sh
uv tool install pypress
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
| `--index-only` | off | Write `pypress.json` and exit. |
| `--log-level` | `info` | `debug`, `info`, `warning` or `error`. |
| `--version` | | Print the version. |

`index.md` is the home page. Each first level folder becomes a section in the
top bar; deeper folders become groups in the sidebar.

## pypress.json

The index lives at `<docs>/pypress.json`. It is plain JSON that you can edit
and commit:

```json
{
  "version": 1,
  "title": "Site title",
  "nav": [
    {"type": "page", "path": "installation.md", "title": "Installation", "order": 10, "hidden": false, "headings": []},
    {"type": "section", "dir": "ogm", "title": "OGM", "order": 20, "hidden": false,
     "pages": [{"type": "page", "path": "ogm/quickstart.md", "title": "Quickstart", "order": 10, "hidden": false,
                "headings": [{"level": 2, "text": "Install", "id": "install"}]}]}
  ]
}
```

- `title`, `order` and `hidden` are yours: pypress keeps them for files that
  still exist.
- `headings` are refreshed on every scan.
- New files are appended with the next order step (10, 20, …); a frontmatter
  `order` wins. Deleted files are removed.
- The file is only rewritten when something changed, atomically and with a
  stable format.

See [docs/usage/index-file.md](docs/usage/index-file.md) for details.

## Development

Install [`uv`](https://docs.astral.sh/uv/getting-started/installation/) and
[`task`](https://taskfile.dev/installation/), then:

```sh
task init         # Python, dependencies, pre-commit hooks
task serve-docs   # serve this project's docs with pypress
task test         # pytest with coverage
task lint         # ruff + ty
task vendor       # re-download the pinned browser assets
```

The project docs in [docs/](docs/index.md) describe the
[CLI](docs/usage/cli.md), the [index file](docs/usage/index-file.md) and the
[architecture](docs/design/architecture.md). Vendored assets and their licences
are listed in [pypress/static/vendor/VENDOR.md](pypress/static/vendor/VENDOR.md).

## Security

pypress binds to `127.0.0.1` by default and only serves files inside the docs
folder. Markdown may contain raw HTML, so only serve folders you trust. See
[SECURITY.md](SECURITY.md).

## Branching

See [BRANCHING.md](BRANCHING.md) for the repository branch naming policy.
