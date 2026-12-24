# cleandesk plugin for Claude Code

Skills for context hygiene. Safety checks review everything Claude reads, not just your messages, so a file
that a task never needed can get legitimate work flagged, or moved to an earlier model
([why](https://github.com/muyaowang24/cleandesk/blob/main/docs/false-positives.md)), and it costs tokens on every
request. These skills show what Claude Code loads into every session, keep what a task does not need off the
desk, and read restricted material only with permission. Nothing is renamed, encoded or hidden: what a task
needs stays in the context and is checked as before.

Install it from this repository's marketplace:

```
/plugin marketplace add muyaowang24/cleandesk
/plugin install cleandesk@cleandesk
```

What it adds:

| Skill | What it does |
|---|---|
| `/cleandesk:audit` | Audits what the project loads into context and fixes what does not belong. |
| `/cleandesk:migrate` | Moves a project to the three-tier layout with a restricted area. |
| `/cleandesk:restricted-session` | Does one task with restricted material, with permission, and writes back a clean note. |

Claude Code's own permission rules keep the restricted area off the desk: `cleandesk sync`, which the
`migrate` skill runs, writes `ask` rules for the paths in `.agentignore` into `.claude/settings.json`, so Claude
asks before reading them. For more, add the separate guard plugin (`/plugin install cleandesk-guard@cleandesk`):
a hook that also checks shell commands and stops content searches (`grep -r`, `rg`, `git grep`) that would
sweep through restricted folders.

## What it runs, reads and downloads

- **No hooks, scripts or servers.** The plugin is three skills: instructions that Claude follows.
- **The cleandesk command-line tool, if you install it.** The skills have Claude run `cleandesk`, which reads
  project files and prints a report. `init`, `sync` and `strip` change files only when you ask for them, and the
  `migrate` skill asks before touching files outside the project. The plugin never downloads or installs
  anything: the [project page](https://github.com/muyaowang24/cleandesk#quickstart) explains how to install the
  tool. Without it, the `audit` skill lists the files by hand, and the `migrate` skill stops and says so.
- **Nothing is sent anywhere.** No telemetry, no accounts and no downloads; nothing leaves your machine.
