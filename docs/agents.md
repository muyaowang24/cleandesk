# Agent reference

What each AI coding agent loads into its context without being asked, and how to keep files out of it: the
reference behind `cleandesk audit` and `cleandesk sync`. The facts come from each tool's documentation, and from
its source code where the documentation is thin; they were checked in December 2026. Agents appear in the order
of [`registry.py`](../src/cleandesk/registry.py).

Agents change quickly: files and products are renamed, ignore files deprecated. If an entry is out of date or
wrong, please open an issue or a pull request with a link to the source (see [CONTRIBUTING](../CONTRIBUTING.md)).

## How to read this page

The **Strength** column says what an exclusion mechanism actually stops:

- **hard**: the read is refused, by the agent's file tools and also for shell commands that the agent
  recognizes or runs in its sandbox. A script that opens the file itself can still get through.
- **agent tools**: the agent's own file tools (read, list, search) honor it; its terminal and MCP servers do not.
- **index only**: the file is left out of indexing, search, completion or automatically gathered context, but an
  explicit read still works.

**ask** means the agent asks the user first, and **none** that there is no path-based exclusion. No ignore file
or permission rule is a security boundary: each keeps a cooperative agent away from a path, not a process that
sets out to read it. For hard isolation, keep the material out of the checkout or container the agent works in.

**note only** means that `sync` writes nothing and prints what to configure by hand. `sync` writes for the agents
named with `--target <ID>` (each section gives the ID), `--all-targets` or `targets` in `cleandesk.toml`, else for
those it detects from their files. "(unverified)" marks statements that the sources leave open or contradict.

## Summary

