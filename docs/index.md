---
title: pypress
---

# pypress

pypress serves a folder of Markdown files as a documentation site. There is no
build step. Your `.md` files stay as they are, and the browser renders them.

```bash
uv tool install pypress
pypress docs
```

The command scans `docs/`, writes the site index to `docs/pypress.json`, starts
a local server and opens the home page in your browser.

## What you get

- A top bar with one link per section, a sidebar with the pages of the current
  section, and an "On this page" list built from the headings.
- Live reload. Save a file and the open page updates within a second.
- Search over page titles and headings. Press <kbd>⌘K</kbd> or <kbd>Ctrl K</kbd>.
- Light and dark mode. The toggle remembers your choice.
- VitePress compatible Markdown: frontmatter, `:::` containers and the home
  page layout.
- Everything works offline. All scripts and fonts ship inside the package.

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

## VitePress home pages

A page with `layout: home` in its frontmatter gets the VitePress home layout.
pypress reads the same keys VitePress does:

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
    - { theme: alt, text: Index file, link: /usage/index-file }
features:
  - { icon: "⚡", title: Live reload, details: Pages update when you save. }
---
```

Home pages have no sidebar and no "On this page" list. The Markdown below the
frontmatter is shown under the feature cards. On any page, `sidebar: false`
hides the sidebar and `aside: false` hides the list of headings.

## Next steps

- [Command line options](./usage/cli.md)
- [The pypress.json file](./usage/index-file.md)
- [How pypress is built](./design/architecture.md)
