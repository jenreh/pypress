---
title: Command line
order: 10
outline: deep
---

# Command line

```bash
pypress [DOCS_DIR] [OPTIONS]
```

`DOCS_DIR` is the folder with your Markdown files. It defaults to the current
folder.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--host` | `127.0.0.1` | Interface the server binds to. |
| `--port` | `8000` | Port. If it is busy, pypress takes the next free one and logs it. |
| `--open` / `--no-open` | open | Open the home page in the browser. |
| `--watch` / `--no-watch` | watch | Reload open pages when files change. |
| `--index-only` | off | Write the page index `.pypress/index.json` and exit without serving. |
| `--build OUT` | | Write the site as static files to the folder `OUT` and exit. See [Static site](#static-site). |
| `--log-level` | `info` | One of `debug`, `info`, `warning`, `error`. |
| `--version` | | Print the version and exit. |

## Which files count

pypress reads every `*.md` file below `DOCS_DIR`. It skips:

- hidden files and folders, such as `.git`
- `node_modules` and `public`
- folders whose name starts with `_`
- symlinks that point outside `DOCS_DIR`

Other files, such as images, are served as they are, so relative image links
work. A request for `/logo.png` also looks in `public/logo.png`.

## Static site

```bash
pypress docs --build site
```

`--build` writes every page as an HTML file: `guide/setup.md` becomes
`site/guide/setup.html`, `guide/index.md` becomes `site/guide/index.html`. The
browser still renders the Markdown, as with the server, so the pages need
JavaScript. Live reload is off.

All links are relative. The site works on any static web server, below any
path such as `https://example.github.io/my-repo/`, and when you open
`site/index.html` from disk.

`site/` also gets:

- the files next to your Markdown, such as images, and the content of
  `public/` at the top level
- `404.html`. Hosts such as GitHub Pages and Netlify show it for unknown URLs.
  If the site lives below a path, set [`base`](config.md#site-keys) so its
  links work at any depth.
- `.nojekyll`, so GitHub Pages keeps the `_pypress/` folder

pypress empties `OUT` before each build. It only does this when `OUT` came from
an earlier build (it holds a `.pypress-build` file). It refuses a folder with
other files and the docs folder itself.

## Errors

pypress stops with an error when `DOCS_DIR` does not exist or holds no Markdown
files. When `index.md` is missing it only warns. The home page then shows a
generated list of all pages.

## Examples

Serve the docs of this project:

```bash
task serve-docs
```

Build the static site of this project into `site/`:

```bash
task build-docs
```

Refresh the index in a CI job without starting a server:

```bash
uv run pypress docs --index-only
```
