# Templates

Copy what fits your project. `cleandesk init` and `cleandesk sync` write most of this for you; these files are
for doing it by hand, for agents that `sync` does not cover, and for reference.

| File | Where it goes | What it does |
|---|---|---|
| [`restricted-material.md`](restricted-material.md) | a section of `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` or any instruction file | the access rules for the restricted area (the same text `cleandesk init` adds) |
| [`cursor/restricted-material.mdc`](cursor/restricted-material.mdc) | `.cursor/rules/` | the same rules as an always-apply Cursor rule |
| [`copilot/restricted-material.instructions.md`](copilot/restricted-material.instructions.md) | `.github/instructions/` | the same rules for GitHub Copilot, applied to all files |
| [`claude/settings.json`](claude/settings.json) | `.claude/settings.json` | Claude Code: ask before reading or editing `restricted/`, deny secret files, and run the guard hook (needs `cleandesk` on the `PATH`; the plugin ships the hook without it) |
| [`github/cleandesk.yml`](github/cleandesk.yml) | `.github/workflows/` | runs `cleandesk check` on pull requests, with the term list from a secret |
| [`pre-commit-config.yaml`](pre-commit-config.yaml) | `.pre-commit-config.yaml` | runs `cleandesk check` before every commit |

Keep instruction files short: they load in every session. The access rules are about 200 tokens.
Instructions advise; for rules that must hold, use permission settings and ignore files as well
(`cleandesk sync`).
