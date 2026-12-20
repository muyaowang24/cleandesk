# Agent reference

What each AI coding agent loads into its context without being asked, and how to keep files out of it. This
is the reference behind `cleandesk audit`, which lists the automatically loaded files, and `cleandesk sync`,
which writes `.agentignore` into each agent's own exclusion mechanism. The facts come from each tool's
documentation, and from its source code where the documentation is thin. They were checked in December 2026.
Agents appear in the order of [`registry.py`](../src/cleandesk/registry.py).

Agents change quickly: files are renamed, ignore files are deprecated, products get new names. If an entry is
out of date or wrong, please open an issue or a pull request with a link to the source (see
[CONTRIBUTING](../CONTRIBUTING.md)).

## How to read this page

The **Strength** column of the summary says what an exclusion mechanism actually stops:

- **hard**: the read is refused, by the agent's file tools and also for shell commands that the agent
  recognizes or runs in its sandbox. A script that opens the file itself can still get through.
- **agent tools**: the agent's own file tools (read, list, search) honor it; its terminal and MCP servers do
  not.
- **index only**: the file is left out of indexing, search, completion or automatically gathered context, but
  an explicit read still works.

Two more values appear: **ask** (the agent asks the user before reading) and **none** (no path-based
exclusion). No ignore file or permission rule is a security boundary: each keeps a cooperative agent away from
a path, not a process that sets out to read it. For hard isolation, keep the material out of the checkout or
container the agent works in.

In the last column, **note only** means that `sync` writes nothing and prints what to configure by hand. `sync`
writes for the agents listed under `targets` in `cleandesk.toml`, otherwise for those it detects from marker
files (named in each section), or for those given with `--target <ID>` or `--all-targets`. "(unverified)" marks
statements that the sources leave open or contradict.

## Summary

