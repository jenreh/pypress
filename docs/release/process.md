---
type: release-process
sources:
  - taskfiles/Taskfile.release.yml
  - .github/workflows/05_publish_to_pypi.yml
  - .github/workflows/01_ci.yml
  - pyproject.toml
  - cliff.toml
  - scripts/check_commit_msg.py
  - .pre-commit-config.yaml
title: Release process
---

# Release process

## Steps
<!-- section: steps -->

Versions have the form `major.minor.patch`, and each release has a Git tag
`v<version>`.

```bash
task release:suggest
task release:build
```

`release:suggest` shows the next version and the release notes. Both come from the
Conventional Commits since the last tag (`git-cliff`, configured in `cliff.toml`):
a fix raises the patch part, a feature the minor part and a breaking change the
major part.

1. Check the [release checklist](#release-checklist).
2. Run `task release:build` and confirm the suggested version. To choose the part
   yourself, run `task release:build -- [major|minor|patch]`. The working tree
   must be clean.

   It bumps the version in `pyproject.toml` and the README badge, runs `uv sync`,
   commits `chore: release v<version>`, pushes and creates a GitHub release with
   the notes. The release creates the tag.
3. The published release starts the workflow `05_publish_to_pypi.yml`. It tests
   the package, checks that the tag matches the version, builds it and publishes it
   to PyPI with trusted publishing.
4. Check the workflow run and the new version on PyPI.

Release notes are not written by hand.

Pushing to the default branch needs the bypass of the ruleset described in
[BRANCHING.md](https://github.com/jenreh/pypress/blob/main/BRANCHING.md).

## Set up PyPI once

GitHub publishes without a password, as a
[trusted publisher](https://docs.pypi.org/trusted-publishers/). The package
`pypress-toolkit` needs an entry with these values:

| Field | Value |
| --- | --- |
| Owner and repository | `jenreh/pypress` |
| Workflow | `05_publish_to_pypi.yml` |
| Environment | `pypi` |

`pypress --version` reads the version of the installed package, so it follows
`pyproject.toml` after `uv sync`.

The CI workflow `01_ci.yml` runs on pull requests, on manual start and on pushes
to `main`.

TODO: confirm which branch releases are made from. The default branch of the
remote is `feature/pypress-v1`, while CI watches pushes to `main`.

## Commit messages
<!-- section: commit-messages -->

Every commit follows [Conventional Commits](https://www.conventionalcommits.org):
`<type>(<scope>)!: <summary>`, for example `fix(cli): show the version`. The types
are `build`, `chore`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor`, `revert`,
`style` and `test`. A breaking change has a `!` or a `BREAKING CHANGE: <text>` footer.

`scripts/check_commit_msg.py` checks this in the `commit-msg` hook, which `task init`
installs, and again in CI for pull requests and pushes to `main`.

## Release checklist
<!-- section: checklist -->

- Suggested version and release notes checked (`task release:suggest`)
- Documentation matches the released changes
- Tests pass for the release commit (link the CI run)
- Documentation audit has no open errors
- Git tag created
