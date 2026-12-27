---
sources:
  - pypress/config_file.py
  - pypress/index_file.py
  - pypress/index.py
  - pypress/theme.py
  - pypress/nav.py
title: Configuration
---

# Configuration

pypress has no environment variables of its own. Server settings are
[command line options](../api/cli.md#options). Site settings use two files in
your docs folder:

| File | Owner | Content |
| --- | --- | --- |
| `pypress.json` | you | Site config: title, nav bar, sidebar, logo, footer, extra CSS. |
| `.pypress/index.json` | pypress | Page index: titles, order and headings of all pages. |

When a docs folder has no `pypress.json`, pypress creates one at start. It
holds the site title, the nav bar and sidebar built from your folders, and a
footer. After
that the file is yours: edit it by hand. pypress changes it only to remove
[links to missing pages](#links-to-missing-pages).

pypress writes `.pypress/index.json` on every scan. It is a cache, so add
`.pypress/` to your `.gitignore`.

The two files come together like this each time pypress builds a page:

![Markdown files fill the page index, the index gives a generated config, pypress.json overrides it, and the result is the view of one page](../diagrams/config-and-index.svg)

## The site config

`pypress.json` has the same shape as a VitePress config. Site keys sit at the
top. The look of the theme goes into `themeConfig`:

```json
{
  "title": "My Docs",
  "titleTemplate": ":title - My Docs",
  "appearance": "dark",
  "markdown": {"lineNumbers": false},
  "styles": ["custom.css"],
  "themeConfig": {
    "logo": "/logo.svg",
    "nav": [
      {"text": "Guide", "link": "/guide/", "activeMatch": "^/guide/"},
      {"text": "More", "items": [{"text": "Changelog", "link": "/changelog"}]}
    ],
    "sidebar": {
      "/guide/": [
        {"text": "Basics", "items": [
          {"text": "Install", "link": "/guide/install"},
          {"text": "Quickstart", "link": "/guide/quickstart"}
        ]}
      ]
    },
    "socialLinks": [{"icon": "github", "link": "https://github.com/you/repo"}],
    "footer": {"message": "Released under the MIT License.", "copyright": "© 2026"},
    "outline": {"level": [2, 3], "label": "On this page"}
  }
}
```

### Site keys

| Key | Effect |
| --- | --- |
| `title` | Site title in the nav bar and the browser tab. Default: the `# Heading` of the root `index.md`. |
| `titleTemplate` | Browser tab title. `:title` is replaced by the page title. |
| `appearance` | `true` (default), `false` (light only), `"dark"`, `"force-dark"` or `"force-auto"`. |
| `markdown` | `lineNumbers` (default `true`) and `tableWrapper` (`{"before": …, "after": …}` HTML around tables). |
| `description` | Description of the site for search engines and link previews. A page can set its own. |
| `sitemap` | `{"hostname": "https://example.com/docs/"}`, the public URL of the site. See [Search engines and link previews](#search-engines-and-link-previews). |
| `head` | Extra tags for the `<head>` of every page. See [head](#head). |
| `styles` | CSS files, relative to the docs folder, loaded after the default theme. |
| `base` | Path the static site lives below, such as `"/my-repo/"`. Only `404.html` of [`--build`](./deployment.md#paths-and-the-404-page) uses it; all other links are relative. Default `"/"`. |

### themeConfig keys

| Key | Effect |
| --- | --- |
| `logo` | Image in the nav bar. A path, or `{"light": …, "dark": …, "alt": …}`. |
| `siteTitle` | Text next to the logo instead of `title`. `false` hides it. |
| `nav` | Links in the nav bar. `items` makes a dropdown. See [Navigation](#navigation). |
| `sidebar` | Sidebar links. A list, or an object keyed by path prefix. See [Navigation](#navigation). |
| `socialLinks` | Icons on the right of the nav bar. `icon` is a name such as `github`, `discord`, `x` or `{"svg": "…"}`. |
| `footer` | `message` and `copyright` lines at the bottom of pages without a sidebar, such as the home page. HTML is allowed. A new `pypress.json` has the site title and the year. |
| `outline` | Heading levels in "On this page": `2`, `[2, 3]`, `"deep"` or `{"level": …, "label": …}`. |
| `docFooter` | Labels of the previous and next links: `{"prev": "Back", "next": "Next"}`. `false` hides one. |

Labels of the theme can be changed with `sidebarMenuLabel`, `returnToTopLabel`,
`darkModeSwitchLabel` and `skipToContentLabel`.

## Search engines and link previews

Every page has the Open Graph and Twitter tags for its title, and for its
description when there is one. The description is the frontmatter `description`
of the page, else the `description` of the site.

Set the public URL of your site to add the parts that need full addresses:

```json
{
  "description": "What the project does, in one sentence.",
  "sitemap": {"hostname": "https://example.com/docs/"},
  "head": [
    ["meta", {"property": "og:image", "content": "/social-card.png"}]
  ]
}
```

- Each page gets a canonical URL (`<link rel="canonical">`) and `og:url`.
- [`--build`](../api/cli.md#options) also writes `sitemap.xml`. A `sitemap.xml`
  in your docs folder or in `public/` replaces it.

`--build` always writes a `robots.txt` that allows all crawlers, and names the
sitemap when `hostname` is set. Your own `robots.txt` in the docs folder or in
`public/` replaces it. Crawlers only read `robots.txt` at the root of a host, so
it has no effect for a site below a path.

Include the path in `hostname` when the site lives below one. All canonical URLs
start with it, whatever `base` says. So several published versions of the docs
can point to one of them.

### head

`head` has the VitePress shape: a list of `[tag, attributes]` or
`[tag, attributes, content]`. The tags are `meta`, `link`, `script`, `style` and
`noscript`. A page can add its own in the
[frontmatter](../api/frontmatter.md#description-and-head).

- A `meta` tag with the `name` or `property` of a generated tag replaces it, as
  does a `canonical` link. The page wins over the site.
- `href` and `src` that start with `/` work like other links to your files.
- `og:image` and `twitter:image` that start with `/` are completed with
  `hostname`. With an `og:image`, link previews use the large card.

## Navigation

Without `nav` and `sidebar`, pypress makes them from your folders:

- Each root page except `index.md` and each first level folder gets a link in
  the nav bar.
- Each first level folder gets its own sidebar. Deeper folders become groups.
- Root pages share the sidebar of `/`.

When you set `themeConfig.nav`, it replaces the generated nav bar. When you set
`themeConfig.sidebar`, it replaces the generated sidebar. You can set one and
keep the other generated.

The `pypress.json` that pypress creates already holds both, copied from your
folders. As in VitePress, a page you add later shows up in the nav bar or
sidebar only after you add its link there. Remove `nav` or `sidebar` to go back
to the generated one, which picks up new pages on its own.

### nav

Each item is a link or a dropdown:

```json
"nav": [
  {"text": "Guide", "link": "/guide/"},
  {"text": "Reference", "items": [
    {"text": "CLI", "link": "/reference/cli"},
    {"text": "Config", "link": "/reference/config"}
  ]}
]
```

`activeMatch` is a regular expression. The item is shown as active when the
page URL matches it, for example `"^/guide/"` for every page of the guide.

### sidebar

A list gives every page the same sidebar. An object picks a sidebar by the
most specific path prefix of the page:

```json
"sidebar": {
  "/guide/": [
    {"text": "Introduction", "items": [
      {"text": "What is it?", "link": "/guide/"},
      {"text": "Getting started", "link": "/guide/getting-started"}
    ]},
    {"text": "Advanced", "collapsed": true, "items": [
      {"text": "Plugins", "link": "/guide/plugins"}
    ]}
  ],
  "/reference/": [
    {"text": "Reference", "items": [{"text": "CLI", "link": "/reference/cli"}]}
  ]
}
```

- `items` nests links up to five levels deep.
- `collapsed` makes a group foldable. `false` starts it open, `true` closed.
- `base` is put in front of the links of a group.
- The previous and next links at the bottom of a page follow the sidebar order.

### Links to missing pages

When a page is deleted while pypress runs, its links leave the nav bar and the
sidebar at once. The file stays as it is, so the links come back if the page does,
for example after a branch switch.

At the next start, also with `--build` and `--index-only`, pypress removes such
links from `pypress.json`, together with groups that end up empty, and logs them.
This covers every `nav` and `sidebar` link that starts with `/` and has no page or
file in the docs folder. To keep a link to something else on the same host, give
the item a `target`, such as `"target": "_self"`.

### Changes

pypress reads `pypress.json` at start and again when you save it, unless live
reload is off. Open pages reload. A file that is not valid JSON is logged as a warning and the defaults
are used until you fix it.

## The page index

`.pypress/index.json` lists every page with its title, order and `##` / `###`
headings. The nav bar, the sidebar and search use it.

- Root pages are `page` entries. Each first level folder is a `section`.
- Each page carries the modification time and size of its file. On the next
  scan pypress parses only the files that changed. The rest comes from the
  index.
- The file is written only when its content changed. The write is atomic.
- A broken or deleted index is rebuilt.

Set page titles and order in the [frontmatter](../api/frontmatter.md#index-keys) of
the page, not in the index.

### Defaults

- Page title: frontmatter `title`, else the first `# Heading`, else the file
  name in title case.
- Section title: the folder name in title case. Names of up to three letters,
  such as `api` or `ogm`, are written in capitals.
- Order: frontmatter `order`, else `index.md` first, then alphabetical.

## Old pypress.json files

Earlier versions kept the index and a `theme` block in `pypress.json`. pypress
converts such a file once at start: `title` stays, the `theme` keys move to the
site keys and `themeConfig`, and the page list is dropped. Titles and order you
set in the old file are lost; set them in the frontmatter or in `sidebar`.
