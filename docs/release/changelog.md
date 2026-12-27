---
type: changelog
title: Changelog
---

# Changelog

## [Unreleased]

## [1.1.0] - 2026-12-27

### Added

- `--llms-txt` with `--build` writes `llms.txt` and a Markdown copy of every
  page.
- A new `pypress.json` has a footer with the site title and the copyright year.
- `sitemap.hostname` in `pypress.json` adds canonical URLs and `og:url` to every
  page, and `--build` writes `sitemap.xml`.
- Open Graph and Twitter tags on every page, and a meta description from
  `description` in `pypress.json` or the frontmatter.
- `--build` writes a `robots.txt` that names the sitemap.
- The VitePress `head` key, in `pypress.json` and in the frontmatter.

### Fixed

- The line below the site title spans the whole sidebar column.

## [1.0.4] - 2026-12-23

### Fixed

- `pypress --version` shows the installed release instead of always `1.0.0`.

## [1.0.3] - 2026-12-23

### Fixed

- Links to deleted pages no longer stay in the nav bar and sidebar. pypress hides
  them at once and removes them from `pypress.json` at the next start. Items with
  a `target` are kept.

## [1.0.2] - 2026-11-26

### Added

- `--build OUT` writes the docs as a static site that works on any web server and
  from disk.
- The `base` key in `pypress.json` for the `404.html` of a static site.
- pypress creates a `pypress.json` with title, nav bar and sidebar when it is
  missing.

### Changed

- New pages no longer appear in the nav bar or sidebar on their own once
  `pypress.json` holds them. Remove `nav` or `sidebar` to use the generated ones
  again.

## [1.0.1] - 2026-11-26

### Added

- Serve a folder of Markdown files as a documentation site, rendered in the
  browser.
- Default theme with nav bar, sidebar, outline, search and light and dark mode.
- Live reload.
- Frontmatter, containers, GitHub alerts, Mermaid diagrams and the home, doc and
  page layouts.
- Site settings in `pypress.json`, and a cached page index in
  `.pypress/index.json`.
