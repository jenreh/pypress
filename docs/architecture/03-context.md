---
type: context
sources:
  - pypress/cli.py
  - pypress/server.py
  - pypress/build.py
  - .github/workflows/05_publish_to_pypi.yml
title: Context
---

# Context and scope

## Context
<!-- section: context -->

pypress runs on the author's computer or in a CI job. It reads one
[docs folder](./12-glossary.md#docs-folder) and either serves it over HTTP or
writes a [static site](./12-glossary.md#static-site).

![The author writes the docs folder and runs pypress, which serves it to the browser or builds a static site](../diagrams/context.svg)

pypress itself calls no external service. Pages may link to external images or
sites, and the browser loads those.

The package is published to PyPI as `pypress-toolkit`. See the
[release process](../release/process.md). How to host a static site is described
in [Deployment](../operations/deployment.md).
