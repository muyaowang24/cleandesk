---
name: audit
description: Audit what this project loads into Claude's context (CLAUDE.md files, imports, rules, memory, skills, MCP servers) and fix what does not belong. Use to slim down or review instruction files, to check them for secrets or hidden characters, or after a session pause.
---

# Audit the desk

Goal: everything that loads at session start is needed, small and safe.

1. Run the audit and read its report, not the files:
   - `cleandesk audit` if installed; otherwise
     `uvx --from git+https://github.com/muyaowang24/cleandesk cleandesk audit`
     or `pipx run --spec git+https://github.com/muyaowang24/cleandesk cleandesk audit`.
   - Without the CLI, list the files yourself: `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` and
     `.claude/rules/*.md` here; `CLAUDE.md` in parent directories; `~/.claude/CLAUDE.md` and
     `~/.claude/rules/`; skill descriptions. Size them with `wc -c` (about 4 characters per token).
2. The report gives paths, token estimates and findings by line number. Open a flagged file only to fix it,
   and read only the flagged lines.
3. Fix in this order:
   - Errors. Secrets: remove them and tell the user to rotate them. Invisible characters: delete them; if the
     file came from elsewhere, warn that it may carry hidden instructions. Imports of off-desk paths: remove.
   - Size. Move task-specific material out of always-loaded files into skills, path-scoped rules
     (`.claude/rules/*.md` with `paths:`) or docs read on demand. Replace `@imports` of long documents with a
     one-line pointer.
   - Material no task needs (original documents, raw data, full bibliographies): propose moving it into the
     restricted area (`cleandesk init`, then `cleandesk sync`; see the `migrate` skill).
4. If the project has a term list (`restricted/terms.txt`), run `cleandesk scan` and work from its counts and
   line numbers. Never open the term list.
5. Re-run the audit. Report the token estimate before and after, and what is left.

Never paste flagged content (secrets, hidden text, personal data) into the conversation.
