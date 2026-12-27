---
sources:
  - pypress/build.py
  - pypress/nav.py
  - pypress/server.py
  - pypress/cli.py
title: Deployment
---

# Deployment

The usual way to publish docs is to host the
[static site](../architecture/12-glossary.md#static-site). Building it is
described in [Publish a static site](../user/publish-site.md).

## What the build writes

- one HTML file per page
- the files next to your Markdown, such as images, without `pypress.json`
- the content of `public/` at the top level
- `_pypress/` with the scripts, styles, fonts and the search index
- `404.html`
- `robots.txt`
- `sitemap.xml`, when [`sitemap.hostname`](./configuration.md#search-engines-and-link-previews) is set
- `.nojekyll`, so GitHub Pages keeps the `_pypress/` folder
- `.pypress-build`, which marks the folder as safe to empty on the next build

Hidden files, `_` folders and `node_modules` are not copied.

## Host the files

Copy the output folder to any static web server. All links are relative, so the
site works below any path, such as `https://example.github.io/my-repo/`.

This repository has no workflow that publishes the docs site.

## Paths and the 404 page

Hosts such as GitHub Pages and Netlify show `404.html` for unknown URLs, at any
depth. If the site lives below a path, set
[`base`](./configuration.md#site-keys) so the links of that page work.

## Serving with pypress

The server binds to `127.0.0.1` by default and has no authentication. Think
before you use `--host` to open it to a network. Markdown may contain raw HTML,
so only serve folders you trust. Which files are served is described in
[File access](../architecture/06-runtime.md#file-access).