| Agent | Loads automatically (project) | Keeps files out with | Strength | `cleandesk sync` writes |
|---|---|---|---|---|
| [Claude Code](#claude-code) | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/`, `CLAUDE.md` in parent folders; `AGENTS.md` only without `CLAUDE.md` | `Read(...)` and `Edit(...)` permission rules | hard (`deny`); ask (`ask`) | `ask` or `deny` rules in `.claude/settings.json` (secret files always `deny`), tracked in `.claude/cleandesk-rules.json` |
| [OpenAI Codex](#openai-codex) | `AGENTS.override.md` or `AGENTS.md` in each directory from the Git root to the working directory | permission profile with `"deny"` paths in `config.toml` | hard for sandboxed commands; file tools (unverified) | note only |
| [Gemini CLI](#gemini-cli) | `GEMINI.md` in the workspace and its parents up to `.git`; more when tools touch a directory | `.geminiignore` | agent tools | `.geminiignore` |
| [Gemini Code Assist](#gemini-code-assist) | `GEMINI.md` (agent mode); `AGENT.md` (IntelliJ agent) | `.aiexclude` | index only | `.aiexclude` |
| [GitHub Copilot](#github-copilot) | `.github/copilot-instructions.md`, `.github/instructions/`, `AGENTS.md`; `CLAUDE.md`, `GEMINI.md` (CLI, cloud agent) | content exclusion (a GitHub setting) | hard (paths in commands checked heuristically) | prints paths for the setting |
| [Cursor](#cursor) | `.cursor/rules/*.mdc`, `AGENTS.md`, `CLAUDE.md`, legacy `.cursorrules` | `.cursorignore` | agent tools | `.cursorignore` |
| [Windsurf (Devin Desktop)](#windsurf-devin-desktop) | `AGENTS.md`, `AGENTS.local.md`, `AGENT.md`, `.devin/rules/`, legacy `.windsurf/rules/` and `.windsurfrules` | `.devinignore` (legacy `.codeiumignore`); permission deny rules | index only; deny rules hard with the sandbox | `.devinignore`, and `.codeiumignore` if present |
| [JetBrains AI Assistant and Junie](#jetbrains-ai-assistant-and-junie) | `.aiassistant/rules/`; Junie: `.junie/AGENTS.md`, or `AGENTS.md` with `.junie/` rules | `.aiignore` (once enabled) | agent tools; ask (Junie) | `.aiignore` |
| [Zed](#zed) | the first found of nine files, from `.rules` to `GEMINI.md` | `private_files` and `file_scan_exclusions` settings | agent tools | note only |
| [Cline](#cline) | `.clinerules/`, `.cline/rules/`, `AGENTS.md`, `.cursorrules`, `.cursor/rules/`, `.windsurfrules` | `.clineignore` (deprecation announced) | hard (common read commands only) | `.clineignore` |
| [Roo Code](#roo-code) | `.roo/rules/` (else `.roorules`, `.clinerules`), `AGENTS.md` (else `AGENT.md`), `AGENTS.local.md` | `.rooignore` | hard (common read commands only) | `.rooignore` |
| [Kilo Code](#kilo-code) | `AGENTS.md` (else `AGENT.md`, `CLAUDE.md`), legacy `.kilocode/rules/` | `permission` rules in `kilo.jsonc`; legacy `.kilocodeignore` | agent tools | `.kilocodeignore` |
| [Aider](#aider) | nothing unless named with `--read` or `read:` | `.aiderignore` | agent tools (`/read` bypasses) | `.aiderignore` |
| [Continue](#continue) | `.continue/rules/`; the first of `AGENTS.md`, `AGENT.md`, `CLAUDE.md` | `.continueignore` | index only (not `read_file`) | `.continueignore` |
| [Augment Code](#augment-code) | `.augment/rules/`, `AGENTS.md`, `CLAUDE.md`, legacy `.augment-guidelines` | `.augmentignore` | index only | `.augmentignore` |
| [Kiro](#kiro) | `.kiro/steering/`, `AGENTS.md` | `.kiroignore`; `permissions.yaml` | agent tools (shell unverified) | `.kiroignore` |
| [Crush](#crush) | `AGENTS.md`, `CRUSH.md`, `CLAUDE.md`, `CLAUDE.local.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/`, `.github/copilot-instructions.md` | `.crushignore` | index only (not `view`) | `.crushignore` |
| [Warp](#warp) | `WARP.md`, else `AGENTS.md` | `.warpindexingignore` | index only | `.warpindexingignore` |
| [Qwen Code](#qwen-code) | `QWEN.md`, `AGENTS.md`, `.qwen/QWEN.local.md`, `.qwen/rules/`; memory index | `.qwenignore`, `.agentignore`, `.aiignore`; `permissions.deny` | agent tools; hard (`Read` deny rules) | note only (reads `.agentignore` itself) |
| [Goose](#goose) | `.goosehints`, `AGENTS.md` | per-tool permissions only | none | note only |
| [OpenCode](#opencode) | `AGENTS.md` (else `CLAUDE.md`) in each directory up to the home directory | `read` deny rules in the permissions | agent tools | note only |
| [Amp](#amp) | `AGENTS.md` (else `AGENT.md`, `CLAUDE.md`) up to the home directory, `.claude/rules/` | plugins only | none | note only |
| [Amazon Q Developer](#amazon-q-developer) | `.amazonq/rules/`; CLI default agent: `AmazonQ.md`, `README.md` | CLI `fs_read.deniedPaths` | agent tools (CLI only) | note only |
| [Factory Droid](#factory-droid) | `AGENTS.md`, `CLAUDE.md`, also inside `.factory/`, `.agents/`, `.agent/` | `sandbox.filesystem.denyRead` | hard (sandbox enabled) | note only |
| [Antigravity CLI](#antigravity-cli) | `AGENTS.md`, `GEMINI.md`, `.agents/rules/` | Strict mode honors `.gitignore` | agent tools (unverified) | note only |
| [OpenHands](#openhands) | `AGENTS.md`, `AGENT.md`, `.cursorrules`, legacy `.openhands/microagents/repo.md`; `CLAUDE.md` or `GEMINI.md` by model | none (sandboxed runtime) | none | note only |
| [Trae](#trae) | `.trae/rules/`; `AGENTS.md`, `CLAUDE.md`, `CLAUDE.local.md` when switched on | `.trae/.ignore` (being discontinued) | index only | note only |
| [Tabnine](#tabnine) | `.tabnine/guidelines/`; CLI (retiring): `TABNINE.md` | none in the IDE (unverified); CLI `.tabnineignore` | none (IDE); search and listing (CLI) | note only |

## Claude Code

**Loads automatically**
- Project: `CLAUDE.md` or `.claude/CLAUDE.md`, `CLAUDE.local.md` (personal), and `.claude/rules/**/*.md`; a rule
  with `paths` front matter loads only when a matching file is read or edited.
- `CLAUDE.md` and `CLAUDE.local.md` in every parent directory (not the filesystem root). A subdirectory's
  `CLAUDE.md` loads the first time Claude touches a file there.
- `AGENTS.md` only if no `CLAUDE.md` or `CLAUDE.local.md` exists in the working directory or above (v2.1.277 or
  later); `AGENTS.local.md`, `AGENTS.override.md` and `.agents/` are never read.
- Home: `~/.claude/CLAUDE.md` and `~/.claude/rules/`; the managed policy file (`/etc/claude-code/CLAUDE.md` on
  Linux, `/Library/Application Support/ClaudeCode/CLAUDE.md` on macOS, `C:\Program Files\ClaudeCode\CLAUDE.md`).
- `@path` imports outside code, relative to the importing file, up to four hops.
- Skill and subagent names and descriptions; a skill's body loads when it is used.
- The guidance is under 200 lines per file. Files over 4 MiB are skipped, and block-level HTML comments are
  stripped. `/context all` shows what loaded.

**Keeping files out**
- Permission rules in `.claude/settings.json` (or `.claude/settings.local.json`, `~/.claude/settings.json`), for
  example `{"permissions": {"deny": ["Read(/restricted/**)", "Edit(/restricted/**)"]}}`. A deny in any scope wins;
  `ask` rules prompt instead. Project deny and ask rules apply before the folder is trusted, without a restart.
- Paths use gitignore syntax: `/path` from the project directory, `//path` absolute, `~/path` from home. In deny
  and ask rules, `dir/**` matches at any depth.
- A `Read` deny covers the Read tool; Grep, Glob, `@` mentions and listings (best effort); recognized shell
  commands (`cat`, `head`, `tail`, `sed`, `tee`, redirections); and Edit and Write on the path. It misses
  `grep -r` from a parent directory and scripts that open files themselves.
- `Write(...)`, `Glob(...)` and `Grep(...)` rules never match (use `Edit` and `Read`), and `.claudeignore` has no
  effect. Grep skips gitignored files; Glob does not.
- `claudeMdExcludes` skips instruction files by glob; `sandbox.filesystem.denyRead` covers shell commands only;
  PreToolUse hooks can deny or ask per call.

**Memory:** `~/.claude/projects/<project>/memory/`, one per Git repository. The first 200 lines or 25 KB of
`MEMORY.md` load every session; topic files are read on demand. On by default; off with `/memory` or
`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.

**With cleandesk** (ID `claude`): `audit` covers all of the above, managed files included, except subdirectory
files, and lists MCP server names in `.mcp.json`; `AGENTS.md` counts only if no `CLAUDE.md`, `.claude/CLAUDE.md`
or `CLAUDE.local.md` is at the root or above. The memory directory name it derives from the project path is
observed, not documented (unverified). `sync` adds a `Read(...)` and an `Edit(...)` rule per `.agentignore`
pattern to `.claude/settings.json`: under `permissions.deny` for secret files (`.env`, `*.pem`, `id_rsa*` and
similar), else under `permissions.ask` (default) or `permissions.deny` (`--claude-mode deny` or `claude_mode` in
`cleandesk.toml`). It records its rules in `.claude/cleandesk-rules.json` and later removes only those, never
yours; negated patterns are reported and skipped. The `cleandesk guard` hook also asks before off-desk reads and
stops recursive searches through them.

**Sources:** [Memory](https://code.claude.com/docs/en/memory), [Permissions](https://code.claude.com/docs/en/permissions), [Settings](https://code.claude.com/docs/en/settings), [Hooks](https://code.claude.com/docs/en/hooks), [Sandboxing](https://code.claude.com/docs/en/sandboxing), [Skills](https://code.claude.com/docs/en/skills), [Subagents](https://code.claude.com/docs/en/sub-agents), [Tools reference](https://code.claude.com/docs/en/tools-reference), [Commands](https://code.claude.com/docs/en/commands)

## OpenAI Codex

**Loads automatically**
- Project: in each directory from the Git root down to the working directory, the first of `AGENTS.override.md`,
  `AGENTS.md` and the names in `project_doc_fallback_filenames` (empty by default, so no `CLAUDE.md`). Trusted
  projects only. Home: `~/.codex/AGENTS.override.md`, else `~/.codex/AGENTS.md`.
- At most 32 KiB of project files in total (`project_doc_max_bytes`); the file that crosses it is truncated and
  later ones are skipped, with a warning. No import syntax.
- Skill names and paths from `.agents/skills` and `~/.agents/skills`, up to 2% of the context window.

**Keeping files out**
- No ignore file: there is no `.codexignore`, and the request for one (issue #2847) was closed in favor of
  permission profiles (beta) in `config.toml`, where `deny` beats `write` and `write` beats `read`:

  ```toml
  default_permissions = "project-edit"
  [permissions.project-edit]
  extends = ":workspace"
  [permissions.project-edit.filesystem.":workspace_roots"]
  "." = "write"
  "restricted/**" = "deny"
  ```

- The operating-system sandbox enforces a profile for sandboxed commands; MCP servers and approved escalations
  use their own controls, and whether the built-in file tools honor it is not documented (unverified). On Linux,
  WSL and Windows, files created after a process starts are not covered. A user reported the Windows desktop app
  ignoring a profile that the CLI honored (unverified).

**Memory:** Codex Memories, off by default (`[features] memories = true`), keeps summaries of past chats in
`$CODEX_HOME/memories_v2/` and injects them into new sessions.

**With cleandesk** (ID `codex`): `audit` lists the first of `AGENTS.override.md` and `AGENTS.md` at the root and
the first of the two home files; not the files of directories between the root and a deeper working directory,
`project_doc_fallback_filenames` or the size cap. `sync` prints a note; add a profile like the one above.

**Sources:** [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [Permissions](https://learn.chatgpt.com/codex/permissions.md), [Memories](https://learn.chatgpt.com/codex/memories.md), [Skills](https://learn.chatgpt.com/codex/skills.md), [Config reference](https://learn.chatgpt.com/docs/config-file/config-reference), [defaults.toml](https://github.com/openai/codex/blob/main/codex-rs/config/defaults.toml), [agents_md.rs](https://github.com/openai/codex/blob/main/codex-rs/core/src/agents_md.rs), [issue #2847](https://github.com/openai/codex/issues/2847)

## Gemini CLI

Since 2026-06-18 Gemini CLI no longer serves Google AI Pro, Ultra and free individual accounts (Standard and
Enterprise licenses and paid API keys still work). The consumer successor is [Antigravity CLI](#antigravity-cli).

**Loads automatically**
- `GEMINI.md` in the workspace and each parent up to the one holding `.git` (`context.memoryBoundaryMarkers`),
  and, when a tool touches a path, in that directory and its ancestors (just-in-time); trusted folders only.
  `context.fileName` changes the name; `AGENTS.md` is not read by default.
- Home: `~/.gemini/GEMINI.md`, the private memory file (below) and extension context files.
- `@file.md` imports, up to five levels, inside the project root only. A folder tree of the workspace (up to 200
  items). No size limit is documented (unverified).

**Keeping files out**
- `.geminiignore` in the project root, gitignore syntax with `!`; restart after editing. `.gitignore` applies too.
- `read_file` refuses ignored paths. Listing, glob and multi-file reads filter them, but the model can pass
  `respect_gemini_ignore: false` per call (files listed in `context.fileFiltering.customIgnoreFilePaths` survive
  it), and search's `no_ignore: true` skips every ignore file. The shell is not covered, and ignored directories
  still appear by name in the startup tree.

**Memory:** the agent saves facts by editing `GEMINI.md`, `~/.gemini/GEMINI.md` or the private
`~/.gemini/tmp/<project-id>/memory/MEMORY.md`; all of them load in later sessions.

**With cleandesk** (ID `gemini`): `audit` lists the root `GEMINI.md` and `~/.gemini/GEMINI.md`, follows imports
five levels and lists MCP server names in `.gemini/settings.json`; it skips parents, just-in-time files, renamed
context files and the private memory file. `sync` writes `.geminiignore`.

**Sources:** [GEMINI.md](https://geminicli.com/docs/cli/gemini-md/), [Configuration](https://geminicli.com/docs/reference/configuration/), [.geminiignore](https://geminicli.com/docs/cli/gemini-ignore/), [Memory tool](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/memory.md), [memoryDiscovery.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/utils/memoryDiscovery.ts), [memoryImportProcessor.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/utils/memoryImportProcessor.ts), [read-file.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/tools/read-file.ts), [fileDiscoveryService.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/fileDiscoveryService.ts), [getFolderStructure.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/utils/getFolderStructure.ts), [storage.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/config/storage.ts), [transition announcement](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)

## Gemini Code Assist

IDE extensions (VS Code, JetBrains IDEs, Android Studio) and code review on GitHub. Since 2026-06-18 the IDE
extensions no longer serve Google AI Pro, Ultra and free individual accounts; Standard and Enterprise remain.

**Loads automatically**
- Agent mode in VS Code runs Gemini CLI (its `GEMINI.md` files); agent mode in IntelliJ reads `GEMINI.md` or
  `AGENT.md` at the project root. Chat and completion use open files and local codebase context.
- Code review on GitHub: `.gemini/config.yaml` and `.gemini/styleguide.md`.

**Keeping files out**
- `.aiexclude` (gitignore syntax) removes files at or below its directory from the context for generation,
  completion, transformation and chat, and (Enterprise) from code customization indexing. It takes precedence
  over `.gitignore`, of which only the root file is honored. Android Studio reads it anywhere in the project.
- In 2025 the documentation said an empty `.aiexclude` blocks its whole directory and `!` is unsupported; the
  current page shows a negation example (unverified for current versions).
- VS Code settings "Context Exclusion File" and "Context Exclusion Gitignore" (none in JetBrains). VS Code agent
  mode presumably follows `.geminiignore` (unverified). Code review: `ignore_patterns` in `.gemini/config.yaml`.

**Memory:** code review on GitHub has optional server-side memory (`memory_config: { disabled: true }` turns it off).

**With cleandesk** (ID `gemini-code-assist`): `audit` credits it with `GEMINI.md` and `AGENT.md` at the root
(both, when both exist); not the `.gemini/` review files or the Gemini CLI files that agent mode in VS Code also
loads. `sync` writes `.aiexclude`.

**Sources:** [.aiexclude](https://docs.cloud.google.com/gemini/docs/codeassist/create-aiexclude-file), [.aiexclude in 2025](https://web.archive.org/web/20250403151726/https://developers.google.com/gemini-code-assist/docs/create-aiexclude-file), [Agent mode](https://docs.cloud.google.com/gemini/docs/codeassist/use-agentic-chat-pair-programmer), [Code review](https://docs.cloud.google.com/gemini/docs/code-review/customize-repo-review), [Android Studio](https://developer.android.com/studio/gemini/aiexclude), [status announcement](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)

## GitHub Copilot

**Loads automatically**
- Every surface (VS Code, Visual Studio, JetBrains, CLI, cloud agent, code review) reads
  `.github/copilot-instructions.md`, plus each `.github/instructions/**/*.instructions.md` whose `applyTo` matches.
- `AGENTS.md`, the nearest one winning. The cloud agent and the CLI also read `CLAUDE.md` and `GEMINI.md` at the
  root; VS Code chat with the Copilot harness does not. Code review on GitHub.com also reads `REVIEW.md`.
- CLI: also `.claude/CLAUDE.md`, and these files in the directories between the working directory and the root
  and on the path of files it works on; `--no-custom-instructions` turns them all off.
- Home (CLI, VS Code): `~/.copilot/copilot-instructions.md`, `~/.copilot/instructions/**/*.instructions.md`.
  Organization instructions apply on GitHub.com, in the cloud agent and in code review.
- VS Code's Claude and Codex harnesses read those agents' own files. Markdown links in instructions are not
  followed by default. No size limit is documented.

**Keeping files out**
- No ignore file (`.copilotignore` does not exist). Content exclusion is a GitHub setting (Business and
  Enterprise): repository, organization or enterprise Settings > Copilot > Content exclusion, a YAML list such as
  `- "/restricted/**"`. Patterns are fnmatch, case-insensitive, not gitignore: a leading `/` anchors at the
  repository root, a bare name matches anywhere. IDEs pick up changes within 30 minutes.
- Excluded files get no completions, do not inform chat and are not reviewed. Copilot's tools refuse them in VS
  Code, Visual Studio, JetBrains, the CLI, the cloud agent and code review, and paths in commands are checked,
  but indirect access may go unnoticed. Not covered: chat in Xcode and Eclipse, third-party MCP servers,
  symlinks. The documentation calls it "not a filesystem security boundary".
- CLI: `--deny-tool='read(.env)'` (exact or trailing-segment match, no globs), `--excluded-tools`. VS Code:
  `.gitignore`, `files.exclude` and `search.exclude` shape search and the index; whether the read tool honors
  them is not documented (unverified).

**Memory:** Copilot Memory keeps repository facts and user preferences on GitHub, shared across surfaces; facts
expire after 90 days by default, and only some are sent with each prompt. VS Code local memory loads the first
200 lines of `/memories/` (user memory) into every session.

**With cleandesk** (ID `copilot`): `audit` lists the root files above (`applyTo: "**"` counts as always), the two
home locations and MCP server names in `.vscode/mcp.json`; not nested `AGENTS.md`, `REVIEW.md` or organization
instructions. `sync` cannot change the setting: it prints the paths to add in fnmatch form (`/` before anchored
patterns, `/**` after directories, `**/name/**` for `name/`, negations dropped); check them before pasting.

**Sources:** [Instructions support](https://docs.github.com/en/copilot/reference/custom-instructions-support), [Repository instructions](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions), [CLI instructions](https://docs.github.com/en/copilot/how-tos/copilot-cli/add-custom-instructions), [CLI reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference), [Exclude content](https://docs.github.com/en/copilot/how-tos/configure-content-exclusion/exclude-content-from-copilot), [Content exclusion](https://docs.github.com/en/copilot/concepts/context/content-exclusion), [Copilot Memory](https://docs.github.com/en/copilot/concepts/agents/copilot-memory), [VS Code instructions](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference), [VS Code workspace context](https://code.visualstudio.com/docs/copilot/reference/workspace-context), [VS Code memory](https://code.visualstudio.com/docs/agents/run/memory.md), [code review changelog](https://blog.github.com/changelog/2026-06-12-copilot-code-review-new-configurations-and-controls/)

## Cursor

Cursor's documentation is now published as "Grok Build" (docs.grok.com): the editor is the "Agents Window", and a
terminal UI (`grok`) reads other files. File names keep the `.cursor/` prefix.

**Loads automatically**
- `.cursor/rules/**/*.mdc`: `alwaysApply: true` in every chat; `globs` when a matching file is in context;
  `description` when the agent decides; otherwise only on `@`-mention. The editor ignores plain `.md` files there.
- `AGENTS.md` at the root and in subdirectories; `CLAUDE.md` the same way, always applied. Legacy `.cursorrules`,
  which is reported to be ignored in agent mode (unverified).
- Home: user rules in the settings and files in `~/.cursor/rules`; team rules, which admins can enforce.
- `@file` in a rule is not inlined. Rules do not apply to Tab completion.
- Terminal UI: every `.md` in `.grok/rules/`, `.md` and `.mdc` in `.cursor/rules/`, `.md` in `.claude/rules/`, and
  `CLAUDE.md` and `CLAUDE.local.md`, all in full every session (switchable in `~/.grok/config.toml`).

**Keeping files out**
- `.cursorignore` in the project root, gitignore syntax: it blocks the agent's file access, Tab and `@` mentions,
  not the terminal or MCP tools, and protection is not guaranteed. A negation cannot re-include a file in an
  excluded directory; parent-directory files apply only with "Hierarchical .cursorignore" (off by default).
- Also ignored: `.gitignore` matches and a default list (`.env*`, lock files, binaries, media, `*.pdf`, `*.csv`,
  office files, build directories); re-include with `!`. User settings hold a global ignore list, reportedly
  `cursor.general.globalCursorIgnoreList` (unverified); `.cursorindexingignore` is undocumented now (unverified).
- The terminal UI reads neither file. It has `[tools] respect_gitignore` (default false), `[permission]` deny
  rules such as `Read(src/**)`, and a `[sandbox]` deny list enforced by the kernel.

**Memory:** the server-side Memories feature was removed in version 2.1 (November 2025). The terminal UI keeps
cross-session memory (`[memory] enabled`, on by default) in an undocumented location (unverified).

**With cleandesk** (ID `cursor`): `audit` lists `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/**/*.mdc` (classified by
front matter), `.cursorrules`, `~/.cursor/rules/**/*.mdc` and MCP server names in `.cursor/mcp.json`; not the
terminal UI's files or nested `AGENTS.md`. `sync` writes `.cursorignore`.

**Sources:** [Rules](https://docs.grok.com/build/agents-window/rules), [Rules help](https://docs.grok.com/build/agents-window/help/customization/rules.md), [Ignore file](https://docs.grok.com/build/agents-window/reference/ignore-file), [Ignore files help](https://docs.grok.com/build/agents-window/help/customization/ignore-files.md), [Sandbox](https://docs.grok.com/build/agents-window/reference/sandbox), [Terminal UI settings](https://docs.grok.com/build/settings/reference), forum reports on [.cursorrules](https://forum.cursor.com/t/cursorrules-file-silently-ignored-in-agent-mode-with-no-warning/152046), [the global ignore list](https://forum.cursor.com/t/global-cursorignore-negations-do-not-override-gitignore-rules-unless-specific-syntax-used/101263), [.cursorindexingignore](https://forum.cursor.com/t/bring-back-some-form-of-cursorindexingignore/170856) and [Memories](https://forum.cursor.com/t/are-my-memories-gone/144057)

## Windsurf (Devin Desktop)

Windsurf became Devin Desktop on 2026-06-02; its agent is now Devin Local, and legacy Cascade starts no new chats.

**Loads automatically**
- `AGENTS.md`, `AGENTS.local.md` (personal) and `AGENT.md`, always on, at the workspace root and in each directory
  down to the one the agent works in.
- `.devin/rules/*.md` (`trigger: always_on | glob | model_decision | manual`) and `.devin/global_rules.md`; the
  same files under `~/.devin/` apply to every project. Legacy `.windsurf/rules/`, `.windsurf/global_rules.md` and
  `.windsurfrules` are imported by default.
- The shared Devin harness (documented for Devin CLI) also reads `CLAUDE.md`, `.cursor/rules/`, `.claude/`,
  `~/.config/devin/AGENTS.md` and `~/.claude/CLAUDE.md`; subdirectory files load on first access, and
  `read_config_from` switches the sources.
- Legacy Windsurf: `~/.codeium/windsurf/memories/global_rules.md` (6,000 characters) and `.windsurf/rules/*.md`
  (12,000 characters per file).

**Keeping files out**
- `.devinignore` in the repository root (legacy `.codeiumignore` works the same), gitignore syntax, covers
  indexing, Tab and DeepWiki only: "`.devinignore` does not block the file tools of Devin Local". The
  documentation contradicts itself on whether `.windsurfignore` is still read (unverified).
- The "Gitignore access" toggle, when off, keeps the agent's file tools out of gitignored paths (not shell or
  search); its default is stated both ways (unverified).
- Permission rules (`Deny`, `Ask`, `Allow`) for reads, writes, commands, fetches and MCP, per project, user or
  organization; deny wins. With sandboxing on, a deny like `Read(**/*.pem)` also hides paths from sandboxed commands.

**Memory:** legacy Cascade memories were kept in `~/.codeium/windsurf/memories/`, per workspace, and retrieved when
judged relevant. Devin Local replaces memories with rules and skills.

**With cleandesk** (ID `windsurf`): `audit` lists the root files above, `AGENT.md` included (rules classified by
`trigger`), `.cursor/rules/*.mdc`, `CLAUDE.md`, `~/.devin/global_rules.md`, `~/.devin/rules/`,
`~/.config/devin/AGENTS.md` and the legacy global rules; not legacy `.windsurf/global_rules.md`, `.claude/`,
`~/.claude/CLAUDE.md` or nested files. `sync` writes `.devinignore` (and keeps `.codeiumignore` in step when
present), which keeps files out of the index only; add `Read(...)` deny rules by hand for the agent.

**Sources:** [FAQ](https://docs.devin.ai/desktop/devin-desktop-faq.md), [Cascade](https://docs.devin.ai/desktop/cascade.md), [Customizations](https://docs.devin.ai/desktop/devin-local/customizations.md), [Devin CLI rules](https://docs.devin.ai/cli/extensibility/rules.md), [.devinignore](https://docs.devin.ai/desktop/context-awareness/devin-ignore.md), [Advanced](https://docs.devin.ai/desktop/advanced.md), [Permissions](https://docs.devin.ai/desktop/devin-local/permissions.md), [Permission syntax](https://docs.devin.ai/cli/reference/permissions.md), [Cascade memories](https://docs.devin.ai/windsurf/plugins/cascade/memories.md), [Windsurf docs, April 2026](https://web.archive.org/web/20260413124857/https://docs.windsurf.com/windsurf/cascade/memories)

## JetBrains AI Assistant and Junie

**Loads automatically**
- AI Assistant chat: `.aiassistant/rules/*.md`, added to each chat; each rule's type (Always, Manually, By model
  decision, By file patterns, Off) is set in the IDE.
- Agents in AI Assistant use their own files: Claude Agent reads `CLAUDE.md`, Junie and Codex read `AGENTS.md`.
- Junie, first match wins: a file named by `JUNIE_GUIDELINES_FILENAME`; else `.junie/AGENTS.md` alone; else
  `AGENTS.md` with `.junie/playbook.md` and `.junie/rules/*.md`; else legacy `.junie/guidelines.md`. Home:
  `~/.junie/AGENTS.md`. Untrusted projects load no project guidelines. No size limit documented (unverified).

**Keeping files out**
- `.aiignore` in the project root, gitignore syntax, once "Enable .aiignore" is checked (Settings | Tools | AI
  Assistant | Project Settings); `.cursorignore`, `.codeiumignore` or `.aiexclude` work too. Blocked actions show
  "AI Has No Access to This File".
- Not covered: cloud code completion and next edit suggestions (IDE 2026.2.2 and later) and third-party agents
  (Claude Agent, Codex). Whether `.gitignore` is honored is not stated (unverified).
- Junie asks before touching listed files instead of refusing. An empty `.noai` file turns AI Assistant off for
  the project. Junie CLI: `~/.junie/allowlist.json` (prompt categories `readSecretFile`, `readOutsideProject`).

**Memory:** Junie keeps "project memory" in an undocumented place; AI Assistant documents none (both unverified).

**With cleandesk** (ID `jetbrains`): `audit` lists all the files above as always loaded, without Junie's
first-match order or the IDE rule types. `sync` writes `.aiignore`; check "Enable .aiignore" once per project.

**Sources:** [Project rules](https://www.jetbrains.com/help/ai-assistant/configure-project-rules.html), [Agent behavior](https://www.jetbrains.com/help/ai-assistant/configure-agent-behavior.html), [Junie in AI Assistant](https://www.jetbrains.com/help/ai-assistant/junie-agent.html), [Restrict AI Assistant](https://www.jetbrains.com/help/ai-assistant/disable-ai-assistant.html), [Project settings](https://www.jetbrains.com/help/ai-assistant/settings-reference-project-settings.html), [Junie guidelines](https://junie.jetbrains.com/docs/guidelines-and-memory.html), [Junie CLI configuration](https://junie.jetbrains.com/docs/junie-cli-configuration.html), [Junie CLI allowlist](https://junie.jetbrains.com/docs/action-allowlist-junie-cli.html)

## Zed

**Loads automatically**
- Only the first file found at the project root, in this order: `.rules`, `.cursorrules`, `.windsurfrules`,
  `.clinerules`, `.github/copilot-instructions.md`, `AGENT.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`; a stray
  `.cursorrules` hides `AGENTS.md`. Subdirectory files are not described (unverified).
- Home: `~/.config/zed/AGENTS.md`. A skills catalog (names and descriptions) from `~/.agents/skills/` and the
  project's `.agents/skills/`. External agents (ACP) read their own files. No size limit documented (unverified).

**Keeping files out**
- No ignore file. `private_files` (default `**/.env*`, `**/*.pem`, `**/*.key`, `**/*.cert`, `**/*.crt`,
  `**/secrets.yml`) and `file_scan_exclusions` in `settings.json` or `.zed/settings.json`: the Zed Agent's
  `read_file` refuses matches, `grep` drops them and `list_directory` skips them. Repeat the defaults when you add
  a path such as `restricted/**`.
- Not covered: the terminal tool (even sandboxed, it "can read most of the filesystem") and external agents.
  Whether the agent's tools skip gitignored files is not documented (unverified).

**With cleandesk** (ID `zed`): `audit` lists the first matching project file and `~/.config/zed/AGENTS.md`.
`sync` prints a note; add the paths to `private_files` or `file_scan_exclusions` by hand.

**Sources:** [Instructions](https://zed.dev/docs/ai/instructions.md), [All settings](https://zed.dev/docs/reference/all-settings.md), [Sandboxing](https://zed.dev/docs/ai/sandboxing.md), [Skills](https://zed.dev/docs/ai/skills.md), [read_file_tool.rs](https://github.com/zed-industries/zed/blob/main/crates/agent/src/tools/read_file_tool.rs)

## Cline

**Loads automatically**
- Every Markdown file in `.clinerules/` (legacy layout) and `.cline/rules/` (current), or a single `.clinerules`
  file; the root `AGENTS.md`; and, each behind a toggle that is on by default, `.cursorrules`,
  `.cursor/rules/*.mdc` and `.windsurfrules`. `CLAUDE.md` is not read.
- Rules are always active unless `paths:` front matter limits them to matching files in context.
- Home: `~/.cline/rules/`, `~/Documents/Cline/Rules/`, `~/Cline/Rules/` (WSL and headless) and
  `~/.agents/AGENTS.md`. No import syntax or size limit.

**Keeping files out**
- `.clineignore` at each workspace root, gitignore syntax plus `!include <file>`. It filters file lists, automatic
  context and search, refuses file tools on matches, and blocks commands that start with `cat`, `less`, `more`,
  `head`, `tail`, `grep`, `awk` or `sed` (or PowerShell equivalents) on matching paths. `@` mentions bypass it.
- It "will be deprecated soon" and "is not a security or access-control boundary". Replacements: a `PreToolUse`
  hook (`PreToolUse_ClineignoreGuard.sh`) that cancels reads, edits and commands on ignored paths but does not
  filter search or listings, or the "Block Ignored File Access" plugin (`.gitignore`, file tools only).

**Memory:** none built in; "Memory Bank" is a rule that tells the agent to keep Markdown files in `memory-bank/`.

**With cleandesk** (ID `cline`): `audit` lists the files above, `~/Cline/Rules/` included, classifying rules by
`paths` (and `.cursor/rules/` by `alwaysApply`). `sync` writes `.clineignore`.

**Sources:** [Rules](https://docs.cline.bot/customization/cline-rules), [.clineignore](https://docs.cline.bot/customization/clineignore), [Deprecations](https://docs.cline.bot/resources/deprecations), [Memory Bank](https://docs.cline.bot/best-practices/memory-bank), [paths.ts](https://github.com/cline/cline/blob/main/sdk/packages/shared/src/storage/paths.ts), [external-rules.ts](https://github.com/cline/cline/blob/main/apps/vscode/src/core/context/instructions/user-instructions/external-rules.ts), [ClineIgnoreController.ts](https://github.com/cline/cline/blob/main/apps/vscode/src/core/ignore/ClineIgnoreController.ts)

## Roo Code

Archived on 2026-05-15 (v3.54.0); installed copies still work, and [Kilo Code](#kilo-code) inherited most mechanisms.

**Loads automatically**
- `.roo/rules/` (recursive); only if it yields nothing, `.roorules`, then legacy `.clinerules`. Mode rules in
  `.roo/rules-{mode}/` load only in that mode.
- `AGENTS.md` (fallback `AGENT.md`) and personal `AGENTS.local.md` at the root (`roo-cline.useAgentRules`, on by
  default); subfolder files only with `enableSubfolderRules`.
- Home: `~/.roo/rules/`, loaded before project rules. No import syntax or size limit documented.

**Keeping files out**
- `.rooignore` at the workspace root, gitignore syntax: `read_file`, `write_to_file` and `apply_diff` refuse
  matches; listings and mentions filter or lock-mark them; `execute_command` is blocked only for a fixed list of
  reading commands (`cat`, `grep`, ...). It "does not create a system-level sandbox". Indexing skips matches too.

**With cleandesk** (ID `roo`): `audit` lists the first of `AGENTS.md` and `AGENT.md`, `AGENTS.local.md`, and
`.roo/rules/`, `.roorules`, `.clinerules` and `~/.roo/rules/`, all as always loaded, without the fallback order
of the rule files; not mode rules or subfolder files. `sync` writes `.rooignore`.

**Sources:** [Custom instructions](https://roocodeinc.github.io/Roo-Code/features/custom-instructions), [.rooignore](https://roocodeinc.github.io/Roo-Code/features/rooignore), [Codebase indexing](https://roocodeinc.github.io/Roo-Code/features/codebase-indexing), [custom-instructions.ts](https://github.com/RooCodeInc/Roo-Code/blob/main/src/core/prompts/sections/custom-instructions.ts)

## Kilo Code

Kilo is now built on OpenCode (VS Code extension v7, Kilo CLI) and configured in `kilo.json` or `kilo.jsonc`; the
legacy extension used `.kilocode/`. A "v2" configuration is documented in the repository, but whether shipped
builds use it is unclear (unverified).

**Loads automatically**
- `AGENTS.md` from the working directory up to the Git root (fallbacks: `AGENT.md` in the documentation;
  `CLAUDE.md`, then the deprecated `CONTEXT.md`, in the source); a subdirectory's `AGENTS.md` is injected when
  the agent reads files there.
- Home: the first of `$KILO_CONFIG_DIR/AGENTS.md`, `~/.config/kilo/AGENTS.md` and `~/.claude/CLAUDE.md`.
  `instructions` in `kilo.jsonc` adds paths, globs or URLs.
- Legacy files still loaded: `.kilocode/rules/`, `.kilocoderules`, `.kilocode/rules-{mode}/`, `~/.kilocode/rules/`.
- Includes: `{file:relative-path}` in rules. `KILO_DISABLE_CLAUDE_CODE=1` skips all `CLAUDE.md` files.

**Keeping files out**
- Permissions in `kilo.jsonc`, per tool, last match wins:
  `{"permission": {"read": {"*": "allow", "restricted/**": "deny"}, "edit": {"restricted/**": "deny"}}}`. The
  "v2" shape is an ordered list of entries such as `{"action": "read", "resource": "restricted/*", "effect": "deny"}`.
- Legacy `.kilocodeignore` is converted into `read` and `edit` deny rules; it "does not filter shell commands or
  search results". Listing and search honor `.gitignore` and `.ignore`.

**Memory:** Kilo Memory, opt-in (`/memory on`), lives in `~/.local/share/kilo/memory/<project>-<hash>/`; an index
is injected at session start. The "v2" notes say memory is postponed (unverified).

**With cleandesk** (ID `kilo`): `audit` lists the first of `AGENTS.md`, `AGENT.md` and `CLAUDE.md`,
`.kilocode/rules/`, and the first of `~/.config/kilo/AGENTS.md` and `~/.claude/CLAUDE.md`; not `CONTEXT.md`,
`$KILO_CONFIG_DIR`, the other legacy files, `instructions` or includes. `sync` writes `.kilocodeignore`; for the
current mechanism, add the paths to `permission.read` and `permission.edit` by hand.

**Sources:** [AGENTS.md](https://kilo.ai/docs/customize/agents-md), [Custom rules](https://kilo.ai/docs/customize/custom-rules), [.kilocodeignore and permissions](https://kilo.ai/docs/customize/context/kilocodeignore), [Memory](https://kilo.ai/docs/customize/context/memory), [instruction.ts](https://github.com/Kilo-Org/kilocode/blob/main/packages/opencode/src/session/instruction.ts), [v2 config](https://github.com/Kilo-Org/kilocode/blob/main/packages/kilo-docs/pages/v2/config.md), [rules migration](https://github.com/Kilo-Org/kilocode/blob/main/packages/opencode/src/kilocode/docs/rules-migration.md)

## Aider

Aider is not a free-roaming agent: the model sees a repository map and the files the user adds.

**Loads automatically**
- Nothing by default. Conventions load only when named: `--read CONVENTIONS.md`, `/read`, or `read:` in
  `.aider.conf.yml`. `AGENTS.md` is not read unless listed there.

**Keeping files out**
- `.aiderignore` in the Git root, gitignore syntax: matching files leave the repository map, autocompletion and
  `/add`. Gitignored files cannot be added unless `--add-gitignore-files` is given. `/read` of an explicit path and
  `/run` output are not covered.

**With cleandesk** (ID `aider`): `audit` lists nothing, not even files named in `read:`. `sync` writes `.aiderignore`.

**Sources:** [Conventions](https://aider.chat/docs/usage/conventions.html), [Options](https://aider.chat/docs/config/options.html), [FAQ](https://aider.chat/docs/faq.html), [args.py](https://github.com/Aider-AI/aider/blob/main/aider/args.py), [repo.py](https://github.com/Aider-AI/aider/blob/main/aider/repo.py)

## Continue

VS Code and JetBrains extensions, and the `cn` CLI (alpha).

**Loads automatically**
- `.continue/rules/*.md` (and rules in `config.yaml`): `alwaysApply: true` always; `globs` or `regex` on files in
  context; `description` when the agent pulls the rule in; no front matter means always. Not used for autocomplete.
- IDE: the first of `AGENTS.md`, `AGENT.md` and `CLAUDE.md` at the root; the source may check only `AGENTS.md`
  (unverified). `cn`: the first of those or `CODEX.md`, plus `~/.continue/rules/`.

**Keeping files out**
- `.continueignore` at the root and `~/.continue/.continueignore`, gitignore syntax, plus `.gitignore`: indexing,
  directory walks, grep and autocomplete. Not `read_file`, which checks only a built-in list of secret files.
- `cn`: `~/.continue/permissions.yaml` with `allow`, `ask` and `exclude` tool patterns; excluding `Read` for a
  path glob is not documented (unverified).

**With cleandesk** (ID `continue`): `audit` lists `.continue/rules/` (by front matter) and the first of
`AGENTS.md`, `AGENT.md` and `CLAUDE.md`; not `CODEX.md`, `~/.continue/rules/` or rules in `config.yaml`. `sync`
writes `.continueignore`.

**Sources:** [Rules](https://docs.continue.dev/customize/deep-dives/rules), [.continueignore](https://docs.continue.dev/reference/deprecated-codebase), [CLI tool permissions](https://docs.continue.dev/cli/tool-permissions), [loadMarkdownRules.ts](https://github.com/continuedev/continue/blob/main/core/config/markdown/loadMarkdownRules.ts), [systemMessage.ts](https://github.com/continuedev/continue/blob/main/extensions/cli/src/systemMessage.ts), [readFile.ts](https://github.com/continuedev/continue/blob/main/core/tools/implementations/readFile.ts)

## Augment Code

**Loads automatically**
- IDE: `.augment/rules/` at the workspace root (`type: always_apply` by default, `agent_requested` or `manual`),
  legacy `.augment-guidelines`, and `AGENTS.md` and `CLAUDE.md` from the working file's directory up to the root.
- Home: `~/.augment/user-guidelines.md` and `~/.augment/rules/` (always applied).
- Auggie CLI: also `.mdc` rules, `AGENTS.md` (else `CLAUDE.md`) in each parent and lazily near files it touches,
  and `SYSTEM.md` (replaces the system prompt) or `APPEND_SYSTEM.md` (appends) in `.augment/` or `~/.augment/`.
- Limits: user guidelines 24,576 characters; workspace guidelines and rules 49,512 together.

**Keeping files out**
- `.augmentignore` at the workspace root, gitignore syntax; `!pattern` re-includes gitignored paths. Documented
  for indexing only; one user report says the agent can still read ignored files (unverified).
- Auggie CLI `toolPermissions` (`allow`, `deny`, `ask-user`, policies) match tool names; only `bash` has a pattern
  field, so a path-level read deny needs a script or webhook policy (unverified). Not enforced in the IDE.

**Memory:** the agent proposes memories and the user approves them. They are kept in a local file whose path is
undocumented; one report places it under `~/.augment/` (unverified).

**With cleandesk** (ID `augment`): `audit` lists `.augment/rules/*.md` (by `type`), `.augment-guidelines`,
`AGENTS.md`, `CLAUDE.md`, and `~/.augment/user-guidelines.md` and `~/.augment/rules/` as always loaded; not
`.mdc` rules, the CLI's parent and lazily loaded files or the system prompt files. `sync` writes `.augmentignore`.

**Sources:** [Guidelines and rules](https://docs.augmentcode.com/setup-augment/guidelines), [CLI rules](https://docs.augmentcode.com/cli/rules.md), [Workspace indexing](https://docs.augmentcode.com/setup-augment/workspace-indexing.md), [CLI permissions](https://docs.augmentcode.com/cli/permissions.md), [Memory review](https://www.augmentcode.com/blog/how-we-built-memory-review)

## Kiro

IDE, CLI (which replaced the Amazon Q Developer CLI) and web.

**Loads automatically**
- `.kiro/steering/*.md` and `~/.kiro/steering/`, with `inclusion: always` (default), `fileMatch`
  (`fileMatchPattern`), `manual` or `auto` (`name`, `description`); CLI V1 and V2 load only `always` files.
- `AGENTS.md` (root, subdirectories, `~/.kiro/steering/`), always included; `CLAUDE.md` is undocumented (unverified).
- Includes: `#[[file:<path>]]` (also line ranges and `#[[folder:<dir>]]`). Size warnings above 40,000 characters
  for one file or 100,000 in total.

**Keeping files out**
- `.kiroignore` in the root or any subdirectory, `~/.kiro/settings/kiroignore` and Git's `core.excludesfile`,
  gitignore syntax: blocked files "stay blocked regardless of which tool tries to read them" and leave search
  results. Shell commands and indexing are not addressed (unverified). `kiroAgent.agentIgnoreFiles` chooses the
  files; whether `.gitignore` blocks reads by default is not documented (unverified).
- `permissions.yaml` (user `~/.kiro/settings/`, workspace `~/.kiro/workspace-roots/<hash>/`, enterprise managed),
  where the most restrictive effect wins: `rules: [{capability: fs_read, effect: deny, match: ["**/restricted/**"]}]`.

**Memory:** off by default; `~/.kiro/memories/` (or synced, `~/.kiro/identities/<user>/`), retrieved on a match.

**With cleandesk** (ID `kiro`): `audit` lists the root `AGENTS.md` and both steering directories (by `inclusion`),
without includes or nested `AGENTS.md`. `sync` writes `.kiroignore`.

**Sources:** [Steering](https://kiro.dev/docs/steering/), [.kiroignore](https://kiro.dev/docs/kiroignore/), [Permissions](https://kiro.dev/docs/permissions/), [Memory](https://kiro.dev/docs/memory/), [Migrating from Amazon Q](https://kiro.dev/docs/upgrade-guides/migrating-from-q/)

## Crush

**Loads automatically**
- Every file of a fixed list found in the working directory, combined: `AGENTS.md`, `CRUSH.md`, `CLAUDE.md`,
  `CLAUDE.local.md`, `GEMINI.md`, `.cursorrules`, `.cursor/rules/`, `.github/copilot-instructions.md`,
  `CRUSH.local.md`, and case variants. More with `context_paths`.
- Home: `~/.config/crush/CRUSH.md` and `~/.config/AGENTS.md`. No conditional rules, imports or size limit;
  `crush --clean` loads no context files.

**Keeping files out**
- `.crushignore` (root or subdirectories) and `~/.config/crush/ignore`, gitignore syntax, plus `.gitignore`:
  listing, glob and grep only. The `view` tool ignores it.
- No path-based read deny; tools can be disabled (`disabled_tools`), and a `PreToolUse` hook, run in a "largely
  Claude Code-compatible" way, can block reads.

**With cleandesk** (ID `crush`): `audit` lists the files above, `CLAUDE.local.md` included, and both home files,
but classifies `.cursor/rules/` by `alwaysApply` although Crush loads every file there; it skips `CRUSH.local.md`,
the case variants and `context_paths`. `sync` writes `.crushignore`.

**Sources:** [config.go](https://github.com/charmbracelet/crush/blob/main/internal/config/config.go), [Global context](https://github.com/charmbracelet/crush/blob/main/docs/advanced/03-global-context.md), [Permissions](https://github.com/charmbracelet/crush/blob/main/docs/configuration/03-permissions.md)

## Warp

**Loads automatically**
- The rules file of the root and of the current directory: `AGENTS.md`, or `WARP.md`, which wins if both exist. A
  subdirectory's file is included best effort when files there are edited. Global rules: Warp Drive and
  `~/.agents/AGENTS.md`. Other tools' files are not read.

**Keeping files out**
- Codebase Context (an index of Git repositories) honors `.gitignore`, `.warpindexingignore`, `.cursorignore`,
  `.cursorindexingignore` and `.codeiumignore`; the agent can still read files with `grep` or `sed`.
- `settings.toml` profiles: `read_files` (`always_ask`, `always_allow`, `agent_decides`), `directory_allowlist`
  (there is no deny list), `command_denylist` (forces approval unless auto-approve bypasses it).

**Memory:** Agent Memory (research preview, per team) injects relevant memories at task start.

**With cleandesk** (ID `warp`): `audit` lists `WARP.md`, else `AGENTS.md`, and `~/.agents/AGENTS.md`; not Warp
Drive rules or subdirectory files. `sync` writes `.warpindexingignore`.

**Sources:** [Rules](https://docs.warp.dev/agents/capabilities/rules), [Codebase Context](https://docs.warp.dev/agents/capabilities/codebase-context.md), [Permissions and profiles](https://docs.warp.dev/agents/cli/permissions-and-profiles.md), [Agent Memory](https://docs.warp.dev/agents/agent-memory/)

## Qwen Code

**Loads automatically**
- `QWEN.md` and `AGENTS.md` (`context.fileName`) up to the Git root, and `.qwen/QWEN.local.md` (personal).
  `CLAUDE.md` only if added to `context.fileName`. Rules in `.qwen/rules/` take a `trigger` (`always_on`,
  `manual`, `glob`, `model_decision`) according to the source, not the user documentation (unverified).
- Home: `~/.qwen/QWEN.md`, `~/.qwen/AGENTS.md`. `@path` imports, relative to the file. Warns above 40,000 characters.
- The memory index (below), in every session.

**Keeping files out**
- `.qwenignore` and, by default, `.agentignore` and `.aiignore` (`context.fileFiltering.customIgnoreFiles`) in the
  project root, gitignore syntax; restart after editing. File read, multi-file read, glob, edit and listing refuse
  or filter matches; shell commands are not filtered (unverified).
- Permissions in the settings, in the style of Claude Code: `{"permissions": {"deny": ["Read(./restricted/**)"]}}`.
  `Read(...)` covers read, grep, glob and listing, and `Read`, `Edit` and `WebFetch` rules also apply to
  equivalent shell commands (`cat`, `grep`, `cp`; not unknown ones such as `git`).

**Memory:** managed auto-memory is on by default. Memories go to `~/.qwen/projects/<encoded-path>/memory/`, and
the `MEMORY.md` index (up to 200 lines or 25,000 UTF-16 code units) loads into every session. Turn it off with
`memory.enableManagedAutoMemory: false`.

**With cleandesk** (ID `qwen`): `audit` lists the files above (rules as always loaded) and follows imports five
levels, a depth taken from Gemini CLI (Qwen documents none); it does not read the memory index. `sync` only
prints a note, since Qwen reads `.agentignore` itself; add `Read(...)` deny rules by hand to cover shell commands.

**Sources:** [Memory](https://qwenlm.github.io/qwen-code-docs/en/users/features/memory/), [.qwenignore](https://qwenlm.github.io/qwen-code-docs/en/users/configuration/qwen-ignore/), [Settings](https://github.com/QwenLM/qwen-code/blob/main/docs/users/configuration/settings.md), [memory-constants.ts](https://github.com/QwenLM/qwen-code/blob/main/packages/core/src/utils/memory-constants.ts)

## Goose

Current documentation is at goose-docs.ai; older pages that describe `.gooseignore` are obsolete.

**Loads automatically**
- `.goosehints` and `AGENTS.md` (`CONTEXT_FILE_NAMES`; add `CLAUDE.md` there to read it) in each directory up to
  the Git root, and nested ones when a tool first touches their directory. Needs the Developer extension.
- Home: `~/.config/goose/<name>` for each context file name (`.goosehints`, `AGENTS.md`), and `~/.agents/AGENTS.md`.
- `@file.md` inlines a file: depth 3, 64 references, 1 MiB in total, inside the project, gitignored files skipped
  (from the source). `GOOSE_MOIM_MESSAGE_FILE` adds text to every turn.

**Keeping files out**
- No ignore file since 2026. The tree tool honors `.gitignore` and `.ignore`, but nothing blocks an explicit read
  or a shell command. Permissions are per tool (Always Allow, Ask Before, Never Allow), not per path.

**Memory:** the Memory extension (off until enabled) keeps `.goose/memory/` and `~/.config/goose/memory/` and
loads all memories at session start.

**With cleandesk** (ID `goose`): `audit` lists `.goosehints`, `AGENTS.md` and the three home files above, and
follows imports three levels; not nested files, other `CONTEXT_FILE_NAMES` or memory. `sync` prints a note.

**Sources:** [Using .goosehints](https://goose-docs.ai/docs/guides/context-engineering/using-goosehints), [Persistent instructions](https://goose-docs.ai/docs/guides/context-engineering/using-persistent-instructions), [Tool permissions](https://goose-docs.ai/docs/guides/managing-tools/tool-permissions), [Memory extension](https://goose-docs.ai/docs/mcp/memory-mcp), [issue #10343](https://github.com/aaif-goose/goose/issues/10343), [load_hints.rs](https://github.com/aaif-goose/goose/blob/main/crates/goose/src/hints/load_hints.rs)

## OpenCode

The documentation describes "V2"; V1 configuration is still supported. The Tabnine Plugin for OpenCode, which
replaces the Tabnine CLI, uses the same files and permissions.

**Loads automatically**
- Every `AGENTS.md` from the working directory up toward the home directory (or the project root outside home),
  with `CLAUDE.md` for directories without one; nested files lazily, when the agent reads or lists there.
- Home: `~/.config/opencode/AGENTS.md`, else `~/.claude/CLAUDE.md`. `instructions` in `opencode.json(c)` adds
  paths, globs or URLs. `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` skips the `CLAUDE.md` files.
- No import syntax (whether `@file` references are expanded is unverified) and no size limit.

**Keeping files out**
- No ignore file. Search (ripgrep) honors `.gitignore`, `.ignore` and `.rgignore`; an explicit `read` obeys only
  the permissions.
- V2 permissions are an ordered list under `"permissions"`, last match wins, unmatched actions ask:
  `{"action": "read", "resource": "*", "effect": "allow"}` followed by
  `{"action": "read", "resource": "restricted/*", "effect": "deny"}`; `*` matches across `/`. The default policy
  allows everything except `.env` reads (ask). V1: `"permission": {"read": {"restricted/*": "deny"}}`.

**With cleandesk** (ID `opencode`): `audit` lists the first of `AGENTS.md` and `CLAUDE.md` at the root,
`AGENTS.md` in each parent directory up to the home directory, and the first of `~/.config/opencode/AGENTS.md`
and `~/.claude/CLAUDE.md`; not the `CLAUDE.md` fallback in parent directories, nested files or `instructions`.
`sync` prints a note; add `read` and `edit` deny rules by hand.

**Sources:** [Rules](https://opencode.ai/docs/rules/), [Permissions](https://opencode.ai/docs/permissions/), [Migrating from V1](https://opencode.ai/docs/migrate-v1/), [ripgrep.ts](https://github.com/anomalyco/opencode/blob/dev/packages/core/src/ripgrep.ts), [Tabnine migration](https://docs.tabnine.com/main/getting-started/tabnine-plugin-for-opencode/migrating-from-tabnine-cli.md)

## Amp

**Loads automatically**
- `AGENTS.md` (else `AGENT.md` or `CLAUDE.md`) in the working directory and every parent up to `$HOME`, and in a
  subdirectory once a file there is read; `.claude/rules/` at the root.
- Home: `~/.config/amp/AGENTS.md`, `~/.config/AGENTS.md`; system-wide `/etc/ampcode/AGENTS.md` and
  `/Library/Application Support/ampcode/AGENTS.md`.
- `@`-mentions in these files import other files (relative, `@~/`, globs; not in code blocks); a mentioned file
  with `globs:` or `paths:` loads only after a matching file is touched. No depth limit is documented.
- `AMP_IGNORE_GUIDANCE_FILES` (colon-separated globs) skips guidance files.

**Keeping files out**
- No ignore file documented (unverified); fuzzy search skips gitignored paths. Amp runs tools without asking by
  default; `amp.tools.disable` turns tools off. A plugin handling `tool.call` could reject reads of given paths,
  though the documentation shows no example (unverified).

**Memory:** no first-party store (unverified); the agent can read earlier threads, which are stored on the server.

**With cleandesk** (ID `amp`): `audit` lists the first of `AGENTS.md`, `AGENT.md` and `CLAUDE.md` at the root,
`AGENTS.md` in each parent directory up to the home directory, `.claude/rules/` and both home files, and follows
imports five levels; not the parent-directory fallbacks, system-wide files or glob imports. `sync` prints a note.

**Sources:** [AGENTS.md](https://ampcode.com/docs/customize/agents-md), [CLI settings](https://ampcode.com/docs/cli/settings), [Plugins](https://ampcode.com/docs/customize/plugins), [Legacy permission rules](https://ampcode.com/docs/legacy-permissions-rules.txt), [Threads](https://ampcode.com/docs/threads)

## Amazon Q Developer

Support for the IDE plugins ends on 2027-04-30, and AWS points users to [Kiro](#kiro). The Q Developer CLI became
Kiro CLI, where Amazon Q rules keep working.

**Loads automatically**
- IDE: every Markdown file in `.amazonq/rules/` (subfolders included), toggleable per chat. Whether `AGENTS.md`
  or `CLAUDE.md` is read is not documented (unverified).
- CLI default agent: `AmazonQ.md`, `README.md` and `.amazonq/rules/**/*.md`.

**Keeping files out**
- No ignore file; the workspace index skips `.gitignore` matches. The CLI agent configuration takes
  `{"toolsSettings": {"fs_read": {"deniedPaths": ["./restricted/**"]}}}` (gitignore-like globs, deny before allow)
  for `fs_read` only, not `execute_bash`. No path deny was found for the IDE (unverified).

**Memory:** "Generate Memory Bank" writes four files to `.amazonq/rules/memory-bank/`, which then load like rules.

**With cleandesk** (ID `amazonq`): `audit` lists `.amazonq/rules/` and `AmazonQ.md`, not `README.md`; `sync`
prints a note.

**Sources:** [Project rules](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/context-project-rules.md), [Memory bank](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/context-memory-bank.html), [Workspace context](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/workspace-context.html), [End of support](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/q-developer-ide-end-of-support.md), [CLI default agent](https://github.com/aws/amazon-q-developer-cli/blob/main/docs/default-agent-behavior.md), [CLI built-in tools](https://github.com/aws/amazon-q-developer-cli/blob/main/docs/built-in-tools.md)

## Factory Droid

**Loads automatically**
- `AGENTS.md` (or `agents.md`, `Agents.md`, `CLAUDE.md`, `Claude.md`) from the working directory up to the Git
  root, at each level in the directory itself and in `.factory/`, `.agents/` and `.agent/`; personal copies in
  `~/.factory/`, `~/.agents/`, `~/.agent/`. `DESIGN.md` loads as design guidelines.
- Nested files load when Droid reads, edits, lists or searches there (not through shell commands).
- Caps: 80,000 characters at start, 40,000 per later discovery. No import syntax.

**Keeping files out**
- No ignore file. With `"sandbox": {"enabled": true}`, `sandbox.filesystem.denyRead` (paths such as
  `~/.aws/credentials`) is checked by the Read, Grep, LS, Glob, Edit, Create and ApplyPatch tools and enforced for
  shell commands by the kernel (Seatbelt, bubblewrap and seccomp, MXC or WSL2). Settings live in
  `.factory/settings.json` or `~/.factory/settings.json`. `permissionRules` govern shell commands only.

**With cleandesk** (ID `factory`): `audit` lists `AGENTS.md` and `CLAUDE.md` at the root; not the context
directories, the home directories or `DESIGN.md`. `sync` prints a note; add the paths to `denyRead` by hand.

**Sources:** [AGENTS.md](https://docs.factory.com/harness/agents-md.md), [Settings](https://docs.factory.com/cli/configuration/settings.md), [Sandbox](https://docs.factory.com/autonomy-and-safety/sandbox.md), [Permission rules](https://docs.factory.com/autonomy-and-safety/permission-rules.md), [Memory management](https://docs.factory.com/guides/power-user/memory-management.md)

## Antigravity CLI

The consumer successor to Gemini CLI (`agy`); the Antigravity app reads the same rules.

**Loads automatically**
- `AGENTS.md`, `GEMINI.md` and `.agents/rules/*.md` in the workspace and each parent up to the repository root.
  Home: `~/.gemini/AGENTS.md`, `~/.gemini/GEMINI.md`, `~/.gemini/config/AGENTS.md`, `~/.gemini/config/GEMINI.md`
  and `~/.gemini/config/rules/*.md`.
- Rule triggers `always_on`, `model_decision`, `glob` and `manual` (not in the CLI). Each file is cut at 24,000
  bytes; always-on rules share 20,000 tokens, and the overflow is reduced to pointers.

**Keeping files out**
- No ignore file is documented. In Strict mode the agent "respects `.gitignore` rules" and stays inside the
  workspace; a forum report says gitignored files were still readable in 2.5.5 (unverified).

**With cleandesk** (ID `antigravity`): `audit` lists the three root sources and the five home sources, all as
always loaded, without `trigger` classes. `sync` prints a note (no ignore file; Strict mode honors `.gitignore`);
with no marker file, name it with `--target antigravity`.

**Sources:** [Rules](https://antigravity.google/docs/rules.md), [Migrating from Gemini CLI](https://antigravity.google/docs/gcli-migration), [Settings](https://antigravity.google/docs/settings.md), [forum report](https://discuss.ai.google.dev/t/ag-ide-gitignore-access/179272)

## OpenHands

**Loads automatically**
- `AGENTS.md` at the repository root, in full; also `AGENT.md` and `.cursorrules`, and `CLAUDE.md` or `GEMINI.md`
  with the matching model family. Nested copies become path-scoped rules (gitignored ones are skipped).
- Legacy `.openhands/microagents/repo.md` (always) and trigger-less skills in `.openhands/skills/` (in full).
  Skills in `.agents/skills/` and `~/.agents/skills/` load by keyword, path or description.

**Keeping files out**
- No ignore file or path permission was found (unverified). The agent runs in a sandboxed runtime and can read
  what is mounted, so keep material out of the mounted workspace.

**With cleandesk** (ID `openhands`): `audit` lists `.openhands/microagents/repo.md`, `AGENTS.md`, `AGENT.md` and
`.cursorrules`; not the model-specific files, trigger-less skills or nested rules. `sync` prints a note.

**Sources:** [Skills](https://docs.openhands.dev/overview/skills.md), [skill.py](https://github.com/OpenHands/software-agent-sdk/blob/main/openhands-sdk/openhands/sdk/skills/skill.py)

## Trae

**Loads automatically**
- `.trae/rules/` up to three levels deep: `alwaysApply: true`; `alwaysApply: false` with `globs` (a matching file
  mentioned in chat) or `description` (the agent decides); otherwise `@Rule` only. Subdirectory rules and
  `AGENTS.md` apply when that module's files are mentioned or read.
- `AGENTS.md`, `CLAUDE.md` and `CLAUDE.local.md` at the root, once switched on in Settings > Rules & Memories.
  Global rules: `~/.trae/user_rules`.

**Keeping files out**
- `.gitignore` and `.trae/.ignore` keep files out of indexing and `@Folder` context, not out of agent reads. The
  Indexing & Docs feature, and `.trae/.ignore` with it, is discontinued for clients released from 2026-10-22; no
  replacement is documented (unverified). No agent permission settings were found (unverified).

**Memory:** off until switched on; `~/.trae/memory/user_profile.md` and
`~/.trae/memory/projects/{project_path}/project_memory.md`, outside the repository. Whether memories are injected
into every request is not stated (unverified).

**With cleandesk** (ID `trae`): `audit` lists `.trae/rules/**/*.md` (by front matter), but not
`~/.trae/user_rules` or the switch-controlled root files. `sync` prints a note.

**Sources:** [Rules](https://docs.trae.ai/ide/rules), [Memories](https://docs.trae.ai/ide/memories), [Ignore files](https://docs.trae.ai/ide/ignore-files), [Codebase indexing](https://docs.trae.ai/ide/codebase-indexing)

## Tabnine

The IDE extensions run the Tabnine Agent. The CLI, built on Gemini CLI, gets only critical updates through
2026-12-31; the Tabnine Plugin for OpenCode replaces it (see [OpenCode](#opencode)).

**Loads automatically**
- IDE agent: the Markdown files in `.tabnine/guidelines/` (subfolders unverified), as custom system prompts, and a
  user-level `.tabnine` folder in the home directory (layout unverified); 500 lines per file are recommended.
- Organization guidelines from the Admin Console, for every user and project, ahead of personal ones.
- CLI: `TABNINE.md` at the root, above it and in subdirectories it works in; `~/.tabnine/agent/TABNINE.md`.

**Keeping files out**
- IDE agent: no ignore file is documented (unverified); Context Scoping steers which repositories serve as context.
- CLI: search and listing respect `.tabnineignore` and `.gitignore`; explicit reads are not documented (unverified).

**With cleandesk** (ID `tabnine`): `audit` lists `.tabnine/guidelines/**/*.md` and `TABNINE.md` at the root as
always loaded; not the home folders, organization guidelines or other `TABNINE.md` files. `sync` prints a note and
writes no `.tabnineignore`, since that file ends with the CLI.

**Sources:** [Guidelines](https://docs.tabnine.com/main/getting-started/tabnine-agent/guidelines), [Migrating from Tabnine CLI](https://docs.tabnine.com/main/getting-started/tabnine-plugin-for-opencode/migrating-from-tabnine-cli.md), [documentation index](https://docs.tabnine.com/main/llms-full.txt)

## What cleandesk does not model yet

`audit` reads the project root, parent directories (Claude Code up to the filesystem root, OpenCode and Amp up to
the home directory), the managed Claude Code files and the home files named above. Not yet modeled:

- **Files loaded on demand**: subdirectory `CLAUDE.md`, nested `AGENTS.md` (Cursor, Copilot, Devin, Kilo,
  OpenCode, Amp, Goose, Augment, Factory, OpenHands, Trae, Warp), Gemini CLI's just-in-time loading, path-scoped
  rules. A file read in the middle of a session can add instruction text.
- **Other parent-directory files** (Antigravity up to the repository root; the `CLAUDE.md` and `AGENT.md`
  fallbacks of OpenCode and Amp) and **first-match orders** beyond the instruction files of Codex, Zed, Roo Code,
  Continue, Kilo, OpenCode, Amp and Warp (Junie, Roo Code's rule folders, the Augment CLI), so `audit` can list a
  file that the agent skips.
- **Memory of other tools**: Qwen Code (on by default), Gemini CLI, Codex, Copilot, Kilo, Goose, Kiro, Trae,
  Augment, Warp and legacy Windsurf.
- **Other include syntaxes** (Kiro `#[[file:...]]`, Kilo `{file:...}`, Amp glob mentions) and **context named in
  configuration** (`instructions`, `context.fileName`, `CONTEXT_FILE_NAMES`, `context_paths`, `read:`, fallbacks).
- **Skills of other agents** and **MCP tool descriptions**: `audit` reads only server names from `.mcp.json`,
  `.cursor/mcp.json`, `.vscode/mcp.json` and `.gemini/settings.json`, while tool descriptions load every session.
- **Enterprise and organization settings**: Copilot organization instructions and content exclusion, Cursor team
  rules, Tabnine organization guidelines, system-wide Devin and Amp files, Codex `requirements.toml`, Kiro managed
  settings.
- **Read-deny settings that `sync` does not write**: Codex permission profiles, OpenCode and Kilo permissions, Qwen
  Code `permissions.deny`, Zed `private_files`, Factory `sandbox.filesystem.denyRead`, Devin Local permission
  rules, Kiro `permissions.yaml`, Amazon Q `fs_read.deniedPaths`, Copilot CLI `--deny-tool`. `sync` prints a note.
- **Size limits** (Codex 32 KiB, Antigravity 24,000 bytes per file, Factory 80,000 characters, Augment's limits)
  and **differences between surfaces** (Copilot in VS Code, the CLI and the cloud; Cursor's terminal UI): `audit`
  estimates tokens without truncating, and credits the union of what the surfaces read.
- **Agents not in the registry**: Devin CLI as an agent of its own (the files it shares with Devin Desktop count
  for Windsurf).
