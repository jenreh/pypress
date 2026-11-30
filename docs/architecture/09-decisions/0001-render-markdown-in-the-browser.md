---
type: adr
sources:
  - pypress/render.py
  - pypress/static/js/app.js
  - pypress/markdown.py
title: 0001. Render Markdown in the browser
---

# 0001. Render Markdown in the browser

## Status
<!-- section: status -->

Accepted, 2026-11-26.

## Context
<!-- section: context -->

pypress should show a folder of Markdown files as a site without a build step.
The `.md` files must not be converted to HTML files on disk to be read.

## Decision
<!-- section: decision -->

A bundled JavaScript renderer (`markdown-it`) renders Markdown in the browser.
Python scans, indexes and serves. It writes layout shells only, also for the
[static export](./0006-static-export-relative-links.md).

## Consequences
<!-- section: consequences -->

- Editing a file needs no conversion before it shows.
- Pages need JavaScript, also in a static site.
- Python still reads headings for search and navigation, so the slug rule exists
  twice (`markdown.py`, `static/js/slug.js`). Shared test cases keep both equal.
- Heading ids can differ in rare cases, see
  [Page request](../06-runtime.md#page-request).
