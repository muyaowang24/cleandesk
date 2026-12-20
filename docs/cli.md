# CLI reference

```text
cleandesk [--version] COMMAND [options]
```

Every command except `guard` takes `-C DIR` (the project directory; default: the current directory, or the Git
root above it) and `--no-color`. Colors also follow `NO_COLOR` and `FORCE_COLOR`.

Exit codes: `0` success, `1` findings (errors, hits or stale files), `2` usage or configuration error.

**Off-desk paths** are the paths listed in `.agentignore` (if there is none: `restricted/`). **Working files** are
the other files Git would show: tracked files and untracked files that are not ignored (or, outside a Git
repository, every file except version-control and dependency folders).

## audit

List every file that agents load without being asked, estimate tokens per agent, and flag what does not belong.

| Option | Effect |
|---|---|
| `--json` | machine-readable output |
| `--all` | also check every file Git would publish, off-desk files included, for invisible characters, secrets and personal data |
| `--project-only` | skip files outside the project (home, parent and managed directories) |
| `--budget TOKENS` | error when an agent loads more than this many tokens at session start |
| `--strict` | fail on warnings too |
| `--verbose` | list every conditional file (by default the eight largest) |
| `--terms FILE` | term list (default: see [scan](#scan)) |

What it covers: the project instruction files of each agent (see `cleandesk agents`), including agents that read
only the first of several files; their `@` imports, followed to each agent's depth limit; instruction files in
parent folders (`CLAUDE.md` and `CLAUDE.local.md` for Claude Code, `AGENTS.md` for OpenCode and Amp below the
home directory); managed Claude Code files; home-directory instruction files; the Claude Code memory index
(first 200 lines or 25 KB); skill and subagent descriptions; MCP servers configured in the project; and
documents (PDF, images, office files) among the working files.

Findings:

| Kind | Severity | Meaning |
|---|---|---|
| `invisible` | error | zero-width, bidirectional or tag characters, reported by code point |
| `secret` | error | a likely credential, reported by kind (never by value) |
| `import` | error | an `@` import of an off-desk path |
| `terms` | error | term-list hits in a file loaded every session |
| `budget` | error | more tokens at session start than `--budget` |
| `import` | warning | an `@` import of a file that does not exist |
| `personal` | warning | a home-directory path or e-mail address in a file Git would publish |
| `hidden-comment` | info | HTML comments, hidden when rendered but read by agents other than Claude Code |

## scan

Count term-list hits in the content and names of working files. Never prints a term or matched text.

| Option | Effect |
|---|---|
| `PATHS` | files or directories to scan (default: the whole project) |
| `--terms FILE` | term list |
| `--by-term` | counts per term (`term L3`) instead of per file |
| `--lines` | line numbers of hits, without text |
| `--fixed-strings` | treat terms as literal strings instead of regular expressions |
| `--case-sensitive` | match case (default: ignore case) |
| `--all-files` | include files Git ignores |
| `--json` | machine-readable output |

The term list has one Python regular expression per line; blank lines and lines starting with `#` are ignored.
It is looked up in this order: `--terms`, `$CLEANDESK_TERMS` (the list itself, for CI secrets),
`$CLEANDESK_TERMS_FILE`, `terms` in the configuration file, `restricted/terms.txt`, then `terms.txt` in any
other off-desk folder.

## check

One gate for CI and pre-commit. Fails on term-list hits, errors in auto-loaded project files, and ignore files
that are out of date with `.agentignore`.

| Option | Effect |
|---|---|
| `FILES` | limit the term scan and the audit findings to these files (pre-commit passes them) |
| `--terms FILE` | term list |
| `--no-terms`, `--no-audit`, `--no-sync` | skip a part |
| `--strict` | fail on audit warnings too |
| `-q`, `--quiet` | print only failures |

## sync

Write the patterns of `.agentignore` into each agent's own mechanism. The targets are the agents listed under
`targets` in the configuration, else the agents detected in the project (from their files); `cleandesk agents`
lists all ids.

| Option | Effect |
|---|---|
| `--target AGENT` | write for this agent (repeatable) |
| `--all-targets` | write for every known agent |
| `--claude-mode ask\|deny` | Claude Code rule type for off-desk paths: `ask` (default) prompts on each access; `deny` blocks |
| `--check` | exit 1 if anything is out of date (CI) |
| `--dry-run` | show a diff without writing |

What it writes:

- A block between `# >>> cleandesk` and `# <<< cleandesk` in gitignore-style files (`.cursorignore`,
  `.geminiignore`, `.aiexclude`, `.aiignore`, `.devinignore`, `.clineignore`, `.rooignore`, `.kilocodeignore`,
  `.aiderignore`, `.continueignore`, `.augmentignore`, `.kiroignore`, `.crushignore`, `.warpindexingignore`),
  keeping everything outside the block. A legacy `.codeiumignore` is kept in step when it exists.
- `Read(...)` and `Edit(...)` rules in `.claude/settings.json`, keeping your other settings. Secret files
  (`.env`, `*.pem`, `*.key`, `id_rsa*` and similar) always go to `permissions.deny`; other paths go to
  `permissions.ask` or `permissions.deny` as chosen. The rules it wrote are recorded in
  `.claude/cleandesk-rules.json` (commit it), so that the next run removes rules whose pattern is gone or that
  moved to the other list. Negated patterns (`!path`) cannot be expressed as rules and are skipped with a note.
- For GitHub Copilot, the paths to add to its content-exclusion setting. For agents without an ignore file
  (Codex, Zed, OpenCode, Qwen Code and others) a note on what to configure instead.

## init

Set up a project:

- `.agentignore` with the restricted directory and common secret files;
- the restricted directory with `README.md`, `sources.md`, `terms.txt` and `docs/` and `data/` folders;
- Git ignore entries for what stays untracked (`docs/`, `data/`, `terms.txt`);
- a "Restricted material" section in `CLAUDE.md` and in `AGENTS.md` (whichever exist; `AGENTS.md` is created if
  neither does);
- then `sync` for the detected agents, or a note saying that none was detected.

Existing files are kept; a second run changes nothing.

| Option | Effect |
|---|---|
| `--dir NAME` | name of the restricted directory (default: `restricted`) |
| `--instructions FILE` | instruction file to extend (repeatable) |
| `--target AGENT` | sync target (repeatable) |
| `--no-sync` | do not run `sync` |
| `--dry-run` | show the changes without writing |

## strip

Remove the invisible and bidirectional characters that `audit` reports, from the given files or from the
project's auto-loaded files. Joiners inside emoji and non-Latin scripts and a byte order mark at the start of a
file are kept. Only counts are printed, never the characters or what they encode, so an agent can run it
without reading hidden text. Line endings are preserved.

| Option | Effect |
|---|---|
| `FILES` | files to clean (default: the auto-loaded project files) |
| `--check` | report without changing anything; exit 1 if something would be removed |

## guard

A Claude Code `PreToolUse` hook. It reads the hook input on stdin and prints a decision:

- `ask` when `Read`, `Edit`, `Write`, `NotebookEdit`, `Grep`, `Glob` or a shell command names an off-desk path,
  so you decide in the session;
- `deny` when a content search would sweep through an off-desk folder: Claude Code's Grep over a folder that
  contains one (unless its glob excludes it, for example `!restricted/**`), or `grep -r`, `rg`, `ag` or
  `git grep` without an exclusion. The reason tells the agent how to exclude the folder.

Listings (Glob, `ls`, `find`) pass: they show names, not content. Scripts run through an interpreter
(`python script.py`, `Rscript`, `make` and similar) may load off-desk data and are not stopped; inline code
(`python -c`) is checked. Set `CLEANDESK_GUARD=deny` to block instead of asking, or `off` to disable. Use it
through the Claude Code plugin, or add `cleandesk guard` to `.claude/settings.json`
([template](../templates/claude/settings.json)).

## agents

List the supported agents, what `sync` writes for each, and the files each one loads.

## Configuration

Optional, in `cleandesk.toml`, `.cleandesk.toml` or `[tool.cleandesk]` in `pyproject.toml`:

```toml
terms = "restricted/terms.txt"   # term list
budget = 4000                    # tokens per session start (0: no budget)
max_bytes = 2000000              # skip larger files
targets = ["claude", "cursor"]   # sync targets instead of detection
claude_mode = "ask"              # or "deny"
```
