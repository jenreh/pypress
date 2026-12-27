---
type: user-task
sources:
  - pypress/cli.py
  - pypress/server.py
  - pypress/static/js/app.js
  - pypress/static/js/search.js
title: Preview your docs
---

# Preview your docs

## Goal
<!-- section: goal -->

You read a folder of Markdown files as a documentation site on your computer,
and the open page updates when you save a file. This is the use case
[Preview docs](../use-cases/preview-docs.md).

![Your docs folder goes into pypress, which serves a live preview or builds a static site](../diagrams/overview.svg)

## Steps
<!-- section: steps -->

1. [Install pypress](../operations/installation.md).
2. Put your Markdown files into a folder, for example `docs/`. Name the home
   page `index.md`.
3. Run pypress with that folder:

   ```bash
   pypress docs
   ```

4. The browser opens the home page. Keep the command running while you write.
5. Search with <kbd>⌘K</kbd>, <kbd>Ctrl K</kbd> or <kbd>/</kbd>. Search covers
   page titles and `##` and `###` headings.
6. Switch between light and dark mode with the toggle in the nav bar. The
   browser remembers your choice.
7. Stop the server with <kbd>Ctrl C</kbd>.

## Result
<!-- section: result -->

The log shows `Serving <folder> at <URL>`. The site has a nav bar, a sidebar, an
"On this page" list and previous and next links. When you save a file, the open
page updates.

pypress also writes two files into the folder: the
[page index](../architecture/12-glossary.md#page-index) and, if it is missing,
the [site config](../architecture/12-glossary.md#site-config). See
[Configuration](../operations/configuration.md).

## If something goes wrong

See [Troubleshooting](./troubleshooting.md). All options are listed in the
[command line reference](../api/cli.md).
