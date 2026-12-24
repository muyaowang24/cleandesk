# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.1] - 2026-12-23

The `cleandesk` plugin is now skills only and downloads nothing, so it can be listed in the Claude
plugin directory; the guard hook is its own plugin. New logo, and the README leads with the false-positive
problem.

### Changed

- New logo and plugin icon: an AI sparkle lights the one page a task needs, while the other files stay in the
  dark. The social preview image uses it too.
- The plugin's skills no longer download the cleandesk command-line tool: when it is not installed, they
  point to the project page (the audit skill then lists files by hand), and the plugin README says what the
  plugin runs and reads. The Claude plugin directory refuses set-up steps that download and run code
  without a pinned checksum.
- The README opens with the problem most users meet first: legitimate work flagged by a safety check, or
  moved to an earlier model, over files the agent loaded on its own.
- The social preview image leads with the same message: fewer false safety flags, fewer wasted tokens.
- The guard hook moved into its own plugin, `cleandesk-guard`, in the same marketplace
  (`/plugin install cleandesk-guard@cleandesk`). The `cleandesk` plugin now holds only the skills, without
  hooks, scripts or the unrecognized `network` field, so it can be listed in the Claude plugin directory,
  which accepts hooks and scripts only from verified organizations.
- The `cleandesk` plugin's listing leads with fewer false safety flags and wasted tokens, keeps the name in
  lowercase, and links documentation, support and a privacy statement.

## [0.1.0] - 2026-12-20

First public release.

### Added

- `cleandesk audit`: lists every file that AI coding agents load without being asked (instruction
  files and their `@` imports, parent-directory, managed and home files, Claude Code memory, skill
  and subagent descriptions), estimates tokens per agent, and flags invisible Unicode, likely
  secrets, personal paths and e-mail addresses in files Git would publish, imports of off-desk
  paths, term-list hits, files too large or unreadable to inspect, MCP servers and readable
  documents. Supports `--json`, `--budget`, `--all` (every file Git would publish), `--strict`
  and `--verbose`.
- Coverage of 28 agents, including agents that read only the first of several files (Codex, Zed,
  Roo Code, Continue, Kilo Code, OpenCode, Amp, Warp) and files read by several agents.
- `cleandesk scan`: counts term-list hits in file contents and names; never prints a term or a
  match (terms are referred to by line number, and file names are shown with terms masked).
- `cleandesk check`: one gate for CI and pre-commit (terms, auto-loaded files, ignore files).
- `cleandesk sync`: writes the patterns of `.agentignore` into each agent's exclusion settings:
  Claude Code permission rules (secret files always denied; the rules it adds are recorded and
  removed again when they go stale), `.cursorignore`, `.geminiignore`, `.aiexclude`, `.aiignore`,
  `.devinignore`, `.kiroignore` and others, keeping the user's own content.
- `cleandesk init`: scaffolds a restricted area, `.agentignore`, Git ignore entries and access
  rules in the instruction file; refuses to run in the home directory.
- `cleandesk strip`: removes the invisible characters `audit` reports, printing only counts.
- `cleandesk guard`: a Claude Code PreToolUse hook that asks before off-desk paths are read and
  stops content searches (Grep, `grep -r`, `rg`, `git grep`) that would include them.
- `cleandesk agents`: lists the supported agents and the files each one loads.
- Claude Code plugin and marketplace in this repository: `/cleandesk:audit`, `/cleandesk:migrate`
  and `/cleandesk:restricted-session` skills, and the guard as a PreToolUse hook.
- pre-commit hooks (`cleandesk-check`, `cleandesk-audit`, `cleandesk-sync`) and a composite GitHub
  Action that runs `cleandesk check`, with the term list from a secret.
- Templates for instruction files (Cursor, Copilot), Claude Code settings, CI and pre-commit.
- Documentation: guide, agent reference with sources, evidence, false positives, cases, CLI
  reference and FAQ.

[Unreleased]: https://github.com/muyaowang24/cleandesk/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/muyaowang24/cleandesk/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/muyaowang24/cleandesk/releases/tag/v0.1.0
