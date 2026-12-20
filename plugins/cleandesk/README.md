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
| Guard hook | Before `Read`, `Edit`, `Write`, `Grep`, `Glob` or `Bash` touches a path listed in `.agentignore` (default `restricted/`), Claude Code asks you. Content searches that would include such paths (Grep, `grep -r`, `rg`, `git grep`) are stopped with a hint on how to exclude them; listings of names pass. |

The guard needs Python 3 on the `PATH` (`python3` or `python`); without it the hook does nothing. Set `CLEANDESK_GUARD=deny` to block instead of asking, or
`CLEANDESK_GUARD=off` to disable it. It is a guard rail for an honest agent, not a security boundary: for
hard limits use deny rules (`cleandesk sync --claude-mode deny`) together with Claude Code's sandbox.

## What it runs, reads and downloads

- **Guard hook.** Runs `hooks/guard.py` with the local Python 3 before each file tool and shell command. It
  reads the tool's input and the project's `.agentignore`, writes nothing and makes no network requests.
- **Skills.** Claude runs the `cleandesk` command-line tool, which reads project files and prints a report;
  `init`, `sync` and `strip` change files only when you ask for them. If the tool is not installed, the skills
  run this plugin's own release through uvx or pipx
  (`uvx --from git+https://github.com/muyaowang24/cleandesk@v0.1.0 cleandesk audit`), which downloads it from
  github.com and its build tool from pypi.org.
- **Nothing is sent anywhere.** No telemetry and no accounts; apart from those downloads, nothing leaves your
  machine.
