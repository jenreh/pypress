---
sources:
  - pyproject.toml
  - Taskfile.dist.yml
title: Installation
---

# Installation

## Requirements

pypress needs Python 3.14 or newer.

## Install the tool

The package on PyPI is called `pypress-toolkit`, and the command it installs is
`pypress`:

```bash
uv tool install pypress-toolkit
```

## Run without installing

```bash
uvx --from pypress-toolkit pypress docs
```

## Run from a checkout

To work on pypress itself, install [`uv`](https://docs.astral.sh/uv/) and
[`task`](https://taskfile.dev/), then set up the project:

```bash
task init
```

Serve the docs of the project:

```bash
task serve-docs
```
