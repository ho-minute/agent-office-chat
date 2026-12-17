# Contributing

Thanks for your interest in agent-office-chat. This is a small, early
project, so the most useful contributions right now are bug reports with a
reproduction, documentation fixes, and small, focused pull requests.

## Development setup

No dependencies are required beyond Python 3.11+.

```bash
git clone <your-fork-url>
cd agent-office-chat
python -m pip install -e .
```

## Running the tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Tests must not use the network and must not invoke real agent CLIs. Use a
harmless fake agent command (for example `python -c ...`) the way the
existing tests do.

## Pull requests

- Keep changes small and explain *why* in the PR description.
- Add or update tests for behavior changes.
- Keep the runtime dependency-free (standard library only) unless there is
  a strong reason not to.
- Never execute agent commands through a shell; argv lists only.
- Update `CHANGELOG.md` under `[Unreleased]`.

## Reporting bugs

Use the bug report issue template. Include your Python version, the exact
command you ran, what you expected, and what happened. Please redact task
prompts, agent output, and anything else private before posting.
