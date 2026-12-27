---
type: home
profiles: []
sources:
  - pypress/cli.py
  - pyproject.toml
layout: home
title: pypress
titleTemplate: Docs without a build step
hero:
  name: pypress
  text: Docs without a build step
  tagline: Serve a folder of Markdown files as a documentation site.
  actions:
    - { theme: brand, text: Get started, link: /user/guide }
    - { theme: alt, text: Command line, link: /api/cli }
features:
  - icon: "lucide:file-text"
    title: No build step
    details: Your .md files stay as they are. The browser renders them.
  - icon: "lucide:palette"
    title: Clean look
    details: Nav bar, sidebar, outline, search, light and dark mode.
  - icon: "lucide:zap"
    title: Live reload
    details: Save a file and the open page updates.
  - icon: "lucide:puzzle"
    title: Rich Markdown
    details: Frontmatter, containers, GitHub alerts and the home, doc and page layouts.
  - icon: "lucide:settings"
    title: One config file
    details: pypress.json holds the nav bar, sidebar, logo, footer and extra CSS.
  - icon: "lucide:wifi-off"
    title: Works offline
    details: All scripts, styles and fonts ship inside the package.
---

## About
<!-- section: about -->

pypress is a command line tool that serves a folder of Markdown files as a
documentation site. It is for people who write documentation in Markdown and
want to read it as a site, locally or as static files.

![Your docs folder goes into pypress, which serves a live preview or builds a static site](./diagrams/overview.svg)

## Where to look

- [User guide](./user/guide.md): preview, write, customize and publish docs.
- [Use cases](./use-cases/preview-docs.md): what pypress is used for.
- [Architecture](./architecture/01-goals.md): how pypress is built and why.
- [API](./api/cli.md): command line options and frontmatter keys.
- [Operations](./operations/installation.md): install, configure and host.
- [Release](./release/changelog.md): changes per version and the release process.
