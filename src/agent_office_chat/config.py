"""Agent configuration loading and validation.

The configuration is a JSON file shaped like::

    {
      "agents": {
        "codex": {
          "command": ["codex", "exec", "{prompt}"],
          "role": "Implementation",
          "aliases": []
        }
      }
    }

``command`` is an argv list. It is executed directly, without a shell.
The literal string ``{prompt}`` inside any argv element is replaced with
the task prompt; if no element contains it, the prompt is appended as the
final argument.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .errors import ConfigError

#: Mentions that always mean "every configured agent".
ALL_MENTIONS = ("all", "전체")

#: Built-in aliases, applied only when the target agent is configured.
BUILTIN_ALIASES = {"agy": "antigravity"}

_AGENT_KEYS = {"command", "role", "aliases"}


@dataclass(frozen=True)
class Agent:
    """One configured AI agent CLI."""

    name: str
    command: tuple[str, ...]
    role: str = ""
    aliases: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class Config:
    """Validated configuration: an ordered mapping of agent name to Agent."""

    agents: dict[str, Agent]

    @property
    def agent_names(self) -> list[str]:
        return list(self.agents)

    def alias_map(self) -> dict[str, str]:
        """Return alias -> canonical agent name, including built-in aliases."""
        aliases: dict[str, str] = {}
        for alias, target in BUILTIN_ALIASES.items():
            if target in self.agents:
                aliases[alias] = target
        for agent in self.agents.values():
            for alias in agent.aliases:
                aliases[alias] = agent.name
        return aliases

    def resolve(self, name: str) -> str | None:
        """Resolve an agent name or alias to the canonical name, if known."""
        lowered = name.lower()
        if lowered in self.agents:
            return lowered
        return self.alias_map().get(lowered)


def _validate_agent(name: str, raw: object) -> Agent:
    if not isinstance(name, str) or not name.strip():
        raise ConfigError("Agent names must be non-empty strings.")
    normalized = name.strip().lower()
    if normalized in ALL_MENTIONS:
        raise ConfigError(
            f"Agent name {name!r} is reserved: @{normalized} means every agent."
        )
    if not isinstance(raw, dict):
        raise ConfigError(f"Agent {name!r} must be a JSON object.")
    unknown_keys = set(raw) - _AGENT_KEYS
    if unknown_keys:
        raise ConfigError(
            f"Agent {name!r} has unknown keys: {', '.join(sorted(unknown_keys))}. "
            f"Allowed keys: {', '.join(sorted(_AGENT_KEYS))}."
        )
    command = raw.get("command")
    if (
        not isinstance(command, list)
        or not command
        or not all(isinstance(part, str) and part for part in command)
    ):
        raise ConfigError(
            f"Agent {name!r} needs a non-empty 'command' list of strings, "
            'for example ["codex", "exec", "{prompt}"].'
        )
    role = raw.get("role", "")
    if not isinstance(role, str):
        raise ConfigError(f"Agent {name!r}: 'role' must be a string.")
    aliases = raw.get("aliases", [])
    if not isinstance(aliases, list) or not all(
        isinstance(alias, str) and alias.strip() for alias in aliases
    ):
        raise ConfigError(f"Agent {name!r}: 'aliases' must be a list of strings.")
    return Agent(
        name=normalized,
        command=tuple(command),
        role=role,
        aliases=tuple(alias.strip().lower() for alias in aliases),
    )


def parse_config(data: object) -> Config:
    """Validate already-decoded JSON data and return a Config."""
    if not isinstance(data, dict):
        raise ConfigError("Configuration must be a JSON object.")
    unknown_keys = set(data) - {"agents"}
    if unknown_keys:
        raise ConfigError(
            f"Unknown top-level keys: {', '.join(sorted(unknown_keys))}. "
            "Only 'agents' is supported."
        )
    raw_agents = data.get("agents")
    if not isinstance(raw_agents, dict) or not raw_agents:
        raise ConfigError(
            "Configuration needs a non-empty 'agents' object mapping "
            "agent names to their command settings."
        )
    agents: dict[str, Agent] = {}
    for name, raw in raw_agents.items():
        agent = _validate_agent(name, raw)
        if agent.name in agents:
            raise ConfigError(f"Duplicate agent name after normalization: {agent.name!r}.")
        agents[agent.name] = agent

    # Aliases must not shadow a real agent or another alias.
    seen_aliases: dict[str, str] = {}
    for agent in agents.values():
        for alias in agent.aliases:
            if alias in agents:
                raise ConfigError(
                    f"Alias {alias!r} of agent {agent.name!r} shadows a configured agent."
                )
            if alias in ALL_MENTIONS:
                raise ConfigError(f"Alias {alias!r} is reserved for every agent.")
            if alias in seen_aliases and seen_aliases[alias] != agent.name:
                raise ConfigError(
                    f"Alias {alias!r} is claimed by both "
                    f"{seen_aliases[alias]!r} and {agent.name!r}."
                )
            seen_aliases[alias] = agent.name
    return Config(agents=agents)


def load_config(path: str | Path) -> Config:
    """Load and validate a configuration file."""
    config_path = Path(path)
    if not config_path.is_file():
        raise ConfigError(
            f"Config file not found: {config_path}. "
            "Run 'agent-office-chat init' to create one."
        )
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Config file {config_path} is not valid JSON: {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"Could not read config file {config_path}: {exc}") from exc
    return parse_config(data)


def example_config() -> dict:
    """Return the example configuration written by ``init``.

    The commands are placeholders: adjust them to match the agent CLIs
    actually installed (and logged in) on your machine.
    """
    return {
        "agents": {
            "codex": {
                "command": ["codex", "exec", "{prompt}"],
                "role": "Implementation: write and change code.",
            },
            "claude": {
                "command": ["claude", "-p", "{prompt}"],
                "role": "Review: check designs, diffs, and risks.",
            },
            "antigravity": {
                "command": ["agy", "{prompt}"],
                "role": "Alternative approach: propose a second way to solve it.",
                "aliases": ["agy"],
            },
            "muse": {
                "command": ["muse", "{prompt}"],
                "role": "Synthesis: combine the other agents' answers.",
            },
        }
    }
