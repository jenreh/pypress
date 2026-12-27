---
sources:
  - pypress/cli.py
  - pypress/__init__.py
title: Command line
---

# Command line

```bash
pypress [DOCS_DIR] [OPTIONS]
```

`DOCS_DIR` is the [docs folder](../architecture/12-glossary.md#docs-folder). It
defaults to the current folder. Which files count is described in
[Write pages](../user/write-pages.md#which-files-become-pages).

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `--host` | `127.0.0.1` | Interface the server binds to. |
| `--port` | `8000` | Port. If it is busy, pypress takes the next free one of 20 and logs it. |
| `--open` / `--no-open` | open | Open the home page in the browser. |
| `--watch` / `--no-watch` | watch | Reload open pages when files change. |
| `--index-only` | off | Write the page index, and a missing `pypress.json`, then exit without serving. |
| `--build OUT` | | Write the site as static files to the folder `OUT` and exit. See [Publish a static site](../user/publish-site.md). |
| `--llms-txt` | off | With `--build`, also write [`llms.txt`](../user/publish-site.md#llmstxt) and a Markdown copy of every page. |
| `--log-level` | `info` | One of `debug`, `info`, `warning`, `error`. `debug` also logs requests. |
| `--version` | | Print the version and exit. |
| `--help` | | Print the help and exit. |

`--index-only` and `--build` cannot be used together. `--llms-txt` needs
`--build`.

`--version` reports the version of the installed package.

## Exit codes

| Code | When |
| --- | --- |
| `0` | Success. |
| `1` | The docs folder holds no Markdown files. |
| `2` | The docs folder does not exist, the options are invalid, or the build folder cannot be used. |

A missing `index.md` only causes a warning.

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
