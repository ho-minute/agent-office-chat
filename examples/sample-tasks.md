# Sample tasks

Copy `config.example.json` to `agent-office-chat.config.json`, adjust each
command to an agent CLI that is installed and logged in on your machine,
then try:

```bash
# One assignee (the default, recommended for most tasks)
agent-office-chat add "@codex implement a --json flag for the list command"
agent-office-chat add "@claude review the diff from the last commit for risks"
agent-office-chat add "@agy suggest a different way to structure the parser"

# Fan out to every configured agent (duplicates are removed automatically)
agent-office-chat add "@all review the release notes before we tag v0.2"
agent-office-chat add "@전체 릴리스 노트 검토해줘"

# Inspect the board
agent-office-chat list
agent-office-chat list --agent codex --status todo
agent-office-chat show t-0001

# Always dry-run first with a new config
agent-office-chat run t-0001 --dry-run
agent-office-chat run t-0001
```

Tip: assign one agent by default. Use `@all` / `@전체` only for important
or contested decisions, and give each agent a distinct role in the config
(implement, review, alternative approach, synthesis) instead of asking
everyone the identical question.