| Agent | Loads automatically (project) | Keeps files out with | Strength | `cleandesk sync` writes |
|---|---|---|---|---|
| [Claude Code](#claude-code) | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/`, `CLAUDE.md` in parent folders; `AGENTS.md` only without `CLAUDE.md` | `Read(...)` and `Edit(...)` permission rules | hard (`deny`); ask (`ask`) | `ask` or `deny` rules in `.claude/settings.json` |
| [OpenAI Codex](#openai-codex) | `AGENTS.override.md` or `AGENTS.md` in each directory from the Git root to the working directory | permission profile with `"deny"` paths in `config.toml` | hard for sandboxed commands; file tools (unverified) | note only |
| [Gemini CLI](#gemini-cli) | `GEMINI.md` in the workspace and its parents up to `.git`; more when tools touch a directory | `.geminiignore` | agent tools | `.geminiignore` |
| [Gemini Code Assist](#gemini-code-assist) | `GEMINI.md` (agent mode); `AGENT.md` (IntelliJ agent) | `.aiexclude` | index only | `.aiexclude` |
| [GitHub Copilot](#github-copilot) | `.github/copilot-instructions.md`, `.github/instructions/`, `AGENTS.md`; `CLAUDE.md`, `GEMINI.md` (CLI, cloud agent) | content exclusion (a GitHub setting) | hard (paths in commands checked heuristically) | prints paths for the setting |
| [Cursor](#cursor) | `.cursor/rules/*.mdc`, `AGENTS.md`, `CLAUDE.md`, legacy `.cursorrules` | `.cursorignore` | agent tools | `.cursorignore` |
| [Windsurf (Devin Desktop)](#windsurf-devin-desktop) | `AGENTS.md`, `AGENTS.local.md`, `AGENT.md`, `.devin/rules/`, legacy `.windsurf/rules/` and `.windsurfrules` | `.devinignore` (legacy `.codeiumignore`); permission deny rules | index only; deny rules hard with the sandbox | `.devinignore`, and `.codeiumignore` if present |
| [JetBrains AI Assistant and Junie](#jetbrains-ai-assistant-and-junie) | `.aiassistant/rules/`; Junie: `.junie/AGENTS.md`, or `AGENTS.md` with `.junie/` rules | `.aiignore` (once enabled) | agent tools; ask (Junie) | `.aiignore` |
| [Zed](#zed) | the first found of nine files, from `.rules` to `GEMINI.md` | `private_files` and `file_scan_exclusions` settings | agent tools | note only |
| [Cline](#cline) | `.clinerules/`, `.cline/rules/`, `AGENTS.md`, `.cursorrules`, `.cursor/rules/`, `.windsurfrules` | `.clineignore` (deprecation announced) | hard (common read commands only) | `.clineignore` |
| [Roo Code](#roo-code) | `.roo/rules/` (else `.roorules`, `.clinerules`), `AGENTS.md`, `AGENTS.local.md` | `.rooignore` | hard (common read commands only) | `.rooignore` |
| [Kilo Code](#kilo-code) | `AGENTS.md` (else `CLAUDE.md`), legacy `.kilocode/rules/` | `permission` rules in `kilo.jsonc`; legacy `.kilocodeignore` | agent tools | `.kilocodeignore` |
| [Aider](#aider) | nothing unless named with `--read` or `read:` | `.aiderignore` | agent tools (`/read` bypasses) | `.aiderignore` |
| [Continue](#continue) | `.continue/rules/`; the first of `AGENTS.md`, `AGENT.md`, `CLAUDE.md` | `.continueignore` | index only (not `read_file`) | `.continueignore` |
| [Augment Code](#augment-code) | `.augment/rules/`, `AGENTS.md`, `CLAUDE.md`, legacy `.augment-guidelines` | `.augmentignore` | index only | `.augmentignore` |
| [Kiro](#kiro) | `.kiro/steering/`, `AGENTS.md` | `.kiroignore`; `permissions.yaml` | agent tools (shell unverified) | `.kiroignore` |
| [Crush](#crush) | `AGENTS.md`, `CRUSH.md`, `CLAUDE.md`, `CLAUDE.local.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/`, `.github/copilot-instructions.md` | `.crushignore` | index only (not `view`) | `.crushignore` |
| [Warp](#warp) | `AGENTS.md` or `WARP.md` | `.warpindexingignore` | index only | `.warpindexingignore` |
| [Qwen Code](#qwen-code) | `QWEN.md`, `AGENTS.md`, `.qwen/QWEN.local.md`, `.qwen/rules/`; memory index | `.qwenignore`, `.agentignore`, `.aiignore`; `permissions.deny` | agent tools; hard (`Read` deny rules) | note only (reads `.agentignore` itself) |
| [Goose](#goose) | `.goosehints`, `AGENTS.md` | per-tool permissions only | none | note only |
| [OpenCode](#opencode) | `AGENTS.md` (else `CLAUDE.md`) in each directory up to the home directory | `read` deny rules in the permissions | agent tools | note only |
| [Amp](#amp) | `AGENTS.md` (else `AGENT.md`, `CLAUDE.md`) up to the home directory, `.claude/rules/` | plugins only | none | note only |
| [Amazon Q Developer](#amazon-q-developer) | `.amazonq/rules/`; CLI default agent: `AmazonQ.md`, `README.md` | CLI `fs_read.deniedPaths` | agent tools (CLI only) | note only |
| [Factory Droid](#factory-droid) | `AGENTS.md`, `CLAUDE.md`, also inside `.factory/`, `.agents/`, `.agent/` | `sandbox.filesystem.denyRead` | hard (sandbox enabled) | note only |
| [Antigravity CLI](#antigravity-cli) | `AGENTS.md`, `GEMINI.md`, `.agents/rules/` | Strict mode honors `.gitignore` | agent tools (unverified) | note only |
| [OpenHands](#openhands) | `AGENTS.md`; `AGENT.md`, `.cursorrules`; `CLAUDE.md` or `GEMINI.md` by model | none (sandboxed runtime) | none | note only |
| [Trae](#trae) | `.trae/rules/`; `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md` when switched on | `.trae/.ignore` (being discontinued) | index only | note only |

## Claude Code

ID: `claude`.

**Loads automatically**
- Project: `CLAUDE.md` or `.claude/CLAUDE.md`, and `CLAUDE.local.md` (personal; keep it out of Git). Rules in
  `.claude/rules/**/*.md` load at launch, except those with `paths` front matter, which load when a matching
  file is read, written or edited.
- Parent directories: `CLAUDE.md` and `CLAUDE.local.md` in every directory above the working directory, except
  the filesystem root.
- Subdirectories: a `CLAUDE.md` below the working directory loads the first time Claude touches a file there (a
  `cat` of one file counts). `--add-dir` directories load none unless `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1`.
- `AGENTS.md` is read instead only when no `CLAUDE.md` or `CLAUDE.local.md` exists in the working directory or
  above it (v2.1.277 or later). `AGENTS.local.md`, `AGENTS.override.md` and `.agents/` are not read.
- Home: `~/.claude/CLAUDE.md` and `~/.claude/rules/` (or under `CLAUDE_CONFIG_DIR`). Managed policy file:
  `/Library/Application Support/ClaudeCode/CLAUDE.md` (macOS), `/etc/claude-code/CLAUDE.md` (Linux, WSL),
  `C:\Program Files\ClaudeCode\CLAUDE.md` (Windows).
- Imports: `@path` outside code spans and fences, relative to the importing file, up to four hops; the imported
  text loads with the file that imports it. A project file that imports a path outside the working directory
  triggers a one-time approval dialog.
- Skills: name, description and `when_to_use` of each skill in `.claude/skills/` and `~/.claude/skills/`
  (truncated at 1,536 characters); the body loads on use. Subagents: name and description of each file in
  `.claude/agents/` and `~/.claude/agents/`.
- Limits: the documentation suggests under 200 lines per `CLAUDE.md`; files over 4 MiB are skipped. Block-level
  HTML comments are stripped before injection. `/context all` shows which memory files loaded.

**Keeping files out**
- Permission rules in `.claude/settings.json` (shared), `.claude/settings.local.json` (personal) or
  `~/.claude/settings.json`, for example
  `{"permissions": {"deny": ["Read(/restricted/**)", "Edit(/restricted/**)"]}}`. Rules are checked deny, then
  ask, then allow; a deny in any scope wins. `ask` rules prompt instead of refusing. Deny and ask rules in shared
  project settings apply before the folder is trusted, and edits take effect without a restart.
- Paths use gitignore syntax: `/path` is relative to the project directory (to `~/.claude/` in user settings),
  `//path` is absolute, `~/path` is in the home directory. In deny and ask rules, `dir/**` matches at any depth.
- A `Read` deny covers the Read tool; best effort Grep, Glob, `@` mentions, IDE-shared context and directory
  listings; and recognized shell commands (`cat`, `head`, `tail`, `sed`, `tee`, redirections). It also blocks
  Edit and Write on the path. It does not stop `grep -r` from a parent directory or a script that opens the file.
- `Write(...)`, `Glob(...)` and `Grep(...)` rules are accepted but never match: use `Edit(...)` and `Read(...)`.
  `.claudeignore` has no effect.
- Grep skips gitignored files; Glob does not by default. `respectGitignore` affects only the `@` file picker.
- The sandbox (`sandbox.filesystem.denyRead`) covers shell commands and their child processes, not the file
  tools; the documentation says it is not a security boundary.
- `claudeMdExcludes` (globs on absolute paths) skips specific `CLAUDE.md` and rule files; managed files cannot
  be excluded.
- PreToolUse hooks can deny or ask per call, and deny and ask rules apply whatever a hook returns. Without
  managed settings or a Team or Enterprise login, a mod that handles `tool.check` can approve some calls that a
  deny rule refuses.

**Memory**
- Auto memory in `~/.claude/projects/<project>/memory/`, one directory per Git repository. The first 200 lines
  or 25 KB of `MEMORY.md` load at session start; topic files are read on demand. On by default in local
  sessions; turn it off with `/memory`, `"autoMemoryEnabled": false` or `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.
  `autoMemoryDirectory` moves it.

**With cleandesk**
- `audit` lists the project, parent-directory and home files above (not the managed file), follows `@` imports
  up to four hops, and reads the memory index (first 200 lines or 25 KB; the directory name it derives from the
  project path is observed, not documented (unverified)), skill and subagent descriptions, and MCP server names
  from `.mcp.json`. It credits `AGENTS.md` to Claude Code only when no `CLAUDE.md` exists.
- `sync` writes a `Read(...)` and an `Edit(...)` rule for each `.agentignore` pattern into
  `.claude/settings.json`, under `permissions.ask` (default) or `permissions.deny` (`--claude-mode deny`, or
  `claude_mode = "deny"` in `cleandesk.toml`). Anchored patterns keep their leading `/`, directories get `/**`,
  and negated patterns (`!`) are reported as skipped. Detected by `CLAUDE.md`, `.claude` or `CLAUDE.local.md`.
- `cleandesk guard`, a PreToolUse hook, asks before off-desk paths are read and stops recursive searches that
  would include them.

**Sources:** [Memory](https://code.claude.com/docs/en/memory), [Permissions](https://code.claude.com/docs/en/permissions),
[Permission modes](https://code.claude.com/docs/en/permission-modes), [Settings](https://code.claude.com/docs/en/settings),
[Settings reference](https://code.claude.com/docs/en/settings-reference), [Hooks](https://code.claude.com/docs/en/hooks),
[Sandboxing](https://code.claude.com/docs/en/sandboxing), [Skills](https://code.claude.com/docs/en/skills),
[Subagents](https://code.claude.com/docs/en/sub-agents), [Tools reference](https://code.claude.com/docs/en/tools-reference),
[Commands](https://code.claude.com/docs/en/commands)

## OpenAI Codex

ID: `codex`. The CLI, IDE extension, desktop app and cloud share the same configuration layers.

**Loads automatically**
- Project: from the project root (the directory with `.git`; `project_root_markers`) down to the working
  directory, each directory contributes at most one file: `AGENTS.override.md`, else `AGENTS.md`, else a name in
  `project_doc_fallback_filenames` (empty by default, so `CLAUDE.md` or `GEMINI.md` are read only if listed).
  Files are joined root first; deeper ones take precedence. Directories below the working directory are not read.
- Home: `~/.codex/AGENTS.override.md`, else `~/.codex/AGENTS.md` (`$CODEX_HOME`): only the first non-empty one.
- Limits: `project_doc_max_bytes`, default 32 KiB for all project files together. The file that crosses it is
  truncated and later files are skipped, with a warning. Project files load only in trusted projects;
  `project_doc_max_bytes = 0` turns them off. No import syntax.
- Skills: a list of names and paths from `.agents/skills` (working directory up to the repository root),
  `~/.agents/skills` and `/etc/codex/skills`, capped at 2% of the context window; `SKILL.md` is read on demand.
- Also: `developer_instructions` and `model_instructions_file` in `config.toml`. Project `.codex/config.toml`
  layers load only in trusted projects.

**Keeping files out**
- No ignore file: there is no `.codexignore`. The long-standing request (issue #2847) was closed in favor of
  permission profiles, which are still labeled beta.
- A permission profile in `config.toml`:

  ```toml
  default_permissions = "project-edit"
  [permissions.project-edit]
  extends = ":workspace"
  [permissions.project-edit.filesystem.":workspace_roots"]
  "." = "write"
  "restricted/**" = "deny"
  ```

  `deny` beats `write`, which beats `read`; a more specific path can reopen a subtree. The operating-system
  sandbox (Seatbelt on macOS, bubblewrap and seccomp on Linux and WSL, the Windows sandbox) enforces it for
  sandboxed commands; connectors, MCP servers and approved escalations use their own controls. Whether the
  built-in file tools honor it is not documented (unverified). On Linux, WSL and Windows, deny globs are
  expanded when each sandboxed process starts, so files created later are not covered.
- Organizations can restrict the allowed profiles in `requirements.toml` (`allowed_permission_profiles`).
- One user reported in July 2026 that the desktop app on Windows ignored a deny profile that the CLI honored
  (unverified). `.gitignore` does not limit what the agent reads.

**Memory**
- Codex Memories, off by default (`[features] memories = true`): summaries of earlier chats, stored in
  `$CODEX_HOME/memories_v2/` (or `memories/`) and injected into new sessions while `memories.use_memories` is on
  (its default). `history.jsonl` and session rollouts are also kept in the Codex home.

**With cleandesk**
- `audit` lists `AGENTS.md` and `AGENTS.override.md` at the project root and both home files. It does not apply
  the one-file-per-directory rule, the 32 KiB cap or the skills list.
- `sync` writes nothing and prints a note; add a profile like the one above, one `"deny"` entry per
  `.agentignore` pattern. Detected by `.codex`.

**Sources:** [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md),
[Config basics](https://learn.chatgpt.com/docs/config-file/config-basic.md),
[Config reference](https://learn.chatgpt.com/docs/config-file/config-reference),
[Permissions](https://learn.chatgpt.com/codex/permissions.md), [Memories](https://learn.chatgpt.com/codex/memories.md),
[Skills](https://learn.chatgpt.com/codex/skills.md), [Cloud environments](https://learn.chatgpt.com/codex/cloud/environments),
[defaults.toml](https://github.com/openai/codex/blob/main/codex-rs/config/defaults.toml),
[agents_md.rs](https://github.com/openai/codex/blob/main/codex-rs/core/src/agents_md.rs),
[issue #2847](https://github.com/openai/codex/issues/2847)

## Gemini CLI

ID: `gemini`. Since 2026-06-18, Gemini CLI no longer serves Google AI Pro, Ultra and free individual accounts;
Standard and Enterprise licenses and paid API keys still work. The consumer successor is
[Antigravity CLI](#antigravity-cli).

**Loads automatically**
- Project: `GEMINI.md` in each workspace directory and its parents, up to a directory with a
  `context.memoryBoundaryMarkers` entry (default `.git`). When a tool touches a file or directory, context files
  from there and its ancestors up to the trusted root are added (just-in-time loading). Project files load only
  in trusted folders.
- Names: `context.fileName` (a string or list) replaces `GEMINI.md`; `AGENTS.md` and `CLAUDE.md` are not read
  unless listed.
- Home: `~/.gemini/GEMINI.md`. Also the private project memory file (below) and active extensions' context files.
- Imports: `@file.md`, up to five levels; ignored in code blocks; URLs rejected; the target must lie inside the
  project root.
- At startup: a folder tree of each workspace directory (up to 200 items; `context.includeDirectoryTree`).
- No size limit is documented (unverified). The configuration reference still describes an eager scan of
  subdirectories bounded by `context.discoveryMaxDirs` (200); the current code only walks up and loads on tool
  access (unverified). `/memory show` prints the loaded context.

**Keeping files out**
- `.geminiignore` in the project root, gitignore syntax including `!`; restart after editing. `.gitignore`
  applies too (`context.fileFiltering.respectGitIgnore` and `respectGeminiIgnore`, both default true), and
  `customIgnoreFilePaths` adds more ignore files.
- `read_file` refuses an ignored path. `list_directory`, `glob` and `read_many_files` filter ignored paths, but
  the model can pass `respect_git_ignore: false` or `respect_gemini_ignore: false` per call; only files from
  `customIgnoreFilePaths` survive those flags. The search tool's `no_ignore: true` skips every ignore file.
- `run_shell_command` does not consult it. An ignored directory still appears by name in the startup tree.
- System settings files override user and project settings; `tools.core` and `tools.exclude` limit the tools.

**Memory**
- The agent edits Markdown files directly: shared project facts go to `GEMINI.md`, private notes to
  `~/.gemini/tmp/<project-id>/memory/MEMORY.md`, personal preferences to `~/.gemini/GEMINI.md`. All load
  automatically in later sessions. Experimental Auto Memory (`experimental.autoMemory`, off) drafts changes from
  past chats in `~/.gemini/tmp/<project>/chats/` for review in `/memory inbox`.

**With cleandesk**
- `audit` lists `GEMINI.md` at the project root and `~/.gemini/GEMINI.md`, follows `@` imports up to five levels,
  and lists MCP server names from `.gemini/settings.json`. It does not cover parent directories, just-in-time
  loading, renamed context files or the private memory file.
- `sync` writes `.geminiignore`. Detected by `GEMINI.md`, `.gemini` or `.geminiignore`.

**Sources:** [GEMINI.md](https://geminicli.com/docs/cli/gemini-md/),
[Configuration](https://geminicli.com/docs/reference/configuration/), [.geminiignore](https://geminicli.com/docs/cli/gemini-ignore/),
[Memory tool](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/memory.md),
[Auto Memory](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/auto-memory.md), source:
[memoryDiscovery.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/utils/memoryDiscovery.ts),
[memoryContextManager.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/context/memoryContextManager.ts),
[memoryImportProcessor.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/utils/memoryImportProcessor.ts),
[read-file.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/tools/read-file.ts),
[fileDiscoveryService.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/fileDiscoveryService.ts),
[getFolderStructure.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/utils/getFolderStructure.ts),
[storage.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/config/storage.ts),
[transition announcement](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)

## Gemini Code Assist

ID: `gemini-code-assist`. IDE extensions (VS Code, JetBrains IDEs, Android Studio) and code review on GitHub.
Since 2026-06-18 the IDE extensions no longer serve Google AI Pro, Ultra and free individual accounts; Standard
and Enterprise are unchanged.

**Loads automatically**
- Agent mode in VS Code runs Gemini CLI: `GEMINI.md` in `~/.gemini/`, the project directory or a subdirectory
  (see [Gemini CLI](#gemini-cli)).
- Agent mode in IntelliJ: `GEMINI.md` or `AGENT.md` at the project root.
- Chat and completion use open files and local codebase context.
- Code review on GitHub: `.gemini/config.yaml` and `.gemini/styleguide.md` at the repository root.

**Keeping files out**
- `.aiexclude`, gitignore syntax, applies at or below the directory that contains it. It removes files from the
  context for code generation, completion, transformation and chat, and (Enterprise) from code customization
  indexing, which uses only `.aiexclude`. It takes precedence over `.gitignore` on conflict.
- The 2025 documentation said that an empty `.aiexclude` blocks everything in its directory and that `!`
  negation is not supported; the current page shows a negation example and drops the empty-file rule
  (unverified for current versions).
- `.gitignore` is honored, but only the one in the root working folder.
- VS Code settings: "Context Exclusion File" (default `.aiexclude`) and "Context Exclusion Gitignore" (default
  on); not configurable in JetBrains IDEs. Android Studio reads `.aiexclude` anywhere in the project and its VCS
  roots.
- Agent mode in VS Code runs Gemini CLI and so presumably follows `.geminiignore`; its page names no exclusion
  file (unverified). Code review on GitHub: `ignore_patterns` in `.gemini/config.yaml`.

**Memory**
- IDE: none beyond the `GEMINI.md` files. Code review on GitHub: optional server-side memory, off per repository
  with `memory_config: { disabled: true }`.

**With cleandesk**
- `audit` lists nothing under this agent: `GEMINI.md` is credited to Gemini CLI, and `AGENT.md` and the
  `.gemini/` review files are not modeled.
- `sync` writes `.aiexclude` at the project root. Detected by `.aiexclude`.

**Sources:** [.aiexclude](https://docs.cloud.google.com/gemini/docs/codeassist/create-aiexclude-file),
[.aiexclude in 2025](https://web.archive.org/web/20250403151726/https://developers.google.com/gemini-code-assist/docs/create-aiexclude-file),
[Agent mode](https://docs.cloud.google.com/gemini/docs/codeassist/use-agentic-chat-pair-programmer),
[Code review](https://docs.cloud.google.com/gemini/docs/code-review/customize-repo-review),
[Android Studio](https://developer.android.com/studio/gemini/aiexclude),
[status announcement](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)

## GitHub Copilot

ID: `copilot`. VS Code, Visual Studio, JetBrains, the Copilot CLI, the cloud agent (formerly "coding agent") and
code review. Which files are read depends on the surface.

**Loads automatically**
- All surfaces: `.github/copilot-instructions.md`, and `.github/instructions/**/*.instructions.md` when their
  `applyTo` globs match (`excludeAgent: "code-review"` or `"cloud-agent"` limits a file).
- `AGENTS.md`: the nearest one in the directory tree takes precedence. Of the agent files, VS Code chat with the
  Copilot harness supports only `AGENTS.md`; the cloud agent and the CLI also read `CLAUDE.md` and `GEMINI.md` at
  the repository root. Code review on GitHub.com also reads `REVIEW.md`.
- CLI: also `.claude/CLAUDE.md`, and these files in the working directory, the directories between it and the
  repository root, and nested directories on the path of a file it works on. `--no-custom-instructions` turns
  them off; `copilot instruction list` shows the sources.
- Home (CLI and VS Code): `~/.copilot/copilot-instructions.md` and `~/.copilot/instructions/**/*.instructions.md`
  (`COPILOT_HOME`), plus directories in `COPILOT_CUSTOM_INSTRUCTIONS_DIRS`. Organization instructions apply on
  GitHub.com, the cloud agent and code review.
- VS Code harnesses: the Claude harness reads Claude Code's files, the Codex harness the `AGENTS.md` chain and
  `~/.codex/AGENTS.md`. Markdown links in instructions are not followed by default
  (`chat.includeReferencedInstructions`). Instructions do not apply to inline completions.
- No size limit is documented; the 4,000-character limit for code review was removed in June 2026.

**Keeping files out**
- No ignore file (`.copilotignore` does not exist). Content exclusion is a GitHub setting for Business and
  Enterprise plans: repository Settings > Copilot > Content exclusion, or the organization or enterprise
  equivalent. It is a YAML list of paths:

  ```yaml
  - "/restricted/**"
  - "*.pdf"
  ```

  Patterns use fnmatch, case-insensitive, not gitignore syntax: a leading `/` anchors at the repository root
  and a bare name matches anywhere. Changes can take 30 minutes to reach IDEs.
- Excluded files get no completions, do not inform chat and are not reviewed, and Copilot's tools refuse them in
  VS Code, Visual Studio, JetBrains, the CLI, the cloud agent and code review. Paths in commands and scripts are
  checked, but indirect access may go undetected. Chat in Xcode and Eclipse is not covered.
- The documentation calls it "not a filesystem security boundary": third-party MCP servers and symlinks are not
  covered, and IDE semantic information (types, hover definitions) from excluded files may still be used.
- CLI: path permissions (working directory and temp directory by default), `--deny-tool='read(.env)'` (exact
  or trailing-path-segment match, no globs), `--disallow-temp-dir`, `--excluded-tools`; deny wins over allow.
- VS Code: `.gitignore`, `files.exclude` and `search.exclude` shape search and the index (`.gitignore` is
  bypassed for an open file or a selection). Whether the read-file tool honors them is not documented
  (unverified).

**Memory**
- Copilot Memory (server-side): repository facts shared with collaborators and user preferences, used across
  Copilot surfaces. Facts expire after 90 days by default, and not all are sent with each prompt. The CLI uses it
  in interactive sessions; `/memory off` turns it off.
- VS Code local memory: `/memories/` (user), `/memories/repo/`, `/memories/session/`; the first 200 lines of
  user memory load at the start of every session. Experimental `chat.copilot.memory.local.enabled` stores
  repository memories in `.github/copilot-memories.jsonl`.

**With cleandesk**
- `audit` lists `.github/copilot-instructions.md`, `.github/instructions/` (`applyTo: "**"` counts as always),
  `AGENTS.md`, `CLAUDE.md`, `.claude/CLAUDE.md`, `GEMINI.md`, the two home locations, and MCP server names from
  `.vscode/mcp.json`.
- `sync` cannot change a GitHub setting. It prints the `.agentignore` patterns, each with a leading `/`, to paste
  into the content-exclusion list. Check them first, since the setting uses fnmatch: write directories as
  `/dir/**`, and drop the leading `/` from patterns meant for any depth (such as `*.pdf`). Detected by
  `.github/copilot-instructions.md` or `.github/instructions`.

**Sources:** [Custom instructions support](https://docs.github.com/en/copilot/reference/custom-instructions-support),
[Repository instructions](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions),
[CLI instructions](https://docs.github.com/en/copilot/how-tos/copilot-cli/add-custom-instructions),
[CLI reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference),
[Configure the CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/configure-copilot-cli),
[Exclude content](https://docs.github.com/en/copilot/how-tos/configure-content-exclusion/exclude-content-from-copilot),
[Content exclusion](https://docs.github.com/en/copilot/concepts/context/content-exclusion),
[Copilot Memory](https://docs.github.com/en/copilot/concepts/agents/copilot-memory),
[Agent skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills),
[VS Code instructions reference](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference),
[VS Code custom instructions](https://code.visualstudio.com/docs/copilot/customization/custom-instructions),
[VS Code workspace context](https://code.visualstudio.com/docs/copilot/reference/workspace-context),
[VS Code memory](https://code.visualstudio.com/docs/agents/run/memory.md),
[code review changelog](https://blog.github.com/changelog/2026-06-12-copilot-code-review-new-configurations-and-controls/)

## Cursor

ID: `cursor`. Cursor's documentation is now published as "Grok Build" (docs.grok.com): the editor is the
"Agents Window", and a terminal UI (`grok`) reads a different set of files. File names still use `.cursor/`.

**Loads automatically**
- Project rules: `.cursor/rules/**/*.mdc`. Front matter decides: `alwaysApply: true` loads in every chat;
  `globs` loads when a matching file is in context; `description` lets the agent decide; none of them means
  manual (`@`-mention only). A plain `.md` file in `.cursor/rules` is ignored by the editor.
- `AGENTS.md` at the root and in subdirectories (nested files apply to their directory, combined with parents).
  `CLAUDE.md` is read the same way and always applied, whatever its front matter.
- Legacy `.cursorrules` in the root, to be deprecated; reported to be ignored in agent mode (unverified).
- Home: user rules in the settings (synced with the account) and rule files in `~/.cursor/rules` (local only).
  Team rules come from the dashboard, and admins can enforce them.
- `@file` mentions in rules are not inlined; the agent reads the file when it needs it. Rules apply to the agent,
  not to Tab completion. The documentation suggests under 500 lines.
- Terminal UI: every `*.md` in `.grok/rules/`, `*.md` and `*.mdc` in `.cursor/rules/`, and `*.md` in
  `.claude/rules/`, each loaded in full every session; it also scans `CLAUDE.md` and `CLAUDE.local.md`. The
  compatibility scanners can be switched off (`GROK_CURSOR_RULES_ENABLED`, `GROK_CLAUDE_RULES_ENABLED`,
  `GROK_CLAUDE_AGENTS_ENABLED`, or `[compat.*]` in `~/.grok/config.toml`).

**Keeping files out**
- `.cursorignore` in the project root, gitignore syntax. It blocks files from the agent's file access, Tab and
  `@` mentions. The terminal and MCP tools are not covered, and the documentation warns that protection is not
  guaranteed. A negation cannot re-include a file under an excluded directory. Parent-directory files apply only
  with Settings > Indexing > Ignore Files > Hierarchical .cursorignore (off by default).
- Ignored by default as well: `.gitignore` matches and a built-in list (lock files, `.env*`, `.git/`, binaries,
  archives, media, `*.pdf`, `*.csv`, office files, build directories); re-include with `!` in `.cursorignore`.
- A global ignore list in user settings; its key is reported as `cursor.general.globalCursorIgnoreList`, and one
  report says it affects indexing only (unverified). `.cursorindexingignore` is no longer documented
  (unverified).
- `.cursor/sandbox.json` or `~/.cursor/sandbox.json` with `readBoundary: "workspace"` asks before reads outside
  the workspace; there is no deny list inside it.
- The terminal UI reads neither ignore file. It has `[tools] respect_gitignore` (default false), `[permission]`
  rules (deny, then ask, then allow; for example a deny on `Read(src/**)`) and a `[sandbox]` deny list enforced
  by the kernel.

**Memory**
- The server-side Memories feature was removed in version 2.1 (November 2025); memories could be exported to a
  rule. The terminal UI has cross-session memory (`[memory] enabled`, on by default; location undocumented
  (unverified)).

**With cleandesk**
- `audit` lists `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/**/*.mdc` (classified by `alwaysApply`, `globs` and
  `description`), `.cursorrules`, `~/.cursor/rules/**/*.mdc` and MCP server names from `.cursor/mcp.json`. It does
  not model the terminal UI's rule files or nested `AGENTS.md`.
- `sync` writes `.cursorignore`. Detected by `.cursor`, `.cursorrules` or `.cursorignore`.

**Sources:** [Rules](https://docs.grok.com/build/agents-window/rules),
[Rules help](https://docs.grok.com/build/agents-window/help/customization/rules.md),
[Ignore file](https://docs.grok.com/build/agents-window/reference/ignore-file),
[Ignore files help](https://docs.grok.com/build/agents-window/help/customization/ignore-files.md),
[Sandbox](https://docs.grok.com/build/agents-window/reference/sandbox),
[Permissions](https://docs.grok.com/build/agents-window/reference/permissions),
[Terminal UI settings](https://docs.grok.com/build/settings/reference), forum:
[.cursorrules in agent mode](https://forum.cursor.com/t/cursorrules-file-silently-ignored-in-agent-mode-with-no-warning/152046),
[global ignore list](https://forum.cursor.com/t/global-cursorignore-negations-do-not-override-gitignore-rules-unless-specific-syntax-used/101263),
[.cursorindexingignore](https://forum.cursor.com/t/bring-back-some-form-of-cursorindexingignore/170856),
[Memories removed](https://forum.cursor.com/t/are-my-memories-gone/144057)

## Windsurf (Devin Desktop)

ID: `windsurf`. Windsurf became Devin Desktop on 2026-06-02. Its current agent is Devin Local; Cascade is the
legacy agent and no longer starts conversations (the JetBrains plugin still documents it).

**Loads automatically**
- `AGENTS.md`, `AGENTS.local.md` (personal) and `AGENT.md`, as always-on rules, at the workspace root and in each
  directory between the root and the directory the agent works in.
- `.devin/rules/*.md` (one rule per file; `trigger: always_on | glob | model_decision | manual`) and
  `.devin/global_rules.md` (always on). The same files under `~/.devin/` apply to every project.
- Imported by default: legacy `.windsurf/rules/*.md`, `.windsurf/global_rules.md` and `.windsurfrules`. If both
  `global_rules.md` files exist, only `.devin/global_rules.md` loads.
- The shared Devin harness (documented for Devin CLI) also treats `CLAUDE.md` like `AGENTS.md`, reads
  `.cursor/rules/*.md` and `*.mdc` with Cursor's front matter and `.claude/`, and loads `~/.config/devin/AGENTS.md`
  and `~/.claude/CLAUDE.md`. Subdirectory files load when the agent first accesses that directory.
  `read_config_from` in `.devin/config.json` or `~/.config/devin/config.json` switches these sources.
- Enterprise rules: `/Library/Application Support/Devin/` (macOS), `/etc/devin/` (Linux),
  `C:\ProgramData\Devin\` (Windows).
- Legacy Windsurf (April 2026): `~/.codeium/windsurf/memories/global_rules.md` (always on, 6,000 characters),
  `.windsurf/rules/*.md` (12,000 characters per file), `AGENTS.md` in any directory.

**Keeping files out**
- `.devinignore` in the repository root, gitignore syntax; legacy `.codeiumignore` has the same effect. It covers
  indexing, Tab and DeepWiki only: "`.devinignore` does not block the file tools of Devin Local". The
  documentation contradicts itself on whether `.windsurfignore` is still read (unverified).
- The "Gitignore access" toggle (Devin Local settings > Configuration), when off, keeps the agent's file tools
  out of gitignored paths; shell commands and search are not covered. Its default is stated both ways in the
  documentation (unverified).
- Permission rules: `Deny`, `Ask` and `Allow` rules for file reads, writes, commands, fetches, the browser and
  MCP, at project, user or organization level; deny wins. A rule such as `Read(**/*.pem)` matches in every
  workspace directory, and with sandboxing on, `Read(...)` deny rules also hide paths from sandboxed commands.
- Legacy Cascade: `.codeiumignore` kept Cascade from viewing, editing or creating files; enterprises could put a
  global `.codeiumignore` in `~/.codeium/`.

**Memory**
- Legacy Cascade memories were generated automatically, stored locally in `~/.codeium/windsurf/memories/`,
  scoped to a workspace and retrieved when judged relevant. Devin Local replaces memories with rules and skills.

**With cleandesk**
- `audit` lists `AGENTS.md`, `AGENTS.local.md`, `CLAUDE.md`, `.devin/rules/` and `.windsurf/rules/` (classified
  by `trigger`), `.devin/global_rules.md`, `.windsurfrules`, `.cursor/rules/*.mdc`, `~/.devin/global_rules.md` and
  the legacy `~/.codeium/windsurf/memories/global_rules.md`. It does not list `AGENT.md`, `~/.devin/rules/` or the
  Devin CLI home files.
- `sync` writes `.devinignore`, and updates `.codeiumignore` too when that file exists. This keeps files out of
  the index, not out of Devin Local's file tools; for that, add `Read(...)` deny rules by hand. Detected by
  `.windsurf`, `.windsurfrules`, `.devin`, `.devinignore` or `.codeiumignore`.

**Sources:** [FAQ](https://docs.devin.ai/desktop/devin-desktop-faq.md), [Cascade](https://docs.devin.ai/desktop/cascade.md),
[Customizations](https://docs.devin.ai/desktop/devin-local/customizations.md),
[Devin CLI rules](https://docs.devin.ai/cli/extensibility/rules.md),
[.devinignore](https://docs.devin.ai/desktop/context-awareness/devin-ignore.md),
[Advanced](https://docs.devin.ai/desktop/advanced.md), [Permissions](https://docs.devin.ai/desktop/devin-local/permissions.md),
[Permission syntax](https://docs.devin.ai/cli/reference/permissions.md),
[Cascade memories](https://docs.devin.ai/windsurf/plugins/cascade/memories.md), archived Windsurf docs:
[April 2026](https://web.archive.org/web/20260413124857/https://docs.windsurf.com/windsurf/cascade/memories),
[November 2025](https://web.archive.org/web/20251110041517/https://docs.windsurf.com/windsurf/cascade/memories),
[June 2025](https://web.archive.org/web/20250611063909/https://docs.windsurf.com/windsurf/cascade/memories)

## JetBrains AI Assistant and Junie

ID: `jetbrains`.

**Loads automatically**
- AI Assistant chat: project rules in `.aiassistant/rules/*.md`, added to each chat by default. Each rule's type
  is set in the IDE: Always, Manually (`@rule:` or `#rule:`), By model decision, By file patterns (such as
  `src/**`), or Off.
- Agents inside AI Assistant use their own instruction files: Claude Agent reads `CLAUDE.md`; Junie and Codex
  read `AGENTS.md` in the project root. Project rules apply only in chat mode.
- Junie, first match wins: a file named by `JUNIE_GUIDELINES_FILENAME` or `--guidelines-filename`; else
  `.junie/AGENTS.md` alone; else `AGENTS.md` with `.junie/playbook.md` and every `.junie/rules/*.md`; else legacy
  `.junie/guidelines.md` (or `.junie/guidelines/`).
- Home (Junie): `~/.junie/AGENTS.md`, combined with the project guidelines (the project wins on conflict).
- In an untrusted project Junie loads no project guidelines, configuration, MCP servers, hooks, skills or project
  memory. No size limit is documented (unverified).

**Keeping files out**
- `.aiignore` in the project root, gitignore syntax with negation, after "Enable .aiignore" is checked in
  Settings | Tools | AI Assistant | Project Settings. Blocked actions show "AI Has No Access to This File".
  AI Assistant also accepts `.cursorignore`, `.codeiumignore` or `.aiexclude` in the project root instead.
- Gaps stated in the documentation: cloud code completion and next edit suggestions (IDE 2026.2.2 and later) do
  not respect it, nor do third-party agents (Claude Agent, Codex): use the agent's own settings. The
  documentation says not to rely on `.aiignore` for sensitive data. Whether it honors `.gitignore` is not stated
  (unverified).
- Junie respects `.aiignore` by asking: it does not process listed files "unless you explicitly permit it".
- An empty `.noai` file in the project root turns off all AI Assistant features for that project.
- Junie CLI: `~/.junie/allowlist.json`, with prompt categories such as `readSecretFile` and `readOutsideProject`.

**Memory**
- AI Assistant: no cross-chat memory is documented (unverified). Junie has "project memory" (skipped in untrusted
  projects), with an undocumented location (unverified).

**With cleandesk**
- `audit` lists `AGENTS.md`, `.junie/AGENTS.md`, `.junie/playbook.md`, `.junie/rules/`, `.junie/guidelines.md`,
  `.aiassistant/rules/` and `~/.junie/AGENTS.md`, all as always loaded. It does not apply Junie's first-match
  order or the rule types set in the IDE.
- `sync` writes `.aiignore`; check "Enable .aiignore" once per project. Detected by `.aiassistant`, `.junie` or
  `.aiignore`.

**Sources:** [Project rules](https://www.jetbrains.com/help/ai-assistant/configure-project-rules.html),
[Agent behavior](https://www.jetbrains.com/help/ai-assistant/configure-agent-behavior.html),
[Junie in AI Assistant](https://www.jetbrains.com/help/ai-assistant/junie-agent.html),
[Restrict or disable AI Assistant](https://www.jetbrains.com/help/ai-assistant/disable-ai-assistant.html),
[Project settings](https://www.jetbrains.com/help/ai-assistant/settings-reference-project-settings.html),
[Chat mode](https://www.jetbrains.com/help/ai-assistant/chat-mode.html),
[Junie guidelines and memory](https://junie.jetbrains.com/docs/guidelines-and-memory.html),
[Junie environment variables](https://junie.jetbrains.com/docs/environment-variables.html),
[Junie CLI configuration](https://junie.jetbrains.com/docs/junie-cli-configuration.html),
[Junie CLI allowlist](https://junie.jetbrains.com/docs/action-allowlist-junie-cli.html)

## Zed

ID: `zed`.

**Loads automatically**
- Project: only the first file found at the project root, in this order: `.rules`, `.cursorrules`,
  `.windsurfrules`, `.clinerules`, `.github/copilot-instructions.md`, `AGENT.md`, `AGENTS.md`, `CLAUDE.md`,
  `GEMINI.md`. A stray `.cursorrules` hides `AGENTS.md`. Files in subdirectories are not described (unverified).
- Home: `~/.config/zed/AGENTS.md` (Windows `%APPDATA%\Zed\AGENTS.md`), personal instructions for every project;
  project instructions win on conflict.
- Skills: a catalog of installed skills (name and description, up to 1,024 characters) from `~/.agents/skills/`
  and `<worktree>/.agents/skills/`. The Rules Library was replaced by skills and instructions.
- External agents (through ACP) and terminal threads may read their own instruction files; Zed's loader does not
  control them. No size limit is documented (unverified).

**Keeping files out**
- No ignore file. Two settings, in the user `settings.json` or the project's `.zed/settings.json`:
  `private_files` (default `["**/.env*", "**/*.pem", "**/*.key", "**/*.cert", "**/*.crt", "**/secrets.yml"]`)
  and `file_scan_exclusions`, which also removes files from scans, search and the project tree (`"..."` keeps
  the defaults; project settings extend user settings). Keep the defaults when you add paths, for example
  `"private_files": ["**/.env*", "**/*.pem", "**/*.key", "**/*.cert", "**/*.crt", "**/secrets.yml", "restricted/**"]`.
- The Zed Agent's `read_file` refuses matching paths, `grep` drops them, and `list_directory` skips them and
  refuses to list an excluded directory. Not covered: the terminal tool (even sandboxed, it "can read most of the
  filesystem") and external agents. `redact_private_values` (default off) only hides values on screen.
- Whether the agent's tools skip gitignored files is not documented (unverified).

**Memory**
- None documented; reusable knowledge goes into personal `AGENTS.md` or skills. Threads are kept locally.

**With cleandesk**
- `audit` lists the first matching project file and `~/.config/zed/AGENTS.md`.
- `sync` writes nothing and prints a note; add the `.agentignore` paths to `private_files` by hand. Detected by
  `.rules` or `.zed`.

**Sources:** [Instructions](https://zed.dev/docs/ai/instructions.md), [All settings](https://zed.dev/docs/reference/all-settings.md),
[Sandboxing](https://zed.dev/docs/ai/sandboxing.md), [Skills](https://zed.dev/docs/ai/skills.md), source:
[read_file_tool.rs](https://github.com/zed-industries/zed/blob/main/crates/agent/src/tools/read_file_tool.rs)
(with `grep_tool.rs` and `list_directory_tool.rs`)

## Cline

ID: `cline`. VS Code extension, CLI and SDK.

**Loads automatically**
- Workspace rules: every Markdown file in `.clinerules/` (legacy layout) and `.cline/rules/` (current layout),
  combined; a single `.clinerules` file is still accepted. `AGENTS.md` at the root loads as a rule.
- Other tools' files, each with a toggle that is on by default: `.cursorrules`, `.cursor/rules/*.mdc`,
  `.windsurfrules`. `CLAUDE.md` is not read.
- A rule without front matter is always active. `paths:` (a list of globs) activates a rule when a matching file
  is in context; `paths: []` never activates; unparseable front matter makes a rule always active.
- Home: `~/.cline/rules/`, `~/Documents/Cline/Rules/` (the Rules tab), `~/Cline/Rules/` (WSL and headless
  fallback) and `~/.agents/AGENTS.md`. Workspace rules win on conflict.
- No import syntax and no size limit. Skills are discovered in `.clinerules/skills`, `.cline/skills`,
  `.claude/skills`, `.agents/skills`, `~/.cline/skills` and `~/.agents/skills`.

**Keeping files out**
- `.clineignore` at each workspace root, gitignore syntax with `!`, plus `!include <file>` (for example
  `!include .gitignore`). It filters the task-start file list, automatic context and search results, refuses
  file tools on matching paths, and blocks terminal commands that start with `cat`, `less`, `more`, `head`,
  `tail`, `grep`, `awk`, `sed` or PowerShell equivalents when an argument matches. Explicit `@` mentions bypass it.
- The documentation says `.clineignore` "will be deprecated soon" and "is not a security or access-control
  boundary". Replacements: a `PreToolUse` hook (`PreToolUse_ClineignoreGuard.sh`, needs `jq` and `git`) that
  cancels reads, edits, patches and commands on ignored paths but does not filter search or listings (hooks are
  off in CLI `--yolo` mode); or the "Block Ignored File Access" plugin, which applies `.gitignore` to read and
  edit tools, not to shell commands. Hooks live in `.cline/hooks/`, `~/.cline/hooks/` or `CLINE_HOOKS_DIR`.
- `list_files` honors `.gitignore`. There is no other path-based setting.

**Memory**
- None built in. "Memory Bank" is a documented practice: a rule tells the agent to keep Markdown files in
  `memory-bank/`, which load only because the rule says so.

**With cleandesk**
- `audit` lists `.clinerules` (file or directory), `.cline/rules/` (classified by `paths`), `AGENTS.md`,
  `.cursorrules`, `.cursor/rules/*.mdc`, `.windsurfrules`, `~/.cline/rules/`, `~/Documents/Cline/Rules/` and
  `~/.agents/AGENTS.md`. It does not list `~/Cline/Rules/`.
- `sync` writes `.clineignore`. Detected by `.clinerules`, `.cline` or `.clineignore`.

**Sources:** [Rules](https://docs.cline.bot/customization/cline-rules), [.clineignore](https://docs.cline.bot/customization/clineignore),
[Deprecations](https://docs.cline.bot/resources/deprecations), [CLI configuration](https://docs.cline.bot/cline-cli/configuration),
[Memory Bank](https://docs.cline.bot/best-practices/memory-bank), source:
[paths.ts](https://github.com/cline/cline/blob/main/sdk/packages/shared/src/storage/paths.ts),
[disk.ts](https://github.com/cline/cline/blob/main/apps/vscode/src/core/storage/disk.ts),
[external-rules.ts](https://github.com/cline/cline/blob/main/apps/vscode/src/core/context/instructions/user-instructions/external-rules.ts),
[ClineIgnoreController.ts](https://github.com/cline/cline/blob/main/apps/vscode/src/core/ignore/ClineIgnoreController.ts),
[list-files.ts](https://github.com/cline/cline/blob/main/apps/vscode/src/services/glob/list-files.ts)

## Roo Code

ID: `roo`. The project was archived on 2026-05-15 (final release v3.54.0). Installed copies keep working, and
most mechanisms carried over into [Kilo Code](#kilo-code). The documentation moved to roocodeinc.github.io.

**Loads automatically**
- `.roo/rules/` (recursive, sorted by name; temporary files skipped). Only if it yields nothing: `.roorules`,
  then legacy `.clinerules`.
- Mode rules: `.roo/rules-{mode}/` (fallback `.roorules-{mode}`), only in that mode.
- `AGENTS.md` (fallback `AGENT.md`) and personal `AGENTS.local.md` at the workspace root
  (`roo-cline.useAgentRules`, default on). With `enableSubfolderRules` (default off), `.roo/` directories and
  `AGENTS.md` files in subfolders load too.
- Home: `~/.roo/rules/` and `~/.roo/rules-{mode}/`, loaded before project rules; the project wins on conflict.
- No import syntax and no size limit documented.

**Keeping files out**
- `.rooignore` at the workspace root, gitignore syntax with `!`; the file ignores itself. `read_file`,
  `write_to_file` and `apply_diff` refuse matching paths; listings, `@` folder attachments and environment details
  filter them or mark them with a lock (`showRooIgnoredFiles`, default on); single-file mentions are refused;
  `execute_command` is blocked only for a fixed list of file-reading commands (`cat`, `grep`, ...). The
  documentation says it "does not create a system-level sandbox".
- Codebase indexing skips `.gitignore` and `.rooignore` matches, binaries and files over 1 MB.
- `roo-cline.allowedCommands` and `roo-cline.deniedCommands` govern terminal commands only.

**Memory**
- None built in.

**With cleandesk**
- `audit` lists `.roo/rules/`, `.roorules`, `.clinerules`, `AGENTS.md`, `AGENTS.local.md` and `~/.roo/rules/`, all
  as always loaded; it does not apply the fallback order or list `AGENT.md`.
- `sync` writes `.rooignore`. Detected by `.roo`, `.roorules` or `.rooignore`.

**Sources:** [Custom instructions](https://roocodeinc.github.io/Roo-Code/features/custom-instructions),
[.rooignore](https://roocodeinc.github.io/Roo-Code/features/rooignore),
[Codebase indexing](https://roocodeinc.github.io/Roo-Code/features/codebase-indexing), source:
[custom-instructions.ts](https://github.com/RooCodeInc/Roo-Code/blob/main/src/core/prompts/sections/custom-instructions.ts)

## Kilo Code

ID: `kilo`. VS Code extension v7, Kilo CLI and JetBrains. Kilo is now built on OpenCode and configured in
`kilo.json` or `kilo.jsonc`; the legacy extension used `.kilocode/` and `.kilocodeignore`. The repository also
documents a "v2" configuration; whether shipped builds use it yet is unclear (unverified).

**Loads automatically**
- Project: `AGENTS.md` from the working directory up to the Git worktree root; the documentation names `AGENT.md`
  as a fallback, the source `CLAUDE.md` and then the deprecated `CONTEXT.md`. The root `AGENTS.md` always loads;
  a subdirectory's `AGENTS.md` is injected when the agent reads files there. In "v2", each directory prefers
  `AGENTS.md` and falls back to `CLAUDE.md`.
- Home: the first of `$KILO_CONFIG_DIR/AGENTS.md`, `~/.config/kilo/AGENTS.md` and `~/.claude/CLAUDE.md`.
- `instructions` in `kilo.jsonc` (project, or `~/.config/kilo/kilo.jsonc`): paths, globs or URLs, such as
  `".kilo/rules/*.md"`; only listed files load.
- Legacy files, still loaded through a migrator: `.kilocode/rules/*.md`, `.kilocoderules`, `.kilocoderules-{mode}`,
  `.kilocode/rules-{mode}/*.md` and `~/.kilocode/rules/*.md` (mode rules load in every mode). `.roorules` and
  `.clinerules` are not read.
- Includes: `{file:relative-path}` in rules; an out-of-scope include or `{env:NAME}` makes Kilo skip the file.
- `KILO_DISABLE_CLAUDE_CODE=1` skips all `CLAUDE.md` files; `KILO_DISABLE_PROJECT_CONFIG` skips project files.
  No size limit documented.

**Keeping files out**
- Permissions in `kilo.jsonc` are the main mechanism, per tool (`read`, `edit`, `glob`, `grep`, `bash`, ...),
  last match wins: `{"permission": {"read": {"*": "allow", "restricted/**": "deny"}, "edit": {"restricted/**":
  "deny"}}}`. The "v2" shape is an ordered list: `"permissions": [{"action": "read", "resource": "restricted/*",
  "effect": "deny"}]`.
- `.kilocodeignore` (legacy, gitignore syntax with `!`) is converted into `deny` rules for `read` and `edit`; it
  "does not filter shell commands or search results".
- Listing and search skip 27 built-in directories and honor `.gitignore` and `.ignore`.

**Memory**
- Kilo Memory, opt-in (`/memory on`): stored in `~/.local/share/kilo/memory/<project-slug>-<hash>/`; a compact
  index is injected at session start and details are recalled with a tool. The repository's "v2" notes say memory
  is postponed (unverified). The older memory bank in `.kilocode/rules/memory-bank/` is deprecated.

**With cleandesk**
- `audit` lists the first of `AGENTS.md` and `CLAUDE.md` at the root, `.kilocode/rules/` and
  `~/.config/kilo/AGENTS.md`. It does not cover `AGENT.md`, `CONTEXT.md`, `.kilocoderules`, `~/.kilocode/rules/`,
  the `~/.claude/CLAUDE.md` fallback, `instructions` entries or `{file:...}` includes.
- `sync` writes `.kilocodeignore`, which Kilo converts into read and edit deny rules (not shell or search). For
  the current mechanism, add the same paths to `permission.read` and `permission.edit` by hand. Detected by
  `.kilocode`, `.kilocodeignore` or `kilo.jsonc`.

**Sources:** [AGENTS.md](https://kilo.ai/docs/customize/agents-md), [Custom rules](https://kilo.ai/docs/customize/custom-rules),
[.kilocodeignore and permissions](https://kilo.ai/docs/customize/context/kilocodeignore),
[Memory](https://kilo.ai/docs/customize/context/memory), source:
[instruction.ts](https://github.com/Kilo-Org/kilocode/blob/main/packages/opencode/src/session/instruction.ts),
[v2 config](https://github.com/Kilo-Org/kilocode/blob/main/packages/kilo-docs/pages/v2/config.md),
[rules migration](https://github.com/Kilo-Org/kilocode/blob/main/packages/opencode/src/kilocode/docs/rules-migration.md)

## Aider

ID: `aider`. Aider is not a free-roaming agent: the model sees a repository map and the files the user adds, and
Aider asks before adding files.

**Loads automatically**
- Nothing by default. Conventions load as read-only context only when named: `aider --read CONVENTIONS.md`,
  `/read`, or `read:` in `.aider.conf.yml` (searched in the Git root, the working directory and the home
  directory). `AGENTS.md` and `CLAUDE.md` are not read automatically; add `read: AGENTS.md`.
- The repository map lists tracked files (`--map-tokens`; 0 turns it off). The chat history
  (`.aider.chat.history.md`) is sent again only with `--restore-chat-history` (default off).

**Keeping files out**
- `.aiderignore` in the Git root (or `--aiderignore <file>`, `AIDER_AIDERIGNORE`), gitignore syntax with `!`.
  Matching files are dropped from the tracked-file list, and so from the repository map, autocompletion and
  `/add`.
- Gitignored files cannot be added or edited unless `--add-gitignore-files` is given. `--subtree-only` limits
  Aider to the current subtree.
- Not covered: `/read` of an explicit path and `/run` output, both started by the user.

**Memory**
- None.

**With cleandesk**
- `audit` lists nothing for Aider; files named in `read:` are not followed.
- `sync` writes `.aiderignore`. Detected by `.aider.conf.yml` or `.aiderignore`.

**Sources:** [Conventions](https://aider.chat/docs/usage/conventions.html), [Options](https://aider.chat/docs/config/options.html),
[FAQ](https://aider.chat/docs/faq.html), source: [args.py](https://github.com/Aider-AI/aider/blob/main/aider/args.py),
[repo.py](https://github.com/Aider-AI/aider/blob/main/aider/repo.py)

## Continue

ID: `continue`. VS Code and JetBrains extensions, and the `cn` CLI (alpha).

**Loads automatically**
- `.continue/rules/*.md` at the workspace root, in name order, plus rules inline in `config.yaml` or from the Hub.
  Rules apply to Agent, Chat and Edit, not autocomplete. Front matter: `alwaysApply: true` always; `globs` or
  `regex` match files in context; `description` lets the agent pull a rule in when `alwaysApply: false`; without
  front matter a rule is always included.
- IDE: the first of `AGENTS.md`, `AGENT.md` and `CLAUDE.md` at the workspace root, as an always-applied rule; the
  loop in the source may check only `AGENTS.md` (unverified).
- `cn`: the first of `AGENTS.md`, `AGENT.md`, `CLAUDE.md` and `CODEX.md` in the working directory, plus
  `.continue/rules/` there, `~/.continue/rules/` and `--rule` flags.
- No import syntax or size limit documented.

**Keeping files out**
- `.continueignore` at the workspace root and `~/.continue/.continueignore`, gitignore syntax; `.gitignore` is
  honored too. It covers indexing, the directory walk, the grep tool and autocomplete.
- Not covered: the `read_file` tool, which checks only a built-in list of secret files (`.env*`, key files) and a
  size cap.
- `cn` permissions in `~/.continue/permissions.yaml`: `allow`, `ask` and `exclude` lists of tool patterns
  (`Read(*)`, `Write(**/*.ts)`, `Bash`), and the flags `--allow`, `--ask`, `--exclude`. Excluding `Read` for a path
  glob follows from the syntax but is not documented (unverified). The IDE has a per-tool policy.

**Memory**
- None found (unverified). The `create_rule_block` tool writes new rules into `.continue/rules`.

**With cleandesk**
- `audit` lists `.continue/rules/` (classified by `alwaysApply`, `globs` and `regex`), and `AGENTS.md` and
  `CLAUDE.md` both as loaded rather than first match. It does not cover `AGENT.md`, `CODEX.md` or
  `~/.continue/rules/`.
- `sync` writes `.continueignore`. Detected by `.continue` or `.continueignore`.

**Sources:** [Rules](https://docs.continue.dev/customize/deep-dives/rules),
[.continueignore](https://docs.continue.dev/reference/deprecated-codebase),
[CLI tool permissions](https://docs.continue.dev/cli/tool-permissions), source:
[loadMarkdownRules.ts](https://github.com/continuedev/continue/blob/main/core/config/markdown/loadMarkdownRules.ts),
[systemMessage.ts](https://github.com/continuedev/continue/blob/main/extensions/cli/src/systemMessage.ts),
[readFile.ts](https://github.com/continuedev/continue/blob/main/core/tools/implementations/readFile.ts)

## Augment Code

ID: `augment`. VS Code and JetBrains extensions, the Auggie CLI and cloud agents.

**Loads automatically**
- IDE: workspace rules in `.augment/rules/` (workspace root only), legacy `.augment-guidelines` (imported as
  rules), and `AGENTS.md` and `CLAUDE.md` from the directory of the file being worked on up to the workspace root.
  Workspace rule front matter: `type: always_apply` (default), `agent_requested` (needs `description`) or `manual`.
- Home: `~/.augment/user-guidelines.md` (VS Code) and `~/.augment/rules/` (always applied).
- Limits: user guidelines 24,576 characters; workspace guidelines and rules 49,512 characters together (over it,
  manual rules go first, then always and auto rules, then `.augment-guidelines`).
- Auggie CLI: `.augment/rules/` and `~/.augment/rules/` (recursive, `.md` and `.mdc`); `AGENTS.md` (else
  `CLAUDE.md`) in the working directory and each parent, and lazily in the directories of files it reads or
  edits; `.augment-guidelines`; `--rule` files. `.augment/APPEND_SYSTEM.md` or `~/.augment/APPEND_SYSTEM.md` is
  appended to the system prompt, and `.augment/SYSTEM.md` or `~/.augment/SYSTEM.md` replaces it. `/rules` lists
  what loaded; `--no-rules` turns discovery off. No import syntax.

**Keeping files out**
- `.augmentignore` at the workspace root, gitignore syntax. The index skips `.gitignore` and `.augmentignore`
  matches, and `!pattern` re-includes a gitignored path. It is documented for indexing only; whether the agent's
  read tools honor it is undocumented, and one user report says they do not (unverified).
- Auggie CLI `toolPermissions` (in `.augment/settings.json`, `.augment/settings.local.json`,
  `~/.augment/settings.json` or `/etc/augment/settings.json`): rules by tool name with `allow`, `deny`,
  `ask-user`, `webhook-policy` or `script-policy`. Only `bash` has a pattern field (`shellInputRegex`), so a
  path-level read deny needs a script or webhook policy (unverified). Not enforced in the IDE extensions.

**Memory**
- Agent memories: the agent proposes them, the user reviews them, and approved ones enter workspace long-term
  memory, kept in a local file whose path is undocumented (reported under `~/.augment/`, unverified).

**With cleandesk**
- `audit` lists `.augment/rules/*.md` (classified by `type`), `.augment-guidelines`, `AGENTS.md`, `CLAUDE.md` and
  `~/.augment/rules/`. It does not cover `~/.augment/user-guidelines.md`, `.mdc` rules, `SYSTEM.md` or
  `APPEND_SYSTEM.md`.
- `sync` writes `.augmentignore`, which keeps files out of the index. Detected by `.augment`,
  `.augment-guidelines` or `.augmentignore`.

**Sources:** [Guidelines and rules](https://docs.augmentcode.com/setup-augment/guidelines),
[CLI rules](https://docs.augmentcode.com/cli/rules.md),
[Workspace indexing](https://docs.augmentcode.com/setup-augment/workspace-indexing.md),
[CLI permissions](https://docs.augmentcode.com/cli/permissions.md),
[Memory review](https://www.augmentcode.com/blog/how-we-built-memory-review)

## Kiro

ID: `kiro`. IDE, CLI (which replaced the Amazon Q Developer CLI) and web.

**Loads automatically**
- Steering files in `.kiro/steering/*.md` and `~/.kiro/steering/` (team steering can be distributed there by
  device management); the workspace wins on conflict. Front matter, which must come first: `inclusion: always`
  (default), `fileMatch` with `fileMatchPattern`, `manual` (`#name` or a slash command), or `auto` with `name` and
  `description`. CLI V1 and V2 load only `always` files; CLI V3 supports all four.
- `AGENTS.md` at the workspace root, in subdirectories and in `~/.kiro/steering/`, always included. `CLAUDE.md`
  is not documented (unverified).
- Includes: `#[[file:<path>]]`; the IDE and CLI V3 also accept line ranges and `#[[folder:<dir>]]`.
- Size: warnings, not limits, above 40,000 characters for one always-included file or 100,000 for all of them.
- Custom agents get no steering unless their `resources` include `file://.kiro/steering/**/*.md`.

**Keeping files out**
- `.kiroignore` in the project root or any subdirectory, `~/.kiro/settings/kiroignore`, and Git's
  `core.excludesfile`; gitignore syntax with `!` (no re-include under an excluded parent). Blocked files "stay
  blocked regardless of which tool tries to read them" and drop out of content and file-name search. The IDE
  enforces it across supported agent tools, CLI V3 for reads and search; shell commands and indexing are not
  addressed (unverified). Not yet available on the web.
- `kiroAgent.agentIgnoreFiles` (for example `[".gitignore", ".kiroignore"]`) chooses the ignore files; whether
  `.gitignore` blocks reads by default is not documented (unverified).
- `permissions.yaml`, where the most restrictive effect wins across scopes:

  ```yaml
  rules:
    - capability: fs_read
      effect: deny
      match: ["**/restricted/**"]
  ```

  Scopes: `~/.kiro/settings/permissions.yaml` (user), `~/.kiro/workspace-roots/<hash>/permissions.yaml`
  (workspace, kept outside the repository), enterprise `managed-settings.json` (deny and ask only).

**Memory**
- Built-in memory, off by default: `~/.kiro/memories/` (local) or `~/.kiro/identities/<user>/memories/` (synced).
  Kiro retrieves a matching memory while it works and shows "Memory accessed".

**With cleandesk**
- `audit` lists `AGENTS.md` at the root, `.kiro/steering/` and `~/.kiro/steering/` (classified by `inclusion`).
  It does not follow `#[[file:...]]` includes or nested `AGENTS.md`.
- `sync` writes `.kiroignore` at the project root. Detected by `.kiro` or `.kiroignore`.

**Sources:** [Steering](https://kiro.dev/docs/steering/), [.kiroignore](https://kiro.dev/docs/kiroignore/),
[Permissions](https://kiro.dev/docs/permissions/), [Memory](https://kiro.dev/docs/memory/),
[Migrating from Amazon Q](https://kiro.dev/docs/upgrade-guides/migrating-from-q/)

## Crush

ID: `crush`. Configured in a shell-style `crushrc`; `crush.json` is deprecated but still read.

**Loads automatically**
- Every file of a fixed list that exists in the working directory, all combined: `AGENTS.md`, `CRUSH.md`,
  `CLAUDE.md`, `CLAUDE.local.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/`, `.github/copilot-instructions.md`,
  `CRUSH.local.md`, and case variants (`agents.md`, `Agents.md`, `crush.md`, `Crush.md`, `gemini.md`, and the
  `.local.md` forms).
- More project files with `option context-path <file>` (or `context_paths`).
- Home: `~/.config/crush/CRUSH.md` and `~/.config/AGENTS.md`; `option global-context-path` replaces both (a
  directory loads recursively).
- Everything is always loaded: no conditional rules, no import syntax, no documented size limit. `crush --clean`
  starts without context files, skills or saved sessions.

**Keeping files out**
- `.crushignore` in the project root or subdirectories and `~/.config/crush/ignore`, gitignore syntax;
  `.gitignore` and Git's global ignore file are honored too. It applies to listing, glob and grep.
- Not covered: the `view` tool, which only asks before reading outside the working directory.
- Permissions: allowed tools and `disabled_tools` (`permissions deny bash`), plus `safe_commands`,
  `blocked_commands` and `allowed_commands` for shell lines. There is no path-based read deny; use a `PreToolUse`
  hook, which Crush runs in a "largely Claude Code-compatible" way.

**Memory**
- None across sessions. `observe_memory` (default off) keeps a per-session ledger through compaction.

**With cleandesk**
- `audit` lists `AGENTS.md`, `CRUSH.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/*.mdc`,
  `.github/copilot-instructions.md`, `~/.config/crush/CRUSH.md` and `~/.config/AGENTS.md`. It classifies
  `.cursor/rules/` by Cursor's `alwaysApply`, although Crush loads every file there, and it does not list
  `CLAUDE.local.md`, the `.local.md` variants or `context_paths`.
- `sync` writes `.crushignore`, which hides files from listing and search but not from `view`. Detected by
  `CRUSH.md` or `.crushignore`.

**Sources:** [config.go](https://github.com/charmbracelet/crush/blob/main/internal/config/config.go),
[Global context](https://github.com/charmbracelet/crush/blob/main/docs/advanced/03-global-context.md),
[Permissions](https://github.com/charmbracelet/crush/blob/main/docs/configuration/03-permissions.md)

## Warp

ID: `warp`. Warp Agent, the agent CLI and cloud agents.

**Loads automatically**
- `AGENTS.md` is the default project rules file; `WARP.md` is still supported and wins when both are in one
  directory (names match case-insensitively). The root file and the file in the current directory apply
  automatically; a subdirectory's file is included best effort when files there are edited. Precedence: current
  subdirectory, root, global rules.
- Global rules are stored in Warp Drive, plus `~/.agents/AGENTS.md`.
- Other tools' files are not read; `/init` can link them to `AGENTS.md`. Rules are pulled in "when relevant" and
  shown under References. No import syntax or size limit documented.

**Keeping files out**
- Codebase Context (an embeddings index of Git repositories) honors `.gitignore`, `.warpindexingignore`,
  `.cursorignore`, `.cursorindexingignore` and `.codeiumignore`. This controls indexing only; the agent can still
  read the files with `grep` or `sed`.
- `settings.toml`, under `agents.execution_profiles.default`: `read_files` (`always_ask`, `always_allow` or
  `agent_decides`), `directory_allowlist` (there is no deny list), and `command_allowlist` and
  `command_denylist` (regexes). The deny list forces approval, but auto-approve bypasses it unless
  `auto_approve_bypasses_command_denylist = false`; team deny-list rules from the admin panel are never bypassed.

**Memory**
- Agent Memory (research preview, per team): memories shared across harnesses, searched and injected at task
  start; cloud or self-hosted.

**With cleandesk**
- `audit` lists `AGENTS.md` and `WARP.md` (both, although `WARP.md` wins when both exist) and
  `~/.agents/AGENTS.md`.
- `sync` writes `.warpindexingignore`. Detected by `WARP.md` or `.warpindexingignore`.

**Sources:** [Rules](https://docs.warp.dev/agents/capabilities/rules),
[Codebase Context](https://docs.warp.dev/agents/capabilities/codebase-context.md),
[Permissions and profiles](https://docs.warp.dev/agents/cli/permissions-and-profiles.md),
[Agent Memory](https://docs.warp.dev/agents/agent-memory/)

## Qwen Code

ID: `qwen`. A terminal agent derived from Gemini CLI.

**Loads automatically**
- Context files `QWEN.md` and `AGENTS.md` (`context.fileName` changes the list), searched up to the Git root (or
  the trusted root without Git). `.qwen/QWEN.local.md` (personal; gitignore it yourself) loads last. `CLAUDE.md`
  is read only if added to `context.fileName`.
- Rules in `.qwen/rules/` and a user rules directory under `~/.qwen/`, with front matter
  `trigger: always_on | manual | glob | model_decision` (legacy `paths` and `alwaysApply` accepted); glob rules
  load when matching files are touched. This comes from the source, not the user documentation (unverified).
- Home: `~/.qwen/QWEN.md` and `~/.qwen/AGENTS.md`.
- Imports: `@path/to/file` anywhere in `QWEN.md`, relative to the file; external imports can be blocked
  (`blockedExternalImports`). A warning above 40,000 characters per file.
- The managed memory index (below) loads into every session.

**Keeping files out**
- `.qwenignore`, and by default `.agentignore` and `.aiignore`, in the project root
  (`context.fileFiltering.customIgnoreFiles`, default `[".agentignore", ".aiignore"]`); gitignore syntax with `!`;
  restart after editing. `.gitignore` is honored by default. `read_file`, `read_many_files`, glob, edit, notebook
  edit and the folder listing refuse or filter matching paths; shell commands are not filtered (unverified).
- Permissions in the settings, in the style of Claude Code, merged across user, project and system scopes, deny
  before ask before allow: `{"permissions": {"deny": ["Read(./restricted/**)", "Edit(./restricted/**)"]}}`.
  `Read(...)` covers the file read, grep, glob and listing tools, and `Read`, `Edit` and `WebFetch` rules are
  also enforced for equivalent shell commands (`cat`, `grep`, `cp`, ...; unknown commands such as `git` are not
  checked). A leading `/` means the project root, `//` an absolute path.

**Memory**
- Managed auto-memory is on by default: Qwen saves memories in the background to
  `~/.qwen/projects/<encoded-workspace-path>/memory/`, and its `MEMORY.md` index loads into every session (up to
  200 lines or 25,000 UTF-16 code units; half that for models under 128K context). Topic files are recalled on
  demand. Turn it off with `memory.enableManagedAutoMemory: false`. Team memory in `.qwen/team-memory/` is off by
  default.

**With cleandesk**
- `audit` lists `QWEN.md`, `AGENTS.md`, `.qwen/QWEN.local.md` and `.qwen/rules/` (all as always loaded),
  `~/.qwen/QWEN.md` and `~/.qwen/AGENTS.md`, and follows `@` imports up to five levels (a depth taken from Gemini
  CLI; Qwen documents none). It does not read the managed memory index.
- `sync` writes nothing, since Qwen Code reads `.agentignore` itself, and prints a note. To cover shell
  commands, add `Read(...)` deny rules to the project settings by hand. Detected by `QWEN.md`, `.qwen` or
  `.qwenignore`.

**Sources:** [Memory](https://qwenlm.github.io/qwen-code-docs/en/users/features/memory/),
[.qwenignore](https://qwenlm.github.io/qwen-code-docs/en/users/configuration/qwen-ignore/),
[Settings](https://github.com/QwenLM/qwen-code/blob/main/docs/users/configuration/settings.md), source:
[memory-constants.ts](https://github.com/QwenLM/qwen-code/blob/main/packages/core/src/utils/memory-constants.ts)

## Goose

ID: `goose`. Current documentation is at goose-docs.ai; older pages that still describe `.gooseignore` are
obsolete.

**Loads automatically**
- Context files named in `CONTEXT_FILE_NAMES` (default `.goosehints` and `AGENTS.md`; add `CLAUDE.md` there to
  read it), in every directory from the working directory up to the Git root (only inside Git repositories).
  Nested hint files are delivered with the first tool result that touches their directory and stay for the
  session. Local files win over global ones. Requires the Developer extension.
- Home: `~/.config/goose/<name>` for each context file name (so `~/.config/goose/.goosehints` and
  `~/.config/goose/AGENTS.md`), and `~/.agents/AGENTS.md` when `AGENTS.md` is in the list.
- Imports: `@file.md` or `@relative/path.md` inlines the file; a mention without `@` only points to it. Limits
  from the source: depth 3, 64 references, 1 MiB of expanded text, targets inside the project or Git root, and
  gitignored files skipped.
- `GOOSE_MOIM_MESSAGE_TEXT` or `GOOSE_MOIM_MESSAGE_FILE` adds text to every turn.

**Keeping files out**
- No ignore file: `.gooseignore` was removed in 2026 "in favour of other ignore things like gitignore".
- The Developer extension's tree tool honors `.gitignore` and `.ignore`, and the system prompt steers the agent
  to `rg`. Nothing blocks an explicit read or a shell command on an ignored path.
- Permissions are per tool (Always Allow, Ask Before, Never Allow) and per mode (autonomous, manual approval,
  smart approval, chat only), not per path.

**Memory**
- The Memory extension (off until enabled) stores memories in `.goose/memory/` (project) and
  `~/.config/goose/memory/` (global), and "loads all saved memories at the start of a session".

**With cleandesk**
- `audit` lists `.goosehints`, `AGENTS.md` and `~/.config/goose/.goosehints`, and follows `@` imports up to four
  levels. It does not list `~/.config/goose/AGENTS.md`, `~/.agents/AGENTS.md` or memory files.
- `sync` writes nothing and prints a note. Detected by `.goosehints`.

**Sources:** [Using .goosehints](https://goose-docs.ai/docs/guides/context-engineering/using-goosehints),
[Persistent instructions](https://goose-docs.ai/docs/guides/context-engineering/using-persistent-instructions),
[Tool permissions](https://goose-docs.ai/docs/guides/managing-tools/tool-permissions),
[Memory extension](https://goose-docs.ai/docs/mcp/memory-mcp), [issue #10343](https://github.com/aaif-goose/goose/issues/10343),
source: [load_hints.rs](https://github.com/aaif-goose/goose/blob/main/crates/goose/src/hints/load_hints.rs) (with
`import_files.rs`)

## OpenCode

ID: `opencode`. The current documentation describes "V2"; V1 configuration (`opencode.json` with a `permission`
object) is still supported. The Tabnine Plugin for OpenCode, which replaces the Tabnine CLI, uses the same files
and permissions.

**Loads automatically**
- Home: `~/.config/opencode/AGENTS.md`; if it does not exist, `~/.claude/CLAUDE.md`.
- Project: every `AGENTS.md` from the working directory up toward the home directory (outside home: up to the
  project root), nearest first; a directory without `AGENTS.md` contributes its `CLAUDE.md`. V1 stopped at the
  first match.
- Nested files below the workspace load lazily, when the agent reads a file or lists a directory there, once per
  session.
- `instructions` in `opencode.json(c)`: paths, globs, `~/` or absolute paths, or URLs (fetched at load), loaded
  after `AGENTS.md`.
- `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` skips all `CLAUDE.md` files; `OPENCODE_DISABLE_CLAUDE_CODE=1` also skips
  `.claude` skills; `OPENCODE_DISABLE_PROJECT_CONFIG=1` skips project discovery.
- No import syntax (whether `@file` references are expanded is unverified) and no size limit for instruction files.

**Keeping files out**
- No ignore file. `glob` and `grep` run ripgrep, so `.gitignore`, `.ignore` and `.rgignore` apply to search, and
  hidden files and `.git/` are skipped. A `read` of an explicit path is governed only by permissions.
- Permissions, V2: an ordered list, last match wins, unmatched actions ask:

  ```json
  { "permissions": [
      { "action": "read", "resource": "*", "effect": "allow" },
      { "action": "read", "resource": "restricted/*", "effect": "deny" } ] }
  ```

  Actions include `read`, `edit`, `glob`, `grep`, `shell`, `external_directory` and MCP tools; `*` matches across
  `/`. The default policy allows everything except reads of `.env` and `.env.*` (ask), and access outside the
  project is not asked by default. V1 uses an object: `"permission": {"read": {"restricted/*": "deny"}}`.

**Memory**
- No cross-session memory (unverified); sessions can be resumed and are compacted when long.

**With cleandesk**
- `audit` lists the first of `AGENTS.md` and `CLAUDE.md` at the project root and `~/.config/opencode/AGENTS.md`.
  It does not cover parent directories up to home, the `~/.claude/CLAUDE.md` fallback, nested files or
  `instructions`.
- `sync` writes nothing and prints a note; add `read` and `edit` deny rules by hand. Detected by `opencode.json`,
  `opencode.jsonc` or `.opencode`.

**Sources:** [Rules](https://opencode.ai/docs/rules/), [Permissions](https://opencode.ai/docs/permissions/),
[Tools](https://opencode.ai/docs/tools/), [Migrating from V1](https://opencode.ai/docs/migrate-v1/), source:
[ripgrep.ts](https://github.com/anomalyco/opencode/blob/dev/packages/core/src/ripgrep.ts),
[Tabnine migration](https://docs.tabnine.com/main/getting-started/tabnine-plugin-for-opencode/migrating-from-tabnine-cli.md)

## Amp

ID: `amp`. CLI and editor extension.

**Loads automatically**
- `AGENTS.md` in the working directory (or editor workspace roots) and every parent up to `$HOME`; a directory
  without `AGENTS.md` contributes `AGENT.md` or `CLAUDE.md`. Subdirectory files are added when the agent reads a
  file in that subtree.
- Claude Code rules in `.claude/rules/` at the workspace root (without front matter: always included).
- Home: `~/.config/amp/AGENTS.md` and `~/.config/AGENTS.md`. System-wide: `/etc/ampcode/AGENTS.md`,
  `/Library/Application Support/ampcode/AGENTS.md`, `%ProgramData%\ampcode\AGENTS.md`. Workspace (admin) and
  web-app global instructions.
- Imports: `@`-mentions in agent files (`See @doc/style.md and @specs/**/*.md`), relative to the file, `@~/` for
  home, globs allowed, absolute paths unsupported, ignored in code blocks. A mentioned file with `globs:` or
  `paths:` front matter loads only after Amp reads, edits or creates a matching file (a shell `cat` counts). No
  depth or size limit is documented.
- `AMP_IGNORE_GUIDANCE_FILES`: colon-separated globs of guidance files to skip (`'*'` skips all); "ignored files
  can still be read explicitly by a tool".

**Keeping files out**
- No ignore file documented (unverified). Fuzzy file search skips gitignored paths
  (`amp.fuzzy.alwaysIncludePaths` re-includes globs).
- By default Amp does not ask before running tools. `amp.tools.disable` turns tools off; `amp.mcpPermissions`
  covers MCP servers only. Settings: `~/.config/amp/settings.json`, `.amp/settings.json`, managed
  `managed-settings.json`.
- The documented way to gate tool calls is a plugin (`.amp/plugins/*.ts` or `~/.config/amp/plugins/`) that handles
  `tool.call`; such a plugin could reject reads of given paths, though the documentation shows no example
  (unverified). The older `amp.permissions` rule list is now on a legacy page.

**Memory**
- No first-party memory store (unverified). Threads are stored on the server, and the agent can read earlier
  threads by URL or ID.

**With cleandesk**
- `audit` lists the first of `AGENTS.md`, `AGENT.md` and `CLAUDE.md` at the project root, `.claude/rules/`
  (classified by `paths`), `~/.config/amp/AGENTS.md` and `~/.config/AGENTS.md`, and follows `@` imports up to four
  levels. It does not cover parent directories up to home, system-wide files or glob imports.
- `sync` writes nothing and prints a note. Detected by `.amp`.

**Sources:** [AGENTS.md](https://ampcode.com/docs/customize/agents-md), [CLI settings](https://ampcode.com/docs/cli/settings),
[Plugins](https://ampcode.com/docs/customize/plugins),
[Legacy permission rules](https://ampcode.com/docs/legacy-permissions-rules.txt), [Threads](https://ampcode.com/docs/threads)

## Amazon Q Developer

ID: `amazonq`. Support for the Amazon Q Developer IDE plugins ends on 2027-04-30, and AWS points users to
[Kiro](#kiro). The Q Developer CLI became Kiro CLI; `q` still launches it, and Amazon Q rules keep working.

**Loads automatically**
- IDE: Markdown files in `.amazonq/rules/` (subfolders included) in every chat in the project; each rule can be
  toggled per chat. No conditional activation, imports or size limit documented. Whether the IDE plugin reads
  `AGENTS.md` or `CLAUDE.md` is not documented (unverified).
- CLI default agent (legacy Q CLI): `AmazonQ.md`, `README.md` and `.amazonq/rules/**/*.md`, from the agent
  configuration's `resources`.

**Keeping files out**
- No ignore file. The local workspace index (for `@workspace`) skips binaries and `.gitignore` matches; a maximum
  indexed file size can be set.
- CLI agent configuration: `{"toolsSettings": {"fs_read": {"deniedPaths": ["./restricted/**"]}}}`. Globs behave
  like gitignore, and deny rules are checked before `allowedPaths`. It covers `fs_read` (and `fs_write` with its
  own settings), not `execute_bash`.
- No path-based deny was found for the IDE plugin (unverified).

**Memory**
- "Generate Memory Bank" writes `product.md`, `structure.md`, `tech.md` and `guidelines.md` to
  `.amazonq/rules/memory-bank/`, so they load like rules (one issue reports they did not in Visual Studio).

**With cleandesk**
- `audit` lists `.amazonq/rules/` (memory bank included) and `AmazonQ.md`. It does not list `README.md`, which
  the CLI default agent loads.
- `sync` writes nothing and prints a note. Detected by `.amazonq`.

**Sources:** [Project rules](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/context-project-rules.md),
[Memory bank](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/context-memory-bank.html),
[Workspace context](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/workspace-context.html),
[IDE end of support](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/q-developer-ide-end-of-support.md),
[CLI default agent](https://github.com/aws/amazon-q-developer-cli/blob/main/docs/default-agent-behavior.md),
[CLI built-in tools](https://github.com/aws/amazon-q-developer-cli/blob/main/docs/built-in-tools.md),
[Migrating to Kiro](https://kiro.dev/docs/upgrade-guides/migrating-from-q/)

## Factory Droid

ID: `factory`. CLI, IDE and the Factory app; the documentation moved to docs.factory.com.

**Loads automatically**
- Names: `AGENTS.md` (recommended), `agents.md`, `Agents.md`, `CLAUDE.md`, `Claude.md`; `DESIGN.md` variants load
  as separate design guidelines.
- From the working directory up to the Git root; at each level the directory itself and the context directories
  `.factory/`, `.agents/` and `.agent/`. Personal: `~/.factory/`, `~/.agents/`, `~/.agent/`. Nested files load when
  Droid reads, edits, lists or searches in their directory (shell commands do not trigger it), and guidance from
  other repositories Droid works in is picked up too.
- Size caps: 80,000 characters for the initial load, 40,000 per tool call for later discovery. No import syntax.

**Keeping files out**
- No ignore file. The sandbox, off unless `sandbox.enabled` is true, takes `sandbox.filesystem.denyRead` (a list
  of paths, such as `~/.aws/credentials`), along with `allowWrite` and `denyWrite`. `denyRead` is checked by the
  Read, Grep, LS, Glob, Edit, Create and ApplyPatch tools and enforced for shell commands by the kernel (macOS
  Seatbelt, Linux bubblewrap and seccomp, Windows MXC or WSL2).
- Settings files: `.factory/settings.json`, `.factory/settings.local.json`, `~/.factory/settings.json`,
  `~/.factory/settings.local.json` and managed organization settings.
- `permissionRules` (allow, ask or block by command prefix) govern shell commands only. `enableDroidShield`
  (default on) scans for secrets.

**Memory**
- None built in; the memory guide relies on files referenced from `AGENTS.md`.

**With cleandesk**
- `audit` lists `AGENTS.md` and `CLAUDE.md` at the project root. It does not cover the `.factory/`, `.agents/`
  and `.agent/` context directories, the home directories or `DESIGN.md`.
- `sync` writes nothing and prints a note; add the paths to `sandbox.filesystem.denyRead` by hand. Detected by
  `.factory`.

**Sources:** [AGENTS.md](https://docs.factory.com/harness/agents-md.md),
[Settings](https://docs.factory.com/cli/configuration/settings.md),
[Sandbox](https://docs.factory.com/autonomy-and-safety/sandbox.md),
[Permission rules](https://docs.factory.com/autonomy-and-safety/permission-rules.md),
[Memory management](https://docs.factory.com/guides/power-user/memory-management.md)

## Antigravity CLI

ID: `antigravity`. The successor to Gemini CLI for consumer accounts (command `agy`); the Antigravity app reads
the same rules.

**Loads automatically**
- `AGENTS.md`, `GEMINI.md` and `.agents/rules/*.md` in the workspace folder and each parent up to the repository
  root (not in subfolders).
- Home: `~/.gemini/AGENTS.md`, `~/.gemini/GEMINI.md`, `~/.gemini/config/AGENTS.md`, `~/.gemini/config/GEMINI.md`
  and `~/.gemini/config/rules/*.md`.
- Rule triggers: `always_on`, `model_decision` (path and description injected), `glob`, and `manual`
  (`@`-mention; not in the CLI). Rules are cumulative.
- Limits: each file is cut at 24,000 bytes; always-on rules share a 20,000-token budget, and overflow is reduced
  to pointers.
- Skills in `.agents/skills/` and `~/.gemini/config/skills/`; MCP servers in `.agents/mcp_config.json`.

**Keeping files out**
- No Antigravity-specific ignore file is documented. By default the agent reaches the project folders and its app
  data directory; in Strict mode it "respects `.gitignore` rules" and cannot reach outside the workspace. A forum
  report says gitignored files were still readable in version 2.5.5 (unverified).

**Memory**
- None described in the sources used here.

**With cleandesk**
- `audit` lists `AGENTS.md`, `GEMINI.md` and `.agents/rules/*.md` at the project root, all as always loaded (it
  does not apply `trigger`). It does not list the home files.
- `sync` writes nothing and prints a note. There is no marker file, so name it with `--target antigravity`.

**Sources:** [Rules](https://antigravity.google/docs/rules.md),
[Migrating from Gemini CLI](https://antigravity.google/docs/gcli-migration),
[Settings](https://antigravity.google/docs/settings.md),
[forum report](https://discuss.ai.google.dev/t/ag-ide-gitignore-access/179272),
[transition announcement](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)

## OpenHands

ID: `openhands`. Open-source agent platform: CLI, GUI, cloud and the Software Agent SDK.

**Loads automatically**
- `AGENTS.md` at the repository root: "Its full content goes into the initial system prompt".
- Also recognized: `.cursorrules`, `AGENT.md`, `CLAUDE.md` and `GEMINI.md`; `CLAUDE.md` and `GEMINI.md` are used
  only with the matching model family.
- Nested copies below the work directory become path-scoped rules. They are found with `git ls-files` (so
  gitignored ones are skipped) or a walk that skips hidden directories and `node_modules`.
- Legacy: `.openhands/microagents/repo.md` (always loaded) and legacy skills without triggers in
  `.openhands/skills/` or `.openhands/microagents/` (loaded in full).
- Skills in `.agents/skills/` and `~/.agents/skills/`: keyword triggers, `paths` triggers (injected once when a
  matching file is read, edited or created), or progressive disclosure (descriptions up to 1,024 characters).
- No import syntax or size limit documented.

**Keeping files out**
- No ignore file or path-based permission was found (unverified). The agent runs in a sandboxed runtime (Docker
  or remote) and can read whatever is mounted, so keep material out of the mounted workspace. Confirmation mode
  and the security analyzer gate risky actions, not paths (unverified).

**Memory**
- No cross-session memory documented (unverified); long conversations are condensed.

**With cleandesk**
- `audit` lists `AGENTS.md` and `.cursorrules`. It does not list `AGENT.md`, the model-specific `CLAUDE.md` and
  `GEMINI.md`, or `.openhands/microagents/repo.md`.
- `sync` writes nothing and prints a note. Detected by `.openhands`.

**Sources:** [Skills](https://docs.openhands.dev/overview/skills.md), source:
[skill.py](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/skills/skill.py)
(with `utils.py`)

## Trae

ID: `trae`. IDE with an Agent (SOLO) window. The documentation site renders on the client; the facts come from
its page data.

**Loads automatically**
- Project rules: Markdown files in `.trae/rules/`, read up to three levels deep (deeper files are not read).
  Front matter: `alwaysApply: true` (always); `alwaysApply: false` with `globs` (when a file mentioned in chat
  matches) or with `description` (the agent decides); otherwise manual (`@Rule`). `scene: git_message` rules
  apply to commit messages.
- A `.trae/rules/` folder or `AGENTS.md` in a subdirectory applies only when files of that module are mentioned
  or read.
- `AGENTS.md`, `CLAUDE.md` and `CLAUDE.local.md` at the root load once their switches are turned on in
  Settings > Rules & Memories.
- Global rules: `~/.trae/user_rules`. In the Agent window, rules are local (local and worktree tasks) or global
  (cloud tasks). Import syntax and size limits are not documented.

**Keeping files out**
- `.gitignore` matches are ignored by default; more patterns go in `.trae/.ignore` (Settings > Indexing & Docs >
  Ignore Files). This covers codebase indexing and `@Folder` context, not agent reads or terminal commands. The
  Indexing & Docs feature is discontinued for client versions released on or after 2026-10-22, and
  `.trae/.ignore` with it; no replacement is documented (unverified).
- No permission settings for agent file access were found (unverified).

**Memory**
- Off until the Memory switch is on: `~/.trae/memory/user_profile.md` (global) and
  `~/.trae/memory/projects/{project_path}/project_memory.md` (per project, outside the repository). The AI can
  create, update and delete memories; whether they are injected into every request is not stated (unverified).

**With cleandesk**
- `audit` lists `.trae/rules/**/*.md` (classified by `alwaysApply`, `globs` and `description`). It does not list
  `~/.trae/user_rules`, and it does not credit the switch-controlled `AGENTS.md`, `CLAUDE.md` and
  `CLAUDE.local.md` to Trae.
- `sync` writes nothing and prints a note. Detected by `.trae`.

**Sources:** [Rules](https://docs.trae.ai/ide/rules), [Memories](https://docs.trae.ai/ide/memories),
[Ignore files](https://docs.trae.ai/ide/ignore-files), [Codebase indexing](https://docs.trae.ai/ide/codebase-indexing)

## What cleandesk does not model yet

`audit` reads files at the project root, Claude Code's parent directories, and the home files listed above. It
does not yet model:

- **Instruction files loaded on demand.** Subdirectory `CLAUDE.md` (Claude Code), nested `AGENTS.md` (Cursor,
  Copilot, Devin, Kilo, OpenCode, Amp, Goose, Augment, Factory, OpenHands, Trae, Warp), Gemini CLI's
  just-in-time loading, and path-scoped rules. A file read in the middle of a session can add instruction text.
- **Parent directories for other agents.** OpenCode and Amp load `AGENTS.md` (or `CLAUDE.md`) up to the home
  directory, Antigravity up to the repository root.
- **First-match and fallback orders** beyond Zed, OpenCode, Kilo and Amp: Codex (`AGENTS.override.md`), Junie,
  Roo Code, Continue, Warp (`WARP.md`), the Augment CLI. `audit` can list a file that the agent skips.
- **Memory of tools other than Claude Code**: Qwen Code auto-memory (on by default), the Gemini CLI private memory
  file, Codex Memories, Copilot Memory and VS Code memory, Kilo Memory, the Goose Memory extension, Kiro, Trae,
  Augment, Warp Agent Memory and legacy Windsurf memories.
- **Other include syntaxes**: Kiro `#[[file:...]]`, Kilo `{file:...}`, Amp glob mentions.
- **Context named in configuration**: `instructions` (OpenCode, Kilo), `context.fileName` (Gemini CLI, Qwen
  Code), `CONTEXT_FILE_NAMES` (Goose), `context_paths` (Crush), `read:` (Aider), `project_doc_fallback_filenames`
  (Codex), and Kiro custom agents' `resources`.
- **Skills of other agents** (Codex, Copilot, Cursor, Zed, Cline, Devin, OpenHands, Antigravity), whose listings
  load in every session.
- **MCP tool descriptions.** `audit` reads only server names from `.mcp.json`, `.cursor/mcp.json`,
  `.vscode/mcp.json` and `.gemini/settings.json`; tool descriptions and server instructions load in every session
  and are not read.
- **Enterprise and organization settings**: the managed `CLAUDE.md`, Copilot organization instructions and
  content exclusion, Cursor team rules, system-wide Devin and Amp files, Codex `requirements.toml`, Kiro managed
  settings.
- **Read-deny settings that `sync` does not write**: Codex permission profiles, OpenCode and Kilo permissions,
  Qwen Code `permissions.deny`, Zed `private_files`, Factory `sandbox.filesystem.denyRead`, Devin Local permission
  rules, Kiro `permissions.yaml`, Amazon Q `fs_read.deniedPaths`, Copilot CLI `--deny-tool`, the Junie
  allowlist. For these, `sync` prints a note; for Copilot content exclusion it prints the paths.
- **Size limits and truncation**: Codex 32 KiB, Antigravity 24,000 bytes per file, Factory 80,000 characters,
  Augment's limits. `audit` estimates tokens but does not truncate.
- **Differences between surfaces of one product**: Copilot reads different files in VS Code, the CLI and the cloud
  agent, and Cursor's terminal UI differs from its editor; `audit` credits the union.
- **Agents not in the registry**: Tabnine (IDE guidelines in `.tabnine/guidelines/`; the Tabnine CLI, with
  `TABNINE.md` and `.tabnineignore`, is deprecated after 2026-12-31 in favor of the Tabnine Plugin for OpenCode)
  and Devin CLI as a separate agent. Sources: [Tabnine guidelines](https://docs.tabnine.com/main/getting-started/tabnine-agent/guidelines),
  [Tabnine documentation index](https://docs.tabnine.com/main/llms-full.txt).
