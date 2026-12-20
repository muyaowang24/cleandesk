# cleandesk-guard plugin for Claude Code

A PreToolUse hook that keeps Claude Code away from the paths listed in your project's `.agentignore` (default
`restricted/`). It is part of [cleandesk](https://github.com/muyaowang24/cleandesk) and works with or without the
`cleandesk` skills plugin.

```
/plugin marketplace add muyaowang24/cleandesk
/plugin install cleandesk-guard@cleandesk
```

- Before `Read`, `Edit`, `Write`, `MultiEdit`, `NotebookEdit`, `Grep`, `Glob` or `Bash` touches a listed path,
  Claude Code asks you.
- Content searches that would include such paths (Claude Code's Grep, `grep -r`, `rg`, `git grep`) are stopped
  with a hint on how to exclude them; listings of names pass.
- Set `CLEANDESK_GUARD=deny` to block instead of asking, or `CLEANDESK_GUARD=off` to turn the hook off.

It is a guard rail for an honest agent, not a security boundary: for hard limits use deny rules
(`cleandesk sync --claude-mode deny`) together with Claude Code's sandbox.

## What it runs, reads and downloads

The hook runs `hooks/guard.py` with the local Python 3 (`python3` or `python` on the `PATH`; without one it does
nothing). The script uses only the standard library. It reads the tool's input and the project's
`.agentignore`, writes nothing, downloads nothing and makes no network requests.
