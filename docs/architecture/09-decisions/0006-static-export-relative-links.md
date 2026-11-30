---
type: adr
sources:
  - pypress/build.py
  - pypress/render.py
  - pypress/nav.py
title: 0006. Static export with relative links
---

# 0006. Static export with relative links

## Status
<!-- section: status -->

Accepted, 2026-11-26.

## Context
<!-- section: context -->

The first specification left static export out. It was added later as the
`--build` option, with `.html` files and rendering in the browser. A first
version of the export broke when `site/index.html` was opened from disk.

## Decision
<!-- section: decision -->

Links in an exported site are relative to each page, and folder pages become
`index.html`. The search index is a script, because browsers block `fetch()` on
`file://`. The `base` setting is used by `404.html` only.

## Consequences
<!-- section: consequences -->

- The site works on any static web server, below any path, and from disk.
- `404.html` is served at any depth, so a site below a path needs `base`.
- Link rewriting exists in Python (`nav.export_href`) and in `app.js`.
