---
type: runtime
sources:
  - pypress/cli.py
  - pypress/server.py
  - pypress/render.py
  - pypress/watcher.py
  - pypress/scanner.py
  - pypress/build.py
  - pypress/static/js/app.js
title: Runtime
---

# Runtime view

## Start
<!-- section: scenario -->

`pypress docs` indexes the folder, makes sure a site config exists and starts the
server. The server runs the same two steps again when it starts up.

![cli syncs the index, loads the config, finds a port and starts the server](../diagrams/seq-start.svg)

`sync()` parses only the pages whose modification time or size changed, and the
root `index.md`.

## Page request
<!-- section: scenario -->

The server looks up the URL in the index. `/ogm/concepts` maps to
`ogm/concepts.md`. It sends the [layout shell](./12-glossary.md#layout-shell) with
the raw Markdown inside, and the browser renders it.

![Python finds the page and writes the layout shell, then the browser renders the Markdown](../diagrams/rendering.svg)

![The server finds the page, render writes the HTML and the browser renders the Markdown](../diagrams/seq-page-request.svg)

The Markdown goes into a `<script type="text/markdown">` tag. `highlight.js`
colours the code. `mermaid.min.js` loads only on pages that have a diagram. For
`layout: home`, the template renders the hero and feature cards.

Heading ids come from the same slug rule in Python and JavaScript, so links from
search land on the right heading. Python only counts `## Title` style headings at
the top level. Repeated titles in setext headings, blockquotes or lists can shift
the browser's `-1` and `-2` suffixes.

## File access
<!-- section: scenario -->

A URL that is no page can be a redirect or a file in the docs folder. A `.md` or
`.html` URL and a missing or extra trailing slash redirect to the page.

![The server asks scanner for the file and answers with the file or a 404 page](../diagrams/seq-file-access.svg)

Every path is resolved and must stay inside the docs folder, so encoded `..`
segments and symlinks that lead outside return 404. Hidden files, files in
folders that start with `.` or `_`, and files in `node_modules` are not served.
Every other non-Markdown file in the folder is served, including `pypress.json`.

## Live reload
<!-- section: scenario -->

`watcher.py` uses `watchfiles` with a 200 ms debounce. It reports changes of
`pypress.json`, Markdown, CSS and image files.

![The watcher reports changed files, the server sends a reload event to the browser](../diagrams/seq-live-reload.svg)

The event is sent over Server-Sent Events:

```json
{"type": "reload", "path": "ogm/concepts.md", "paths": ["ogm/concepts.md"], "navChanged": false}
```

The open page reacts as follows:

![Decision flow: menu or config changes reload the page, the open page renders again, images and CSS reload, other pages do nothing](../diagrams/live-reload.svg)

| Change | Reaction |
| --- | --- |
| Navigation or site config | Full reload |
| The open page | Renders again in place and keeps the scroll position. Full reload if its layout or outline setting changed. |
| An image or CSS file | Full reload |
| Another page, navigation unchanged | None |

When the server restarts, the page reconnects and reloads.

## Static build
<!-- section: scenario -->

`--build` writes the same layout shell for every page into a file, without live
reload.

![cli calls build, which renders every page and writes the output folder](../diagrams/seq-build.svg)

`render.Links` rewrites root links: `nav.export_href()` turns `/guide/setup` into
`../guide/setup.html` relative to the page, and `app.js` does the same for links
in the Markdown (body attribute `data-pp-prefix`). The search index becomes
`_pypress/index.js`, a script, because browsers block `fetch()` on `file://`. See
[ADR 0006](./09-decisions/0006-static-export-relative-links.md).
