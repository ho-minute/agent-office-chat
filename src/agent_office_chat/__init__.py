"""agent-office-chat: route @mention tasks to local AI agent CLIs."""

from .board import Board, Task
from .config import Agent, Config, load_config, parse_config
from .errors import BoardError, ConfigError, MentionError, OfficeChatError, RunError
from .mentions import find_mentions, parse_mentions, strip_mentions
from .runner import RunResult, build_argv, build_prompt, run_task

__version__ = "0.1.0"

__all__ = [
    "Agent",
    "Board",
    "BoardError",
    "Config",
    "ConfigError",
    "MentionError",
    "OfficeChatError",
    "RunError",
    "RunResult",
    "Task",
    "__version__",
    "build_argv",
    "build_prompt",
    "find_mentions",
    "load_config",
    "parse_config",
    "parse_mentions",
    "run_task",
    "strip_mentions",
]
