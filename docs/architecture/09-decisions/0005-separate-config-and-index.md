---
type: adr
sources:
  - pypress/config_file.py
  - pypress/index_file.py
title: 0005. Keep site config and page index apart
---

# 0005. Keep site config and page index apart

## Status
<!-- section: status -->

Accepted, 2026-11-26.

## Context
<!-- section: context -->

At first one hand-editable `pypress.json` held both the page index and the user's
settings. The goals of the change were speed and a navigation that can be
configured.

## Decision
<!-- section: decision -->

- `pypress.json` is the user's [site config](../12-glossary.md#site-config).
- `.pypress/index.json` is the generated [page index](../12-glossary.md#page-index).
- When `pypress.json` is missing, pypress creates it with the title, nav bar and
  sidebar, so there is a file to edit. It changes an existing file only to
  convert the old format once and, at start, to remove nav and sidebar links to
  missing pages.

## Consequences
<!-- section: consequences -->

- pypress parses only changed files.
- Per-page title, order and hidden settings in the index were dropped. Titles and
  order come from frontmatter or the configured sidebar.
- A new page does not appear in a configured `nav` or `sidebar` until its link is
  added.
