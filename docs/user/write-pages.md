---
sources:
  - pypress/static/js/app.js
  - pypress/static/js/slug.js
  - pypress/scanner.py
  - pypress/theme.py
title: Write pages
outline: [2, 3]
---

# Write pages

Pages are plain Markdown files. Your `.md` files stay as they are, and the
browser renders them.

## Which files become pages

pypress reads every `*.md` file below the
[docs folder](../architecture/12-glossary.md#docs-folder). It skips:

- hidden files and folders, such as `.git`
- `node_modules` and `public`
- folders whose name starts with `_`
- symlinks that point outside the docs folder

Other files, such as images, are served as they are. A request for `/logo.png`
also looks in `public/logo.png`.

`index.md` is the home page. Without it, the home page lists all pages.

This is how files turn into page URLs and menu entries:

![Each Markdown file becomes a page URL, root pages and folders go to the nav bar, and files in a folder go to its sidebar](../diagrams/folder-to-site.svg)

## Titles and frontmatter

The page title is the frontmatter `title`, else the first `# Heading`, else the
file name in title case. A YAML block at the top of a page also sets order,
layout and more. See [Frontmatter](../api/frontmatter.md).

## Links and images

- A relative link to a `.md` file, such as `./setup.md#steps`, opens that page.
- Links to other web sites open in a new tab.
- Relative image links work, because images are served next to the pages.
- A heading gets an id from its text: lower case, punctuation removed, spaces as
  dashes. A repeated heading gets `-1`, `-2` and so on.

## Containers and alerts

pypress renders GitHub alerts. The types are `NOTE`, `TIP`, `IMPORTANT`,
`WARNING` and `CAUTION`:

```markdown
> [!TIP]
> Text of the tip.
```

> [!TIP]
> This box comes from the block above.

It also renders `:::` containers of the types `tip`, `info`, `warning`, `danger`
and `details`. Text after the name becomes the title. Use more colons on the
outer box to nest one container in another. Containers show as plain text in
other tools, such as the Git web view.

```markdown
::: danger Careful
This box has a custom title.
:::

:::: details Show an example
::: info
A box inside a box.
:::
::::
```

## Code blocks

Name the language after the opening fence to colour the code. Every code block
has a copy button.

| Fence | Effect |
| --- | --- |
| ` ```python {1,3-4} ` | Highlights lines 1, 3 and 4. |
| ` ```python:line-numbers ` | Shows line numbers. |
| ` ```python:no-line-numbers ` | Hides line numbers. |

Line numbers are on by default. Change that with
[`markdown.lineNumbers`](../operations/configuration.md#site-keys).

## Diagrams

A code block with the language `mermaid` becomes a
[Mermaid](https://mermaid.js.org) diagram. Mermaid only loads on pages that have
one, and the diagram follows the light and dark mode.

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
    - { theme: brand, text: Get started, link: /user/guide }
    - { theme: alt, text: Command line, link: /api/cli }
features:
  - { icon: "lucide:zap", title: Live reload, details: Pages update when you save. }
---
```

The [home page](../index.md) of these docs uses this layout. All keys are in
[Frontmatter](../api/frontmatter.md#home-page).

## Raw HTML

HTML in a page is rendered as HTML. Put text in angle brackets, such as
`<name>`, into backticks, or it disappears.
