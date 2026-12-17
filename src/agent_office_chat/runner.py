"""Running a task through a locally installed agent CLI.

Commands are executed with :func:`subprocess.run` using an argv list and
``shell=False``. The prompt is passed as a single argument; it is never
interpolated into a shell string.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone

from .board import Task
from .config import Agent
from .errors import RunError

PROMPT_PLACEHOLDER = "{prompt}"
DEFAULT_TIMEOUT_SECONDS = 600


@dataclass(frozen=True)
class RunResult:
    argv: list[str]
    prompt: str
    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool
    finished_at: str

    def to_dict(self) -> dict:
        return {
            "argv": self.argv,
            "prompt": self.prompt,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "timed_out": self.timed_out,
            "finished_at": self.finished_at,
        }


def build_prompt(agent: Agent, task: Task) -> str:
    """Build the role-aware prompt sent to the agent CLI."""
    lines = [f"You are @{agent.name}, one member of a small team of AI agents."]
    if agent.role:
        lines.append(f"Your role: {agent.role}")
    lines.append("")
    lines.append("Task:")
    lines.append(task.prompt_text)
    return "\n".join(lines)


def build_argv(agent: Agent, prompt: str) -> list[str]:
    """Substitute ``{prompt}`` into the configured argv list.

    If no argv element contains the placeholder, the prompt is appended
    as the final argument.
    """
    argv: list[str] = []
    substituted = False
    for part in agent.command:
        if PROMPT_PLACEHOLDER in part:
            substituted = True
            argv.append(part.replace(PROMPT_PLACEHOLDER, prompt))
        else:
            argv.append(part)
    if not substituted:
        argv.append(prompt)
    return argv


def run_task(
    agent: Agent, task: Task, timeout: float = DEFAULT_TIMEOUT_SECONDS
) -> RunResult:
    """Execute the agent command for ``task`` and capture its output.

    Raises RunError if the command cannot be started at all (for example
    the executable is not installed). A non-zero exit code or a timeout
    is reported in the returned RunResult instead of raising.
    """
    if timeout <= 0:
        raise RunError("Timeout must be a positive number of seconds.")
    prompt = build_prompt(agent, task)
    argv = build_argv(agent, prompt)
    try:
        completed = subprocess.run(
            argv,
            shell=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RunError(
            f"Command for agent @{agent.name} not found: {argv[0]!r}. "
            "Install that CLI or fix its 'command' in your config file."
        ) from exc
    except PermissionError as exc:
        raise RunError(
            f"Command for agent @{agent.name} is not executable: {argv[0]!r}."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        return RunResult(
            argv=argv,
            prompt=prompt,
            exit_code=None,
            stdout=_as_text(exc.stdout),
            stderr=_as_text(exc.stderr),
            timed_out=True,
            finished_at=_now(),
        )
    return RunResult(
        argv=argv,
        prompt=prompt,
        exit_code=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
        timed_out=False,
        finished_at=_now(),
    )


def _as_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
