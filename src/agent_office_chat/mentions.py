"""@mention parsing for task messages.

Supported forms:

- ``@codex fix the parser`` — assign to one agent.
- ``@codex @claude look at this`` — assign to several agents.
- ``@all review the release`` / ``@전체 릴리스 검토해줘`` — assign to
  every configured agent.

Duplicate assignments are removed, so ``@all @codex`` assigns Codex once.
"""

from __future__ import annotations

import re

from .config import ALL_MENTIONS, Config
from .errors import MentionError

# A mention is an @ at the start of the message or after whitespace,
# followed by an ASCII agent name or the Korean word for "everyone".
_MENTION_RE = re.compile(r"(?<!\S)@([A-Za-z][A-Za-z0-9_-]*|전체)")


def find_mentions(message: str) -> list[str]:
    """Return the raw mention tokens in a message, in order of appearance."""
    return [match.group(1) for match in _MENTION_RE.finditer(message)]


def parse_mentions(message: str, config: Config) -> list[str]:
    """Resolve the mentions in ``message`` to canonical agent names.

    ``@all`` and ``@전체`` expand to every configured agent (in config
    order, at the position where the mention appears). The result is
    de-duplicated while preserving first-appearance order.

    Raises MentionError if there is no mention or a mention names an
    agent that is not configured.
    """
    tokens = find_mentions(message)
    if not tokens:
        known = ", ".join(f"@{name}" for name in config.agent_names)
        raise MentionError(
            f"No @mention found. Mention an agent ({known}), "
            "or use @all / @전체 for everyone."
        )

    assignees: list[str] = []
    for token in tokens:
        lowered = token.lower()
        if lowered in ALL_MENTIONS:
            candidates = config.agent_names
        else:
            resolved = config.resolve(lowered)
            if resolved is None:
                known = ", ".join(f"@{name}" for name in config.agent_names)
                raise MentionError(
                    f"Unknown agent @{token}. Configured agents: {known}. "
                    "Use @all / @전체 for everyone."
                )
            candidates = [resolved]
        for candidate in candidates:
            if candidate not in assignees:
                assignees.append(candidate)
    return assignees


def strip_mentions(message: str) -> str:
    """Return the message text with mention tokens removed.

    Whitespace left behind is collapsed. If nothing remains, the original
    message is returned unchanged so the task still has a prompt.
    """
    stripped = _MENTION_RE.sub("", message)
    collapsed = " ".join(stripped.split())
    return collapsed or message.strip()
