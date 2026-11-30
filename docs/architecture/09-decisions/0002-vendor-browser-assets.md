---
type: adr
sources:
  - pypress/static/vendor/VENDOR.md
  - scripts/update_vendor.py
title: 0002. Vendor all browser assets
---

# 0002. Vendor all browser assets

## Status
<!-- section: status -->

Accepted, 2026-11-26.

## Context
<!-- section: context -->

The browser needs scripts, styles and fonts to render pages. They could come from
a content delivery network or ship with the package. The tool should work
offline.

## Decision
<!-- section: decision -->

All assets ship inside the package under `static/vendor/`. Nothing is loaded from
a content delivery network.

## Consequences
<!-- section: consequences -->

- pypress and its static sites work offline.
- The package is larger. Mermaid is the largest file and loads only on pages with
  a diagram.
- Updates are manual: `scripts/update_vendor.py` downloads pinned versions, and
  `scripts/build_theme.mjs` rebuilds the theme.
- Versions and licences have to be kept in `static/vendor/VENDOR.md`.
