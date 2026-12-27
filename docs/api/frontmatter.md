---
sources:
  - pypress/markdown.py
  - pypress/theme.py
  - pypress/index.py
  - pypress/templates/layout.html.j2
title: Frontmatter
outline: [2, 3]
---

# Frontmatter

A page can start with a YAML block between two `---` lines. This page lists
every key that pypress uses.

```yaml
---
title: Command line
order: 10
outline: deep
next:
  text: Configuration
  link: /operations/configuration
---
```

Every page of these docs has a frontmatter block. Open the `.md` files to see
working examples.

> [!TIP]
> Keys that pypress does not know, such as `description` or `head`, are ignored.
> They do no harm, so pages written for other tools keep working. If the YAML
> cannot be parsed, pypress logs a warning and renders the page without
> frontmatter.

## Overview

| Key | Type | Default | Effect |
| --- | --- | --- | --- |
| [`title`](#title) | text | first `# Heading` | Page title in the sidebar, search and browser tab. |
| [`order`](#order) | whole number | numbered by file name | Position of the page in its list. |
| [`titleTemplate`](#titletemplate) | text or `false` | `true` | Text after the title in the browser tab. |
| [`layout`](#layout) | `doc`, `page` or `home` | `doc` | Page layout. |
| [`sidebar`](#sidebar) | `false` | shown | Hide the sidebar. |
| [`aside`](#aside) | `false` or `left` | right | Hide or move the "On this page" list. |
| [`outline`](#outline) | number, pair, `deep` or `false` | `2` | Heading levels in "On this page". |
| [`prev`, `next`](#prev-and-next) | text, object or `false` | sidebar order | Pager links at the bottom of the page. |
| [`footer`](#footer) | `false` | shown | Hide the site footer. |
| [`pageClass`](#pageclass) | text | none | Extra CSS class on the page. |
| [`hero`](#hero) | object | none | Big title block of a home page. |
| [`features`](#features) | list | none | Feature cards of a home page. |

## Index keys

These keys go into the
[page index](../operations/configuration.md#the-page-index). pypress reads them
again whenever the file changes. A `sidebar` in
[`pypress.json`](../operations/configuration.md#navigation) replaces the
generated sidebar, and then its texts and order win.

### title

The page title. pypress uses it in the sidebar, the nav bar, search and the
browser tab. Without it, pypress takes the first `# Heading`, and after that
the file name in title case.

```yaml
title: Getting started
```

### order

A whole number. Lower numbers come first in the sidebar and the nav bar. Pages
without `order` are numbered 10, 20, 30 and so on, with `index.md` first and then
by file name.

```yaml
order: 15
```

Use a number between two steps, such as `15`, to put a page between the first
and the second page without `order`.

## Browser tab

### titleTemplate

Sets the text after the page title in the browser tab. By default the tab
shows `Page title | Site title`.

| Value | Browser tab |
| --- | --- |
| not set or `true` | `Command line \| pypress` |
| `false` | `Command line` |
| `Docs without a build step` | `Command line \| Docs without a build step` |
| `":title - My docs"` | `Command line - My docs` |

A text with `:title` in it is used as the whole tab title, with `:title`
replaced by the page title.

### description and head

`description` describes the page for search engines and link previews. Without
it, the `description` of the site is used. `head` adds tags to the `<head>` of
this page, as [`head`](../operations/configuration.md#head) in `pypress.json`
does for all pages.

```yaml
description: How to install pypress.
head:
  - - meta
    - name: keywords
      content: pypress, markdown, docs
```

## Layout

### layout

| Value | Result |
| --- | --- |
| `doc` | The normal page with sidebar, "On this page" list and pager links. |
| `page` | Sidebar, but no "On this page" list, no pager links and no page margins. Use it for pages you lay out yourself with HTML. |
| `home` | The home page layout with [`hero`](#hero) and [`features`](#features). No sidebar and no "On this page" list. |

```yaml
layout: page
```

### sidebar

`sidebar: false` hides the sidebar on this page.

### aside

`aside: false` hides the "On this page" list. `aside: left` shows it on the
left side.

### outline

Selects which heading levels the "On this page" list shows.

| Value | Levels |
| --- | --- |
| `2` | Only `##` headings. This is the default. |
| `[2, 3]` | `##` and `###` headings. |
| `deep` | `##` to `######` headings. |
| `false` | No list. |

The value can also sit under `level`:

```yaml
outline:
  level: [2, 3]
```

### prev and next

The pager links at the bottom of a `doc` page. By default they point to the
pages before and after this one in the sidebar.

```yaml
prev: Back to the start      # new text, same link
next:
  text: Architecture         # new text and new link
  link: /architecture/05-building-blocks
```

- A text keeps the link and changes the text.
- An object with `text` and `link` sets both. Leave one out to keep the default
  for it.
- `false` hides the link.

Use an object to link across sections, because the sidebar only lists the
pages of the current section.

### footer

`footer: false` hides the site footer. A footer only exists when `themeConfig`
in `pypress.json` sets `footer`.

### pageClass

Adds a CSS class to the outer `Layout` element of the page. Use it to style
one page from an extra CSS file (see
[site config](../operations/configuration.md#the-site-config)).

```yaml
pageClass: wide-tables
```

```css
.wide-tables .vp-doc table { display: table; width: 100%; }
```

## Home page

These keys only work together with `layout: home`. The Markdown below the
frontmatter is shown under the feature cards. See the
[home page](../index.md) of these docs for a full example.

### hero

| Key | Effect |
| --- | --- |
| `name` | Large text in the brand color. |
| `text` | Large text below the name. |
| `tagline` | Smaller text below. |
| `image` | Picture next to the text. |
| `actions` | List of buttons. |

`name`, `text` and `tagline` may contain HTML.

Each action has `text`, `link` and an optional `theme`: `brand` (the default)
or `alt`. Links that start with `http` open in a new tab.

`image` is a path, an object with `src` and `alt`, or an object with a `light`
and a `dark` picture:

```yaml
hero:
  name: pypress
  text: Docs without a build step
  tagline: Markdown in, site out.
  image:
    light: /logo-light.svg
    dark: /logo-dark.svg
    alt: Logo
  actions:
    - { theme: brand, text: Get started, link: /user/guide }
    - { theme: alt, text: GitHub, link: https://github.com/ }
```

### features

A list of cards. The grid uses two, three or four columns, depending on the
number of cards.

| Key | Effect |
| --- | --- |
| `title` | Card title. HTML is allowed. |
| `details` | Card text, or a list of texts shown as bullet points. |
| `icon` | A [Lucide](https://lucide.dev/icons/) icon as `lucide:<name>`, an emoji or HTML, or an image like `hero.image`. |
| `link` | Makes the whole card a link. |
| `linkText` | Text with an arrow at the bottom of the card. |

```yaml
features:
  - icon: "lucide:zap"
    title: Live reload
    details: Pages update when you save.
  - icon: { src: /icons/search.svg, alt: Search }
    title: Search
    details:
      - Page titles
      - Headings
    link: /user/guide
    linkText: Learn more
```

The name is the one shown on [lucide.dev](https://lucide.dev/icons/), such as
`rocket` or `file-text`. The icons ship inside pypress, so they work offline.
An unknown name shows no icon and logs a warning.
