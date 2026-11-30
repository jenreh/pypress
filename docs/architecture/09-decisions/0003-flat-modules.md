---
type: adr
sources:
  - pypress/*.py
title: 0003. Flat modules instead of hexagonal layers
---

# 0003. Flat modules instead of hexagonal layers

## Status
<!-- section: status -->

Accepted, 2026-11-26.

## Context
<!-- section: context -->

The project template asked for hexagonal layers. For a small command line tool
that was judged too much.

## Decision
<!-- section: decision -->

The package uses flat modules with one job each. Pure modules hold parsing,
merging and slug logic and do no I/O. I/O stays in modules at the edges. There
are no Protocols, base classes, registries or config objects unless two real
users exist.

## Consequences
<!-- section: consequences -->

- Logic can be tested without fakes.
- The one-way dependency direction is a rule that reviews have to keep; the
  folder layout does not enforce it.
- The current modules are listed in [Building blocks](../05-building-blocks.md).
