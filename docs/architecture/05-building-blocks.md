---
type: building-blocks
sources:
  - pypress/*.py
  - pypress/templates/**
  - pypress/static/js/**
  - pypress/static/css/**
  - scripts/build_theme.mjs
title: Building blocks
outline: [2, 3]
---

# Building blocks

pypress is a small set of flat Python modules. Each module has one job. Pure
modules hold the logic and do no I/O. Modules at the edge read files, serve HTTP
or watch the disk. See [ADR 0003](./09-decisions/0003-flat-modules.md).

![Four layers: cli, then server and build, then the I/O modules, then the pure logic modules](../diagrams/modules.svg)

Imports point down, or along an arrow inside a layer. The arrows show the main
paths. The table below lists what each module uses.

## Key modules
<!-- section: modules -->

All paths are in `pypress/`.

| Module | Kind | Job | Uses |
| --- | --- | --- | --- |
| `models.py` | pure | Pydantic models of the page index. | none |
| `markdown.py` | pure | Frontmatter, titles, headings and slugs. | `models` |
| `index.py` | pure | Build the page index; reuse cached entries of unchanged files. | `markdown`, `models` |
| `nav.py` | pure | Lookups, the generated site config, search payload, export links. | `markdown`, `models` |
| `theme.py` | pure | Turn the site config into the view data of one page. | none |
| `seo.py` | pure | Head tags, canonical URLs, `sitemap.xml` and `robots.txt`. | none |
| `scanner.py` | I/O | Find Markdown and other docs files; guard paths against traversal. | none |
| `index_file.py` | I/O | Load and save `.pypress/index.json`; `sync()` runs the whole update. | `scanner`, `index`, `markdown`, `models` |
| `config_file.py` | I/O | Load or create `pypress.json`; convert the old format; remove dead links. | `index_file`, `nav`, `theme`, `scanner`, `models` |
| `watcher.py` | I/O | Watch the folder and report changed files. | `scanner`, `config_file` |
| `icons.py` | I/O | Read the vendored Lucide icons and build inline SVG. | none |
| `render.py` | I/O | Render the layout shell of one page, with served or exported links. | `nav`, `scanner`, `seo`, `theme`, `icons`, `models` |
| `server.py` | I/O | Starlette app with pages, assets, index JSON and live reload. | `render`, `watcher`, `config_file`, `index_file` and the modules below them |
| `build.py` | I/O | Write the site as static files (`--build`). | `render`, `config_file`, `nav`, `scanner`, `seo`, `theme` |
| `cli.py` | I/O | Command line entry point and server start. | `server`, `build`, `config_file`, `index_file`, `scanner` |

Dependencies point one way, from the entry point to the pure modules.

## Browser client

| Path | Job |
| --- | --- |
| `templates/layout.html.j2` | The layout shell, with the theme's class names and `data-v-*` scope ids. |
| `static/js/app.js` | Render Markdown with `markdown-it`, outline, menus, appearance and live reload. |
| `static/js/search.js` | Search over titles and headings. |
| `static/js/slug.js` | Heading ids, with the same rule as `markdown.py`. |
| `static/vendor/` | Third party assets, listed with licences in `static/vendor/VENDOR.md`. |

The shared slug test cases live in `tests/fixtures/slugs.json`.

## The look

The template writes the markup of the vendored
[default theme](./12-glossary.md#default-theme). The CSS is compiled by
`scripts/build_theme.mjs` into `static/vendor/theme/`.
`static/css/pypress.css` sets pypress' own colours on top of it. Extra CSS files
can target classes such as `.VPNavBar` or `.vp-doc` and variables such as
`--vp-c-brand-1`. See [ADR 0004](./09-decisions/0004-vendored-default-theme.md).

Icons written as `lucide:<name>` (feature cards, social links) come from
[Lucide](https://lucide.dev/). `icons.py` reads
`static/vendor/lucide/icon-nodes.json`, and the template inlines each icon as SVG,
so it takes the text colour.

`nav.site_config()` turns the page index into a site config, and
`theme.merge_config()` lays `pypress.json` over it: its `themeConfig` keys win
one by one. `theme.page_view()` then works out one page: which sidebar matches the
path, which links are active, previous and next pages, outline levels and footer.
