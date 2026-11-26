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

## Errors

pypress stops with an error when `DOCS_DIR` does not exist or holds no Markdown
files. When `index.md` is missing it only warns. The home page then shows a
generated list of all pages.

## Examples

Serve the docs of this project:

```bash
task serve-docs
```

Refresh the index in a CI job without starting a server:

```bash
uv run pypress docs --index-only
```
