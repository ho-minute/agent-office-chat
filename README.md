# agent-office-chat

Route `@mention` tasks to the AI agent CLIs already installed on your
machine — Codex, Claude, Antigravity, or any command you configure — and
track them on a small local task board.

```bash
agent-office-chat add "@codex implement a --json flag for the list command"
agent-office-chat add "@claude review that diff for risks"
agent-office-chat add "@all review the release notes before we tag v0.2"
agent-office-chat list
agent-office-chat run t-0001 --dry-run   # see exactly what would execute
agent-office-chat run t-0001             # run it with your local Codex login
```

> **Project status: early v0.1.** This is a new, small project. It works
> and is tested, but it has no established user base yet, and its interface
> may still change. Bug reports and small pull requests are welcome.

## Why

If you use more than one coding agent, you probably already divide work by
instinct: one implements, one reviews, one proposes an alternative, one
summarizes. agent-office-chat makes that division explicit and trackable
without any server, account, or API key of its own:

- **Your logins, your machine.** Each agent runs through its own CLI,
  exactly as if you had typed the command yourself.
- **One assignee by default.** `@all` (or `@전체`) fans out to everyone,
  with duplicate assignments removed — reserve it for important or
  contested decisions.
- **A board you can read.** Tasks, statuses, prompts, and captured output
  live in one plain JSON file.
- **No dependencies.** Python 3.11+ standard library only.

## Install

From a source checkout:

```bash
git clone <repository-url>
cd agent-office-chat
python -m pip install .
# or, isolated:
pipx install .
```

For development:

```bash
python -m pip install -e .
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Quickstart

```bash
# 1. Create an example config and an empty board in the current directory
agent-office-chat init

# 2. Edit agent-office-chat.config.json so each command matches an agent
#    CLI that is installed and logged in on your machine.

# 3. Add tasks with @mentions
agent-office-chat add "@codex summarize the README"
agent-office-chat add "@전체 릴리스 노트 검토해줘"

# 4. Look at the board
agent-office-chat list
agent-office-chat list --agent codex --status todo
agent-office-chat show t-0001

# 5. Dry-run first: prints the exact argv and prompt, executes nothing
agent-office-chat run t-0001 --dry-run

# 6. Run for real; output and exit code are stored on the task
agent-office-chat run t-0001
agent-office-chat show t-0001
```

Default file names are `agent-office-chat.config.json` and
`agent-office-chat.board.json` in the current directory. Override them
with `--config` and `--board` before the subcommand:

```bash
agent-office-chat --config ~/my-agents.json --board ~/my-board.json list
```

## Mention syntax

| Message | Assigned to |
| --- | --- |
| `@codex fix the parser` | Codex only |
| `@codex @claude look at this` | Codex and Claude, one task each |
| `@all review the release` | Every configured agent |
| `@전체 릴리스 검토해줘` | Every configured agent |
| `@all @codex review` | Everyone, Codex still only once |
| `@agy try another way` | Antigravity (via its `agy` alias) |

Unknown mentions are rejected with an error listing the configured
agents, so a typo never silently drops a task.

## Configuration

```json
{
  "agents": {
    "codex": {
      "command": ["codex", "exec", "{prompt}"],
      "role": "Implementation: write and change code."
    },
    "claude": {
      "command": ["claude", "-p", "{prompt}"],
      "role": "Review: check designs, diffs, and risks."
    },
    "antigravity": {
      "command": ["agy", "{prompt}"],
      "role": "Alternative approach: propose a second way to solve it.",
      "aliases": ["agy"]
    },
    "muse": {
      "command": ["muse", "{prompt}"],
      "role": "Synthesis: combine the other agents' answers."
    }
  }
}
```

- `command` (required): an argv list. It is executed **directly, without
  a shell**. The string `{prompt}` inside any element is replaced with
  the task prompt; if no element contains it, the prompt is appended as
  the final argument.
- `role` (optional): included in the prompt so each agent knows its job.
- `aliases` (optional): extra mention names for the agent.

The shipped commands are placeholders — adjust the flags to match the
agent CLIs actually installed on your machine. See
[`examples/config.example.json`](examples/config.example.json) and
[`examples/sample-tasks.md`](examples/sample-tasks.md).

## How `run` behaves

1. The task moves to `doing` and the board is saved.
2. The agent command runs with a timeout (`--timeout`, default 600s).
   Stdout, stderr, and the exit code are captured.
3. On success (exit code 0) the task moves to `done` with the result
   stored on it. On a non-zero exit or a timeout, the result is still
   stored and the task returns to `todo` so it can be retried.
4. If the command does not exist, you get a clear error naming the
   missing executable, and the task stays `todo`.

`--dry-run` prints the exact argv list and prompt and changes nothing.
Use it whenever you edit your config.

## Safety notes

- Commands run **locally, with your own logins** to each agent CLI.
  Review your config file before running anything — a config file is a
  list of programs you agree to execute. Never run a config someone else
  gave you without reading every command.
- There is no shell involved, so prompt text cannot inject shell
  commands. The prompt can still influence what the agent itself does;
  treat a run with the same care as invoking that agent CLI directly.
- The board file contains your task prompts and agent output in plain
  JSON. It is listed in `.gitignore`; do not commit it to a public repo.
- This tool makes no network requests itself. Any network access happens
  inside the agent CLIs you configured, under their own terms.

## Library use

```python
from agent_office_chat import Board, load_config, parse_mentions

config = load_config("agent-office-chat.config.json")
assignees = parse_mentions("@all review the release", config)

board = Board.load("agent-office-chat.board.json")
for agent in assignees:
    board.add(agent, "@all review the release", "review the release")
board.save()
```

## Roadmap

- [ ] Run several `@all` tasks in parallel with per-agent output streaming
- [ ] `run --next` to execute the oldest `todo` task
- [ ] Optional working-directory setting per agent
- [ ] Import/export of the board as Markdown
- [ ] More example configs for other agent CLIs

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Tests use only the standard
library and never invoke real agent CLIs:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)

---

## 한국어 안내

**agent-office-chat**은 내 컴퓨터에 이미 설치·로그인된 AI 에이전트
CLI(Codex, Claude, Antigravity 등 설정한 모든 명령)에 `@멘션`으로
업무를 배정하고, 로컬 JSON 보드에서 진행 상태를 관리하는 작은
도구입니다.

```bash
agent-office-chat init
agent-office-chat add "@codex README 요약해줘"
agent-office-chat add "@전체 릴리스 노트 검토해줘"
agent-office-chat list
agent-office-chat run t-0001 --dry-run   # 실행될 명령을 먼저 확인
agent-office-chat run t-0001             # 실제로 실행
```

- `@all`과 `@전체`는 설정된 모든 에이전트에게 배정하며, 중복 배정은
  자동으로 제거됩니다. 평소에는 담당자 한 명만 부르고, 중요한 결정이나
  검증이 필요할 때만 전원을 부르는 방식을 권장합니다.
- 각 에이전트 명령은 셸을 거치지 않고 argv 목록으로 직접 실행되며,
  프롬프트는 하나의 인자로 전달됩니다. 설정 파일은 본인이 직접 확인한
  뒤에만 실행하세요. 명령은 본인 컴퓨터에서 본인 로그인으로 실행됩니다.
- 보드 파일에는 작업 프롬프트와 에이전트 출력이 평문 JSON으로 저장되니
  공개 저장소에 커밋하지 마세요.
- 현재 상태는 초기 v0.1입니다. 동작하고 테스트도 있지만, 아직 널리
  쓰이는 프로젝트는 아니며 인터페이스가 바뀔 수 있습니다.
