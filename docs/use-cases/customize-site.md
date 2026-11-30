---
type: use-case
sources:
  - pypress/config_file.py
  - pypress/theme.py
title: Customize the site
---

# Customize the site

## Actor
<!-- section: actor -->

The person who maintains a documentation folder.

## Goal
<!-- section: goal -->

Give the site its own title, navigation and look.

## Preconditions
<!-- section: preconditions -->

- pypress is installed.
- The docs folder has at least one Markdown file.

## Main flow
<!-- section: main-flow -->

1. The maintainer starts pypress.
2. pypress creates `pypress.json` if it is missing.
3. The maintainer edits the file and saves it.
4. pypress reads the file again, and open pages reload.

## Alternative flows
<!-- section: alternative-flows -->

- Step 2, the file has the format of an earlier version: pypress converts it once.
- Step 4, the file is not valid JSON: pypress logs a warning and uses the
  defaults.

## Result
<!-- section: result -->

The site shows the settings from `pypress.json`.

## Glossary
<!-- section: glossary -->

[Site config](../architecture/12-glossary.md#site-config),
[Default theme](../architecture/12-glossary.md#default-theme)
