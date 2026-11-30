---
type: use-case
sources:
  - pypress/cli.py
  - pypress/server.py
  - pypress/watcher.py
title: Preview docs
---

# Preview docs

## Actor
<!-- section: actor -->

A person who writes documentation in Markdown.

## Goal
<!-- section: goal -->

Read the docs as a site while writing them.

## Preconditions
<!-- section: preconditions -->

- pypress is installed.
- A folder with at least one Markdown file exists.

## Main flow
<!-- section: main-flow -->

1. The author runs pypress with the folder.
2. pypress indexes the pages and starts a local server.
3. The browser opens the home page.
4. The author edits a file and saves it.
5. The open page updates.

## Alternative flows
<!-- section: alternative-flows -->

- Step 1, the folder is missing or has no Markdown file: pypress logs an error and
  exits.
- Step 2, the port is busy: pypress uses the next free port.
- Step 3, there is no `index.md`: the home page lists all pages.
- Step 4, the author runs with `--no-watch`: open pages do not update on their
  own.

## Result
<!-- section: result -->

The author sees the current state of the docs in the browser.

## Glossary
<!-- section: glossary -->

[Docs folder](../architecture/12-glossary.md#docs-folder),
[Page index](../architecture/12-glossary.md#page-index),
[Live reload](../architecture/12-glossary.md#live-reload)
