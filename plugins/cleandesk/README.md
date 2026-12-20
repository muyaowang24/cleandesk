# cleandesk plugin for Claude Code

Install from this repository's marketplace:

```
/plugin marketplace add muyaowang24/cleandesk
/plugin install cleandesk@cleandesk
```

What it adds:

| Component | What it does |
|---|---|
| `/cleandesk:audit` | Audits what the project loads into context and fixes what does not belong. |
| `/cleandesk:migrate` | Moves a project to the three-tier layout with a restricted area. |
| `/cleandesk:restricted-session` | Does one task with restricted material, with permission, and writes back a clean note. |
| Guard hook | Before `Read`, `Edit`, `Write`, `Grep`, `Glob` or `Bash` touches a path listed in `.agentignore` (default `restricted/`), Claude Code asks you. Recursive searches that would include such paths are stopped with a hint on how to exclude them. |

The guard needs Python 3 on the `PATH` (`python3` or `python`); without it the hook does nothing. Set `CLEANDESK_GUARD=deny` to block instead of asking, or
`CLEANDESK_GUARD=off` to disable it. It is a guard rail for an honest agent, not a security boundary: for
hard limits use Claude Code permission rules (`cleandesk sync` writes them) and the sandbox.

The skills call the `cleandesk` command-line tool when it is available
(`uvx --from git+https://github.com/muyaowang24/cleandesk cleandesk audit` runs it without installing).
