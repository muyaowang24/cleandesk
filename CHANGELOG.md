# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `cleandesk audit`: lists every file that AI coding agents load without being asked
  (instruction files and their `@` imports, parent-directory and home files, Claude Code
  memory, skill and subagent descriptions), estimates tokens per agent, and flags invisible
  Unicode, likely secrets, personal paths and e-mail addresses, imports of off-desk paths,
  term-list hits, MCP servers and readable documents. Supports `--json`, `--budget`, `--all`.
- `cleandesk scan`: counts term-list hits in file contents and names; never prints a term or a
  match (terms are referred to by line number).
- `cleandesk check`: one gate for CI and pre-commit (terms, auto-loaded files, ignore files).
- `cleandesk sync`: writes the patterns of `.agentignore` into each agent's exclusion settings
  (Claude Code permission rules, `.cursorignore`, `.geminiignore`, `.aiignore` and others).
- `cleandesk init`: scaffolds a restricted area, `.agentignore`, Git ignore entries and access
  rules in the instruction file.
- `cleandesk guard`: a Claude Code PreToolUse hook that asks before off-desk paths are read and
  stops recursive searches that would include them.
- `cleandesk agents`: lists the supported agents and the files each one loads.
- Claude Code plugin and marketplace in this repository: `/cleandesk:audit`, `/cleandesk:migrate` and
  `/cleandesk:restricted-session` skills, and the guard as a PreToolUse hook.
- Agent coverage for 27 agents, including fallbacks (Zed, OpenCode, Kilo Code and Amp read only the first of
  several files) and files read by several agents (`CLAUDE.md` is also read by Cursor, Copilot and others).
- `sync` targets for `.aiexclude` (Gemini Code Assist), `.devinignore` (Windsurf, keeping a legacy
  `.codeiumignore` in step), `.kiroignore` and `.warpindexingignore`; notes for agents without an ignore file.
- pre-commit hooks (`cleandesk-check`, `cleandesk-audit`, `cleandesk-sync`) and a composite GitHub Action
  that runs `cleandesk check`, with the term list from a secret.
- Templates for instruction files (Cursor, Copilot), Claude Code settings, CI and pre-commit.
- Documentation: guide, agent reference, evidence, false positives, cases, CLI reference and FAQ.
- Colors follow `FORCE_COLOR` and `NO_COLOR`.
