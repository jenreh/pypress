# Architecture

pypress is a small set of flat Python modules. Each module has one job. Pure
modules hold the logic and do no I/O. Modules at the edge read files, serve
HTTP or watch the disk.

## Modules

| Module | Kind | Job |
| --- | --- | --- |
| `models.py` | pure | Pydantic models for `pypress.json`. |
| `markdown.py` | pure | Frontmatter, titles, headings and slugs. |
| `index.py` | pure | Build the index from sources and merge it with the stored one. |
| `nav.py` | pure | Top bar, sidebar and lookups for the template. |
| `scanner.py` | I/O | Find Markdown files and guard paths against traversal. |
| `index_file.py` | I/O | Load and save `pypress.json`; `sync()` runs the whole update. |
| `watcher.py` | I/O | Watch the folder and report changed files. |
| `server.py` | I/O | Starlette app with pages, assets, index JSON and live reload. |
| `cli.py` | I/O | Command line entry point. |

Calls go one way: `cli` uses `server`, `server` uses `index_file` and `nav`,
and those use `index`, `markdown` and `models`.

## A page request

1. The server looks up the URL in the index. `/ogm/concepts` maps to
   `ogm/concepts.md`.
2. It renders one Jinja template with the navigation and puts the raw Markdown
   into a `<script type="text/markdown">` tag.
3. In the browser, `markdown-it` renders the Markdown. `highlight.js` colours
   the code. The table of contents is built from the rendered headings.

For `layout: home` pages the server also embeds the `hero` and `features`
frontmatter as JSON, and `home.js` builds the hero and the feature cards.

Python never turns Markdown into HTML. Heading ids come from the same slug rule
on both sides, so links from search land on the right heading. The shared test
cases live in `tests/fixtures/slugs.json`. Python only counts `## Title` style
headings at the top level; repeated titles in setext headings, blockquotes or
lists can shift the browser's `-1` / `-2` suffixes.

## Live reload

`watcher.py` uses `watchfiles` with a 200 ms debounce. After a change the
server runs `sync()` and sends an event to every open page over Server-Sent
Events at `/_pypress/events`:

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

The Markdown may contain raw HTML, like in VitePress. Only serve folders you
trust.
