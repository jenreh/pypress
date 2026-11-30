---
type: glossary
sources:
  - pypress/models.py
  - pypress/config_file.py
  - pypress/index_file.py
title: Glossary
outline: [2, 3]
---

# Glossary

## Terms
<!-- section: terms -->

### Default theme

The vendored third party documentation theme: its CSS, fonts and markup
structure. pypress adds its own colours.

### Docs folder

The folder with Markdown files that pypress is started with.

### Layout shell

The HTML of one page without rendered Markdown: nav bar, sidebar, footer and the
raw Markdown for the browser.

### Live reload

The open page updates after a file in the docs folder was saved.

### Page index

The generated file `.pypress/index.json` with titles, order and headings of all
pages. It is a cache.

### Section

A first level folder of the docs folder, with all pages below it.

### Site config

The user's file `pypress.json` in the docs folder.

### Slug

The id of a heading, made from its text.

### Static site

The folder written by `--build`: HTML files and assets that need no pypress
server.
