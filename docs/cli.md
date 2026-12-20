# CLI reference

```text
cleandesk [--version] COMMAND [options]
```

Every command takes `-C DIR` (project directory; default: the current directory, or the Git root above it) and
`--no-color`. Colors also follow `NO_COLOR` and `FORCE_COLOR`.

Exit codes: `0` success, `1` findings (errors, hits or stale files), `2` usage or configuration error.

## audit

List every file that agents load without being asked, estimate tokens per agent, and flag what does not belong.

| Option | Effect |
|---|---|
| `--json` | machine-readable output |
| `--all` | also check every on-desk file for invisible characters, secrets and personal data |
| `--project-only` | skip files outside the project (home and parent directories) |
| `--budget TOKENS` | error when an agent loads more than this many tokens at session start |
| `--strict` | fail on warnings too |
| `--terms FILE` | term list (default: `restricted/terms.txt`) |

What it covers: project instruction files of each agent (see `cleandesk agents`), their `@` imports (followed to
each agent's depth limit), `CLAUDE.md` and `CLAUDE.local.md` in parent folders, home-directory instruction
files, the Claude Code memory index (first 200 lines or 25 KB), skill and subagent descriptions, MCP servers
configured in the project, and documents (PDF, images, office files) on the desk.

Findings:

| Kind | Severity | Meaning |
|---|---|---|
| `invisible` | error | zero-width, bidirectional or tag characters, reported by code point |
| `secret` | error | a likely credential, reported by kind (never by value) |
| `import` | error | an `@` import of an off-desk path |
| `terms` | error | term-list hits in a file loaded every session |
| `budget` | error | more tokens at session start than `--budget` |
| `import` | warning | an `@` import whose target does not exist |
| `personal` | warning | a home-directory path or e-mail address in a file Git would publish |
| `hidden-comment` | info | HTML comments, hidden when rendered but read by most agents |

## scan

Count term-list hits in the content and names of on-desk files. Never prints a term or matched text.

| Option | Effect |
|---|---|
| `PATHS` | files or directories to scan (default: the whole project) |
| `--terms FILE` | term list (default: `restricted/terms.txt`) |
| `--by-term` | counts per term (`term L3`) instead of per file |
| `--lines` | line numbers of hits, without text |
| `--fixed-strings` | treat terms as literal strings instead of regular expressions |
| `--case-sensitive` | match case (default: ignore case) |
| `--all-files` | include files Git ignores |
| `--json` | machine-readable output |

The term list has one Python regular expression per line; blank lines and lines starting with `#` are ignored.
It is looked up in this order: `--terms`, `$CLEANDESK_TERMS` (the list itself, for CI secrets),
`$CLEANDESK_TERMS_FILE`, `terms` in the configuration file, `restricted/terms.txt`.

## check

One gate for CI and pre-commit. Fails on term-list hits, errors in auto-loaded files (project files only), and
ignore files that are out of date with `.agentignore`.

| Option | Effect |
|---|---|
| `FILES` | limit the term scan and the audit findings to these files (pre-commit passes them) |
| `--terms FILE` | term list |
| `--no-terms`, `--no-audit`, `--no-sync` | skip a part |
| `--strict` | fail on audit warnings too |
| `-q`, `--quiet` | print only failures |

## sync

Write the patterns of `.agentignore` into each agent's own mechanism. By default the targets are the agents
detected in the project (from their files); `cleandesk agents` lists all ids.

| Option | Effect |
|---|---|
| `--target AGENT` | write for this agent (repeatable) |
| `--all-targets` | write for every known agent |
| `--claude-mode ask\|deny` | Claude Code rule type: `ask` (default) prompts you per access; `deny` blocks |
| `--check` | exit 1 if anything is out of date (CI) |
| `--dry-run` | show a diff without writing |

What it writes: a block between `# >>> cleandesk` and `# <<< cleandesk` in gitignore-style files
(`.cursorignore`, `.geminiignore`, `.aiexclude`, `.aiignore`, `.devinignore`, `.clineignore`, `.rooignore`,
`.kilocodeignore`, `.aiderignore`, `.continueignore`, `.augmentignore`, `.kiroignore`, `.crushignore`,
`.warpindexingignore`), keeping everything outside the block; and `Read(...)` and `Edit(...)` rules in
`.claude/settings.json` (`permissions.ask` or `permissions.deny`), keeping your other settings. Negated patterns
(`!path`) cannot be expressed as Claude Code rules and are skipped with a note. For agents without an ignore file
(Copilot, Codex, Zed, OpenCode and others) it prints what to configure instead.

## init

Set up a project: `.agentignore` (the restricted directory plus common secret files), the restricted directory
with `README.md`, `sources.md` and `terms.txt`, `docs/` and `data/` folders in it, Git ignore entries for what
stays untracked, and a "Restricted material" section in `CLAUDE.md` and/or `AGENTS.md` (created if neither
exists). Then runs `sync`. Existing files are kept; a second run changes nothing.

| Option | Effect |
|---|---|
| `--dir NAME` | name of the restricted directory (default: `restricted`) |
| `--instructions FILE` | instruction file to extend (repeatable) |
| `--target AGENT` | sync target (repeatable) |
| `--no-sync` | do not run `sync` |
| `--dry-run` | show the changes without writing |

## guard

A Claude Code `PreToolUse` hook. It reads the hook input on stdin and prints a decision:

- `ask` when `Read`, `Edit`, `Write`, `NotebookEdit`, `Grep`, `Glob` or a shell command names a path listed in
  `.agentignore` (default `restricted/`), so you decide in the session;
- `deny` when a recursive search (`grep -r`, `rg`, `ag`, `git grep`) would sweep through an off-desk folder, with
  a reason that tells the agent how to exclude it.

Scripts run through an interpreter (`python script.py`, `Rscript`, `make` and similar) may load off-desk data and
are not stopped. Set `CLEANDESK_GUARD=deny` to block instead of asking, or `off` to disable. Use it through the
Claude Code plugin, or add it to `.claude/settings.json` ([template](../templates/claude/settings.json)).

## agents

List the supported agents, what `sync` writes for each, and the files each one loads.

## Configuration

Optional, in `cleandesk.toml`, `.cleandesk.toml` or `[tool.cleandesk]` in `pyproject.toml`:

```toml
terms = "restricted/terms.txt"   # term list
budget = 4000                    # tokens per session start (0: no budget)
max_bytes = 2000000              # skip larger files
restricted = ["vendor-docs/"]    # extra off-desk patterns, added to .agentignore
targets = ["claude", "cursor"]   # sync targets instead of detection
claude_mode = "ask"              # or "deny"
```
