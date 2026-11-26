---
layout: home
title: pypress
titleTemplate: Docs without a build step
hero:
  name: pypress
  text: Docs without a build step
  tagline: Serve a folder of Markdown files as a documentation site.
  actions:
    - { theme: brand, text: Get started, link: /usage/getting-started }
    - { theme: alt, text: Command line, link: /usage/cli }
features:
  - icon: "lucide:file-text"
    title: No build step
    details: Your .md files stay as they are. The browser renders them.
  - icon: "lucide:palette"
    title: Clean look
    details: Nav bar, sidebar, outline, search, light and dark mode.
  - icon: "lucide:zap"
    title: Live reload
    details: Save a file and the open page updates within a second.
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

## Quick start

```bash
uv tool install pypress
pypress docs
```

The command scans `docs/`, writes the page index to `docs/.pypress/`, starts
a local server and opens the home page in your browser. Read
[Getting started](./usage/getting-started.md) for more.
