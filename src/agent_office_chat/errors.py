"""Exceptions raised by agent-office-chat."""


class OfficeChatError(Exception):
    """Base class for user-facing errors."""


class ConfigError(OfficeChatError):
    """The agent configuration file is missing or invalid."""


class BoardError(OfficeChatError):
    """The task board file is invalid or a task was not found."""


class MentionError(OfficeChatError):
    """A task message contains no mention or an unknown mention."""


class RunError(OfficeChatError):
    """An agent command could not be executed."""
