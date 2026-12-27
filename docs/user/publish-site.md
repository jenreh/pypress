---
type: user-task
sources:
  - pypress/build.py
  - pypress/cli.py
title: Publish a static site
---

# Publish a static site

## Goal
<!-- section: goal -->

You write your docs as static files that a web server can host, or that you open
from disk. This is the use case
[Publish a static site](../use-cases/publish-static-site.md).

## Steps
<!-- section: steps -->

1. Run pypress with `--build` and an output folder:

   ```bash
   pypress docs --build site
   ```

2. Open `site/index.html` in a browser to check the result.
3. Host the folder. See [Deployment](../operations/deployment.md).

For search engines, set `sitemap.hostname` to the public URL of the site. The
build then adds canonical URLs and writes `sitemap.xml`. See
[Search engines and link previews](../operations/configuration.md#search-engines-and-link-previews).

pypress empties the output folder before each build. It only does this when the
folder came from an earlier build.

## llms.txt
<!-- section: llms-txt -->

Add `--llms-txt` to give language models a plain text overview of your docs, in
the [llms.txt](https://llmstxt.org/) format:

```bash
pypress docs --build site --llms-txt
```

The build then writes `site/llms.txt` and copies every page as Markdown next to
its HTML file. `llms.txt` holds the site title, the `description` from
`pypress.json`, and one list of links per folder. A page's `description` from its
frontmatter follows its link. The links are full URLs when `sitemap.hostname` is
set, else relative. An `llms.txt` in your docs folder or in `public/` replaces the
generated one.

## Result
<!-- section: result -->

The log shows `Built <number> pages into <folder>`. `guide/setup.md` became
`site/guide/setup.html`, and `guide/index.md` became `site/guide/index.html`.
The browser still renders the Markdown, so the pages need JavaScript. Live
reload is off.

## If something goes wrong

- `Cannot build: ... is not empty and was not built by pypress`: choose a new or
  empty folder.
- `Cannot build: ... is the docs folder or contains it`: choose an output folder
  that does not hold your docs.
