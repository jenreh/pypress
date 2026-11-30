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

```mermaid
sequenceDiagram
  actor Author
  participant CLI as cli
  participant Index as index_file
  participant Config as config_file
  participant Server as server
  Author->>CLI: pypress docs
  CLI->>Index: sync(root)
  Index-->>CLI: page index
  CLI->>Config: load_or_create(root, index)
  CLI->>CLI: find a free port
  CLI->>Server: start uvicorn
  Server->>Server: sync, load config, start watcher
  Server-->>Author: browser opens the home page
```

`sync()` parses only the pages whose modification time or size changed, and the
root `index.md`.

## Page request
<!-- section: scenario -->

The server looks up the URL in the index. `/ogm/concepts` maps to
`ogm/concepts.md`. It sends the [layout shell](./12-glossary.md#layout-shell) with
the raw Markdown inside, and the browser renders it.

```mermaid
sequenceDiagram
  participant Browser
  participant Server as server
  participant Render as render
  Browser->>Server: GET /ogm/concepts
  Server->>Server: find page in the index, read the file
  Server->>Render: render_page(config, page, source)
  Render-->>Server: HTML with nav, sidebar and raw Markdown
  Server-->>Browser: HTML
  Browser->>Browser: markdown-it renders, outline is built
```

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

```mermaid
sequenceDiagram
  participant Browser
  participant Server as server
  participant Scanner as scanner
  Browser->>Server: GET /images/logo.png
  Server->>Scanner: docs_file(root, path)
  alt visible file inside the docs folder, or in public/
    Scanner-->>Server: path
    Server-->>Browser: file
  else hidden, outside the folder or missing
    Scanner-->>Server: none
    Server-->>Browser: 404 page
  end
```

Every path is resolved and must stay inside the docs folder, so encoded `..`
segments and symlinks that lead outside return 404. Hidden files, files in
folders that start with `.` or `_`, and files in `node_modules` are not served.
Every other non-Markdown file in the folder is served, including `pypress.json`.

## Live reload
<!-- section: scenario -->

`watcher.py` uses `watchfiles` with a 200 ms debounce. It reports changes of
`pypress.json`, Markdown, CSS and image files.

```mermaid
sequenceDiagram
  actor Author
  participant Watcher as watcher
  participant Server as server
  participant Browser
  Browser->>Server: GET /_pypress/events
  Author->>Watcher: saves a file
  Watcher->>Server: changed paths
  Server->>Server: reload config or sync index
  Server-->>Browser: reload event
  Browser->>Browser: render in place or reload
```

The event is sent over Server-Sent Events:

```json
{"type": "reload", "path": "ogm/concepts.md", "paths": ["ogm/concepts.md"], "navChanged": false}
```

The open page reacts as follows:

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

```mermaid
sequenceDiagram
  actor Publisher
  participant CLI as cli
  participant Build as build
  participant Render as render
  participant Out as Output folder
  Publisher->>CLI: pypress docs --build site
  CLI->>Build: build_site(root, out, index, config)
  Build->>Out: check and empty the folder
  loop every page
    Build->>Render: render_page with relative links
    Build->>Out: write HTML
  end
  Build->>Out: 404 page, search index, assets, docs files
```

`render.Links` rewrites root links: `nav.export_href()` turns `/guide/setup` into
`../guide/setup.html` relative to the page, and `app.js` does the same for links
in the Markdown (body attribute `data-pp-prefix`). The search index becomes
`_pypress/index.js`, a script, because browsers block `fetch()` on `file://`. See
[ADR 0006](./09-decisions/0006-static-export-relative-links.md).
