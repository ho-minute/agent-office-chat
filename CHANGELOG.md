# Changelog

All notable changes to this project are documented here. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-14

### Added

- `@mention` task routing to locally installed AI agent CLIs, including
  `@all` and `@전체` fan-out with duplicate assignments removed.
- Local JSON task board with `todo` / `doing` / `done` statuses:
  `add`, `list`, `show`, and `status` commands with agent/status filters.
- JSON agent configuration with per-agent argv command, role description,
  and aliases (for example `@agy` for `@antigravity`).
- `run` command that executes the agent CLI without a shell, enforces a
  timeout, captures stdout/stderr/exit code onto the task, and supports
  `--dry-run` to print exactly what would execute.
- `init` command that writes an example config and an empty board.
- Standard-library `unittest` test suite; no runtime dependencies.
