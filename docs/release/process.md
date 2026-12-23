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

1. Write the version section in the [changelog](./changelog.md) and commit it.
   The version bump refuses a working tree with uncommitted changes.
2. Check the [release checklist](#release-checklist).
3. Run the release task. The part is `major`, `minor` or `patch`, and `patch` is
   the default:

   ```bash
   task release:build -- patch
   ```

   It writes the release notes from the Conventional Commits since the last tag
   (`git-cliff`, configured in `cliff.toml`) and stops before any change when
   there are none.

   It then bumps the version in `pyproject.toml` and the README badge, runs `uv sync`,
   commits `chore: release v<version>`, pushes and creates a GitHub release with
   these notes. The release creates the tag.
4. The published release starts the workflow
   `05_publish_to_pypi.yml`. It builds the package and publishes it to PyPI with
   trusted publishing in the `pypi` environment.
5. Check the workflow run and the new version on PyPI.

`task release:publish` builds and uploads the package from your computer instead.
The workflow already publishes every GitHub release.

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

- Changelog section for the version written
- Version number chosen and set
- Documentation matches the released changes
- Tests pass for the release commit (link the CI run)
- Documentation audit has no open errors
- Git tag created
