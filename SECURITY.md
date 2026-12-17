# Security Policy

## Supported versions

Only the latest release receives security fixes. The project is at an
early 0.x stage, so please upgrade before reporting an issue.

## Reporting a vulnerability

Please do **not** open a public issue for a security vulnerability.
Instead, use GitHub's private vulnerability reporting for this repository
(Security tab → "Report a vulnerability") if it is enabled, or contact the
maintainer privately through their GitHub profile.

Include what you found, how to reproduce it, and the impact you believe it
has. Please give the maintainer a reasonable chance to fix it before
disclosing publicly.

## Security model — please read

agent-office-chat runs the commands in **your** config file, on **your**
machine, with **your** logins to those agent CLIs. That is the point of
the tool, and it means:

- Only run config files you wrote or have reviewed line by line. A config
  file is effectively a list of programs you are agreeing to execute.
- Commands are executed as an argv list without a shell, and the task
  prompt is passed as a single argument, so prompt text cannot inject
  shell commands. It can still influence what the agent itself does —
  treat agent output and agent actions with the same care as running the
  agent CLI directly.
- The board file stores your task prompts and the agents' output in plain
  JSON. Do not commit it to a public repository.
- This tool never sends your prompts anywhere itself; any network access
  happens inside the agent CLIs you configured, under their own terms.
