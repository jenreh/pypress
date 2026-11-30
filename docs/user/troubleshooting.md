---
sources:
  - pypress/cli.py
  - pypress/build.py
  - pypress/config_file.py
  - pypress/markdown.py
  - pypress/index_file.py
title: Troubleshooting
---

# Troubleshooting

## pypress does not start

| Message | Cause | Fix |
| --- | --- | --- |
| `Docs folder not found` | The folder does not exist. | Check the path. |
| `No Markdown files found` | The folder holds no `.md` file that pypress reads. | See [which files become pages](./write-pages.md#which-files-become-pages). |
| `no free port in ...` | The port and the 19 ports after it are busy. | Choose another port with `--port`. |

## The port is not the one you asked for

When the port is busy, pypress takes the next free one and logs
`Port <n> is busy, using <m>`. Open the URL from the log.

## A new page is not in the menu

A `nav` or `sidebar` in `pypress.json` replaces the generated one. Add a link for
the new page, or remove the key. See
[Navigation](../operations/configuration.md#navigation).

## The site config has no effect

pypress logs a warning and uses the defaults when `pypress.json` is not valid
JSON or is not a JSON object. With `--no-watch`, restart pypress after a change.

## A page ignores its frontmatter

If the YAML cannot be parsed, pypress logs `Ignoring invalid frontmatter` and
renders the page without it.

## The home page shows a list of pages

The docs folder has no `index.md`. Add one.

## The build fails

See [Publish a static site](./publish-site.md#if-something-goes-wrong).

## Live reload stopped

If the log shows `File watcher stopped, live reload is off`, restart pypress.
