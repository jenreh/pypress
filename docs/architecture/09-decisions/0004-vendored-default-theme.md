---
type: adr
sources:
  - pypress/templates/layout.html.j2
  - pypress/static/css/pypress.css
  - scripts/build_theme.mjs
title: 0004. Use a vendored default theme
---

# 0004. Use a vendored default theme

## Status
<!-- section: status -->

Accepted, 2026-11-26.

## Context
<!-- section: context -->

The first specification asked for an own design. Later the layout had to be fully
compatible with an established documentation theme, so that existing docs written
for it look the same in pypress.

## Decision
<!-- section: decision -->

pypress ships that theme's compiled CSS and fonts, and its template writes the
same markup. The source package and licence are named in
`static/vendor/VENDOR.md`. Colours are pypress' own, in `static/css/pypress.css`.

## Consequences
<!-- section: consequences -->

- Markup and CSS must change together.
- `scripts/build_theme.mjs` compiles the component styles and must keep their
  import order, because the order changes the result.
- A theme update means rebuilding the CSS and checking the template.
