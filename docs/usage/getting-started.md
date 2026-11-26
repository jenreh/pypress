---
title: Getting started
order: 5
outline: [2, 3]
prev:
  text: Home
  link: /
---

# Getting started

pypress serves a folder of Markdown files as a documentation site. There is no
build step. Your `.md` files stay as they are, and the browser renders them.

```bash
uv tool install pypress
pypress docs
```

The command scans `docs/`, writes the page index to `docs/.pypress/`, starts
a local server and opens the home page in your browser.

## What you get

- A clean default theme: nav bar, sidebar, "On this page" outline,
  previous and next links, footer.
- Live reload. Save a file and the open page updates within a second.
- Search over page titles and headings. Press <kbd>⌘K</kbd> or <kbd>Ctrl K</kbd>.
- Light and dark mode. The toggle remembers your choice.
- Markdown extras: frontmatter, `:::` containers, GitHub alerts,
  code line highlights, Mermaid diagrams and the `home`, `doc` and `page`
  layouts.
- Everything works offline. All scripts, styles and fonts ship inside the
  package.

## Containers

::: tip
Use `::: tip`, `::: info`, `::: warning`, `::: danger` and `::: details`.
:::

::: warning Custom titles
Text after the container name becomes the title.
:::

:::: details Show an example
Use more colons on the outer box to nest one container in another.

```markdown
::: danger Careful
This box has a custom title.
:::
```
::::

## Diagrams

A code block with the language `mermaid` becomes a
[Mermaid](https://mermaid.js.org) diagram. Mermaid only loads on pages that
have one, and the diagram follows the light and dark mode.

````markdown
```mermaid
flowchart LR
  Save[Save file] --> Watch[watcher] --> Reload[Page updates]
```
````

```mermaid
flowchart LR
  Save[Save file] --> Watch[watcher] --> Reload[Page updates]
```

## Home pages

A page with `layout: home` in its frontmatter gets the home layout with a hero
block and feature cards:

```yaml
---
layout: home
hero:
  name: pypress
  text: Docs without a build step
  tagline: Markdown in, site out.
  image: { src: /logo.svg, alt: Logo }
  actions:
    - { theme: brand, text: Get started, link: /usage/cli }
    - { theme: alt, text: Configuration, link: /usage/config }
features:
  - { icon: "lucide:zap", title: Live reload, details: Pages update when you save. }
---
```

Home pages have no sidebar and no "On this page" list. The Markdown below the
frontmatter is shown under the feature cards. On any page, `sidebar: false`
hides the sidebar, `aside: false` hides the list of headings, and `outline`,
`prev`, `next`, `footer` and `pageClass` change the page as described in
[Frontmatter](./frontmatter.md).

The [home page](../index.md) of these docs uses this layout.

## Frontmatter

Every page of these docs starts with a frontmatter block. Open the `.md` files
to see working examples. [Frontmatter](./frontmatter.md) lists every key
pypress supports.

## Site settings

`pypress.json` is the only config file. pypress creates it on the first start
with the title, nav bar and sidebar of your folders. It has the shape
of a VitePress config: site keys at the top, the theme in `themeConfig`. It
sets the logo, the nav bar with dropdowns, the sidebar, social links, footer,
outline settings and extra CSS files:

```json
{
  "title": "My Docs",
  "styles": ["custom.css"],
  "themeConfig": {
    "logo": "/logo.svg",
    "nav": [{"text": "Guide", "link": "/guide/"}],
    "socialLinks": [{"icon": "github", "link": "https://github.com/you/repo"}],
    "footer": {"message": "Released under the MIT License."}
  }
}
```

[Configuration](./config.md) lists every key.

## Next steps

- [Command line options](./cli.md)
- [Frontmatter keys](./frontmatter.md)
- [Configuration](./config.md)
- [How pypress is built](../design/architecture.md)
