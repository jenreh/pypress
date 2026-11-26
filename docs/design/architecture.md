---
title: Architecture
order: 10
outline:
  level: [2, 3]
prev:
  text: Configuration
  link: /usage/config
---

# Architecture

pypress is a small set of flat Python modules. Each module has one job. Pure
modules hold the logic and do no I/O. Modules at the edge read files, serve
HTTP or watch the disk.

## Modules

| Module | Kind | Job |
| --- | --- | --- |
| `models.py` | pure | Pydantic models of the page index. |
| `markdown.py` | pure | Frontmatter, titles, headings and slugs. |
| `index.py` | pure | Build the page index; reuse cached entries of unchanged files. |
| `nav.py` | pure | Lookups, the generated site config (nav, sidebar), search payload. |
| `theme.py` | pure | Resolve the site config into the view data of one page. |
| `scanner.py` | I/O | Find Markdown and other docs files; guard paths against traversal. |
| `index_file.py` | I/O | Load and save `.pypress/index.json`; `sync()` runs the whole update. |
| `config_file.py` | I/O | Load the user's `pypress.json`; convert the old format. |
| `watcher.py` | I/O | Watch the folder and report changed files. |
| `icons.py` | I/O | Read the vendored Lucide icons and build inline SVG. |
| `render.py` | I/O | Render the layout shell of one page; served or exported links. |
| `server.py` | I/O | Starlette app with pages, assets, index JSON and live reload. |
| `build.py` | I/O | Write the site as static files (`--build`). |
| `cli.py` | I/O | Command line entry point. |

Calls go one way: `cli` uses `server` and `build`, both use `render`,
`config_file`, `index_file`, `nav` and `theme`, and those use `index`,
`markdown` and `models`.

## The look

The template writes the markup of the vendored default theme: the same class
names and the same `data-v-*` scope attributes as its CSS. The CSS is compiled
once by `scripts/build_theme.mjs` and vendored in `static/vendor/theme/`.
`static/css/pypress.css` sets pypress' own colours on top of it. Extra CSS
files can target classes such as `.VPNavBar` or `.vp-doc` and variables such
as `--vp-c-brand-1`.

Icons written as `lucide:<name>` (feature cards, social links) come from
[Lucide](https://lucide.dev/). `icons.py` reads `static/vendor/lucide/icon-nodes.json`
and the template inlines each icon as SVG, so it takes the text colour.

`nav.site_config()` turns the page index into a site config, and
`theme.merge_config()` lays `pypress.json` over it: its `themeConfig` keys win
one by one, so a configured `nav` or `sidebar` replaces the generated one.
`theme.page_view()` then works out one page: which sidebar matches the path,
which links are active, previous and next pages, outline levels and footer.

## A page request

1. The server looks up the URL in the index. `/ogm/concepts` maps to
   `ogm/concepts.md`.
2. It renders one Jinja template with the nav bar, sidebar, footer and, for
   `layout: home`, the hero and feature cards. The raw Markdown goes into a
   `<script type="text/markdown">` tag.
3. In the browser, `markdown-it` renders the Markdown into the theme's markup.
   `highlight.js` colours the code with Shiki's GitHub colours.
   ```` ```mermaid ```` blocks become diagrams; `mermaid.min.js` loads only on
   pages that have one. The outline is built from the rendered headings.

`--build` writes the same shell for every page into a file. `render.Links`
then rewrites root links: `nav.export_href()` turns `/guide/setup` into
`../guide/setup.html` relative to the page, and `app.js` does the same for
links in the Markdown (body `data-pp-prefix`). The search index becomes
`_pypress/index.js`, a script, because browsers block `fetch()` on `file://`.

Python never turns Markdown into HTML. Heading ids come from the same slug rule
on both sides, so links from search land on the right heading. The shared test
cases live in `tests/fixtures/slugs.json`. Python only counts `## Title` style
headings at the top level; repeated titles in setext headings, blockquotes or
lists can shift the browser's `-1` / `-2` suffixes.

## Live reload

`watcher.py` uses `watchfiles` with a 200 ms debounce. After a change of
`pypress.json` the server reloads the config. After any other change it runs
`sync()`, which parses only the pages whose file changed. Then it sends an
event to every open page over Server-Sent Events at `/_pypress/events`:

```json
{"type": "reload", "path": "ogm/concepts.md", "paths": ["ogm/concepts.md"], "navChanged": false}
```

The open page renders itself again in place when only its own file changed. It
reloads fully when the navigation changed or an image changed. When the server
restarts, the page reconnects and reloads.

## Security

The server binds to `127.0.0.1` by default. Every file path is resolved and
must stay inside the docs folder; encoded `..` segments return 404. Hidden
files, `_` folders and `node_modules` are never served.

The Markdown may contain raw HTML. Only serve folders you trust.
