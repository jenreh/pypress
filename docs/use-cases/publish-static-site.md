---
type: use-case
sources:
  - pypress/build.py
  - pypress/cli.py
title: Publish a static site
---

# Publish a static site

## Actor
<!-- section: actor -->

The person or CI job that publishes the docs.

## Goal
<!-- section: goal -->

Get the docs as static files that work without a running pypress server.

## Preconditions
<!-- section: preconditions -->

- pypress is installed.
- The output folder is new, empty or the result of an earlier build.

## Main flow
<!-- section: main-flow -->

1. The publisher runs pypress with `--build` and an output folder.
2. pypress writes one HTML file per page, the assets and the search index.
3. The publisher copies the folder to a web server, or opens it from disk.

## Alternative flows
<!-- section: alternative-flows -->

- Step 1, the output folder holds other files, or is or contains the docs folder:
  pypress logs an error and exits.
- Step 2, there is no `index.md`: pypress writes a home page that lists all pages.

## Result
<!-- section: result -->

The output folder holds a [static site](../architecture/12-glossary.md#static-site)
with relative links.

## Glossary
<!-- section: glossary -->

[Static site](../architecture/12-glossary.md#static-site),
[Layout shell](../architecture/12-glossary.md#layout-shell)
