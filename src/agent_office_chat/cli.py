"""Command-line interface for agent-office-chat."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .board import STATUSES, Board, Task
from .config import Config, example_config, load_config
from .errors import OfficeChatError
from .mentions import parse_mentions, strip_mentions
from .runner import DEFAULT_TIMEOUT_SECONDS, build_argv, build_prompt, run_task

DEFAULT_CONFIG_PATH = "agent-office-chat.config.json"
DEFAULT_BOARD_PATH = "agent-office-chat.board.json"


def _add_global_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG_PATH,
        help=f"agent config file (default: {DEFAULT_CONFIG_PATH})",
    )
    parser.add_argument(
        "--board",
        default=DEFAULT_BOARD_PATH,
        help=f"task board file (default: {DEFAULT_BOARD_PATH})",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-office-chat",
        description=(
            "Route @mention tasks to locally installed AI agent CLIs "
            "and track them on a local JSON board."
        ),
    )
    _add_global_options(parser)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser(
        "init", help="write an example config and an empty board"
    )
    init_parser.add_argument(
        "--force", action="store_true", help="overwrite existing files"
    )

    subparsers.add_parser("agents", help="list configured agents")

    add_parser = subparsers.add_parser(
        "add", help='add a task, e.g. add "@codex fix the parser"'
    )
    add_parser.add_argument("message", help="task message containing an @mention")

    list_parser = subparsers.add_parser("list", help="list tasks on the board")
    list_parser.add_argument("--agent", help="only tasks for this agent")
    list_parser.add_argument("--status", choices=STATUSES, help="only tasks with this status")
    list_parser.add_argument("--json", action="store_true", help="print JSON")

    show_parser = subparsers.add_parser("show", help="show one task in detail")
    show_parser.add_argument("task_id")
    show_parser.add_argument("--json", action="store_true", help="print JSON")

    status_parser = subparsers.add_parser("status", help="change a task's status")
    status_parser.add_argument("task_id")
    status_parser.add_argument("status", choices=STATUSES)

    run_parser = subparsers.add_parser("run", help="run a task with its agent CLI")
    run_parser.add_argument("task_id")
    run_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print exactly what would run, without executing anything",
    )
    run_parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"seconds before the agent command is stopped (default: {DEFAULT_TIMEOUT_SECONDS})",
    )
    return parser


def _format_task_line(task: Task) -> str:
    return f"{task.id}  [{task.status:<5}]  @{task.agent:<12}  {task.prompt_text}"


def _print_task_detail(task: Task) -> None:
    print(f"id:          {task.id}")
    print(f"agent:       @{task.agent}")
    print(f"status:      {task.status}")
    print(f"message:     {task.message}")
    print(f"task:        {task.prompt_text}")
    print(f"created_at:  {task.created_at}")
    print(f"updated_at:  {task.updated_at}")
    if task.result:
        result = task.result
        print(f"exit_code:   {result.get('exit_code')}")
        print(f"timed_out:   {result.get('timed_out')}")
        print(f"finished_at: {result.get('finished_at')}")
        if result.get("stdout"):
            print("--- stdout ---")
            print(result["stdout"], end="" if result["stdout"].endswith("\n") else "\n")
        if result.get("stderr"):
            print("--- stderr ---")
            print(result["stderr"], end="" if result["stderr"].endswith("\n") else "\n")


def _cmd_init(args: argparse.Namespace) -> int:
    config_path = Path(args.config)
    board_path = Path(args.board)
    for path in (config_path, board_path):
        if path.exists() and not args.force:
            raise OfficeChatError(
                f"{path} already exists. Pass --force to overwrite it."
            )
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps(example_config(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    Board(board_path).save()
    print(f"Wrote example config: {config_path}")
    print(f"Wrote empty board:    {board_path}")
    print("Edit the config so each command matches an agent CLI installed")
    print("and logged in on this machine, then try:")
    print('  agent-office-chat add "@codex summarize the README"')
    print("  agent-office-chat list")
    print("  agent-office-chat run t-0001 --dry-run")
    return 0


def _cmd_agents(config: Config) -> int:
    for agent in config.agents.values():
        aliases = f" (aliases: {', '.join('@' + a for a in agent.aliases)})" if agent.aliases else ""
        print(f"@{agent.name}{aliases}")
        if agent.role:
            print(f"  role:    {agent.role}")
        print(f"  command: {json.dumps(list(agent.command), ensure_ascii=False)}")
    return 0


def _cmd_add(args: argparse.Namespace, config: Config, board: Board) -> int:
    assignees = parse_mentions(args.message, config)
    prompt_text = strip_mentions(args.message)
    created = [board.add(agent, args.message, prompt_text) for agent in assignees]
    board.save()
    for task in created:
        print(f"Added {_format_task_line(task)}")
    return 0


def _cmd_list(args: argparse.Namespace, config: Config, board: Board) -> int:
    agent_filter = None
    if args.agent:
        agent_filter = config.resolve(args.agent.lstrip("@"))
        if agent_filter is None:
            known = ", ".join(f"@{name}" for name in config.agent_names)
            raise OfficeChatError(f"Unknown agent {args.agent!r}. Configured agents: {known}.")
    tasks = board.filter(agent=agent_filter, status=args.status)
    if args.json:
        print(json.dumps([task.to_dict() for task in tasks], ensure_ascii=False, indent=2))
    elif not tasks:
        print("No tasks.")
    else:
        for task in tasks:
            print(_format_task_line(task))
    return 0


def _cmd_show(args: argparse.Namespace, board: Board) -> int:
    task = board.get(args.task_id)
    if args.json:
        print(json.dumps(task.to_dict(), ensure_ascii=False, indent=2))
    else:
        _print_task_detail(task)
    return 0


def _cmd_status(args: argparse.Namespace, board: Board) -> int:
    task = board.set_status(args.task_id, args.status)
    board.save()
    print(_format_task_line(task))
    return 0


def _cmd_run(args: argparse.Namespace, config: Config, board: Board) -> int:
    task = board.get(args.task_id)
    agent = config.agents.get(task.agent)
    if agent is None:
        known = ", ".join(f"@{name}" for name in config.agent_names)
        raise OfficeChatError(
            f"Task {task.id} is assigned to @{task.agent}, which is not in the "
            f"current config. Configured agents: {known}."
        )

    if args.dry_run:
        prompt = build_prompt(agent, task)
        argv = build_argv(agent, prompt)
        print(f"task:    {task.id} (@{agent.name})")
        print(f"timeout: {args.timeout:g}s")
        print("argv (executed directly, no shell):")
        print(json.dumps(argv, ensure_ascii=False, indent=2))
        print("prompt:")
        print(prompt)
        print("Dry run: nothing was executed and the board was not changed.")
        return 0

    board.set_status(task.id, "doing")
    board.save()
    try:
        result = run_task(agent, task, timeout=args.timeout)
    except OfficeChatError:
        # The command never started; make the task retryable again.
        board.set_status(task.id, "todo")
        board.save()
        raise

    task.result = result.to_dict()
    task.touch()
    if result.timed_out:
        board.set_status(task.id, "todo")
        board.save()
        print(
            f"Task {task.id} (@{agent.name}) timed out after {args.timeout:g}s "
            "and was moved back to todo.",
            file=sys.stderr,
        )
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        return 1
    if result.exit_code != 0:
        board.set_status(task.id, "todo")
        board.save()
        print(
            f"Task {task.id} (@{agent.name}) failed with exit code "
            f"{result.exit_code} and was moved back to todo.",
            file=sys.stderr,
        )
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.stderr:
            print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
        return 1

    board.set_status(task.id, "done")
    board.save()
    print(f"Task {task.id} (@{agent.name}) done.")
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            return _cmd_init(args)
        config = load_config(args.config)
        board = Board.load(args.board)
        if args.command == "agents":
            return _cmd_agents(config)
        if args.command == "add":
            return _cmd_add(args, config, board)
        if args.command == "list":
            return _cmd_list(args, config, board)
        if args.command == "show":
            return _cmd_show(args, board)
        if args.command == "status":
            return _cmd_status(args, board)
        if args.command == "run":
            return _cmd_run(args, config, board)
        parser.error(f"unknown command {args.command!r}")
        return 2
    except OfficeChatError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
