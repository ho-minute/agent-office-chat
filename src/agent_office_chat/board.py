"""The local JSON task board.

The board is a single JSON file::

    {
      "version": 1,
      "tasks": [
        {
          "id": "t-0001",
          "agent": "codex",
          "message": "@codex fix the parser",
          "prompt_text": "fix the parser",
          "status": "todo",
          "created_at": "2026-01-01T00:00:00+00:00",
          "updated_at": "2026-01-01T00:00:00+00:00",
          "result": null
        }
      ]
    }

Writes are atomic (write to a temp file, then rename) so an interrupted
run does not corrupt the board.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .errors import BoardError

STATUSES = ("todo", "doing", "done")
BOARD_VERSION = 1


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Task:
    id: str
    agent: str
    message: str
    prompt_text: str
    status: str = "todo"
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    result: dict | None = None

    def touch(self) -> None:
        self.updated_at = _now()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: object) -> "Task":
        if not isinstance(data, dict):
            raise BoardError("Each task in the board file must be a JSON object.")
        required = {"id", "agent", "message", "prompt_text", "status"}
        missing = required - set(data)
        if missing:
            raise BoardError(f"Task is missing fields: {', '.join(sorted(missing))}.")
        if data["status"] not in STATUSES:
            raise BoardError(
                f"Task {data.get('id')!r} has invalid status {data['status']!r}; "
                f"expected one of {', '.join(STATUSES)}."
            )
        return cls(
            id=str(data["id"]),
            agent=str(data["agent"]),
            message=str(data["message"]),
            prompt_text=str(data["prompt_text"]),
            status=str(data["status"]),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
            result=data.get("result"),
        )


class Board:
    """An in-memory task board backed by a JSON file."""

    def __init__(self, path: str | Path, tasks: list[Task] | None = None) -> None:
        self.path = Path(path)
        self.tasks: list[Task] = tasks if tasks is not None else []

    @classmethod
    def load(cls, path: str | Path) -> "Board":
        """Load a board file; a missing file means an empty board."""
        board_path = Path(path)
        if not board_path.is_file():
            return cls(board_path)
        try:
            data = json.loads(board_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise BoardError(f"Board file {board_path} is not valid JSON: {exc}") from exc
        except OSError as exc:
            raise BoardError(f"Could not read board file {board_path}: {exc}") from exc
        if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
            raise BoardError(
                f"Board file {board_path} must be a JSON object with a 'tasks' list."
            )
        return cls(board_path, [Task.from_dict(item) for item in data["tasks"]])

    def save(self) -> None:
        payload = {
            "version": BOARD_VERSION,
            "tasks": [task.to_dict() for task in self.tasks],
        }
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=str(self.path.parent), prefix=self.path.name + ".", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.replace(tmp_name, self.path)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    def _next_id(self) -> str:
        highest = 0
        for task in self.tasks:
            if task.id.startswith("t-"):
                try:
                    highest = max(highest, int(task.id[2:]))
                except ValueError:
                    continue
        return f"t-{highest + 1:04d}"

    def add(self, agent: str, message: str, prompt_text: str) -> Task:
        task = Task(
            id=self._next_id(),
            agent=agent,
            message=message,
            prompt_text=prompt_text,
        )
        self.tasks.append(task)
        return task

    def get(self, task_id: str) -> Task:
        for task in self.tasks:
            if task.id == task_id:
                return task
        raise BoardError(
            f"No task with id {task_id!r}. Run 'agent-office-chat list' to see tasks."
        )

    def set_status(self, task_id: str, status: str) -> Task:
        if status not in STATUSES:
            raise BoardError(
                f"Invalid status {status!r}; expected one of {', '.join(STATUSES)}."
            )
        task = self.get(task_id)
        task.status = status
        task.touch()
        return task

    def filter(
        self, agent: str | None = None, status: str | None = None
    ) -> list[Task]:
        tasks = self.tasks
        if agent is not None:
            tasks = [task for task in tasks if task.agent == agent]
        if status is not None:
            if status not in STATUSES:
                raise BoardError(
                    f"Invalid status {status!r}; expected one of {', '.join(STATUSES)}."
                )
            tasks = [task for task in tasks if task.status == status]
        return tasks
