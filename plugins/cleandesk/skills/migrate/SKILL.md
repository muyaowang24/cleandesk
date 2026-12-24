---
name: migrate
description: Move a project to the three-tier layout (always loaded, working files, restricted area) so everyday sessions see only what tasks need. Use when setting up a restricted area or keeping originals and sensitive material out of agent sessions.
---

# Migrate a project to a clean desk

Commit before you start and after each step that changes files. This skill needs the cleandesk command-line
tool: if `cleandesk --version` fails, stop and tell the user that https://github.com/muyaowang24/cleandesk
explains how to install it. Do not download or install anything yourself.

1. Check. The working tree is clean (`git status`). Run `cleandesk audit`, and `cleandesk scan` if a term
   list exists, to get counts per file. Do not open files just to look at them.
2. Scaffold. `cleandesk init` creates `.agentignore`, `restricted/` (README, `sources.md`, `terms.txt`),
   Git ignore entries and the "Restricted material" rules in `CLAUDE.md` or `AGENTS.md`, then syncs each
   agent's settings.
3. Sources first. Before editing headers or bibliographies, record full citations, data provenance and
   original file names in `restricted/sources.md`. Append; do not read the rest of the file.
4. Move originals. Documents go to `restricted/docs/`, renamed to `<firstauthor><year>.pdf`; raw data goes to
   `restricted/data/`. Ask before moving anything the user did not mention.
5. Bibliography by include. If a manuscript embeds its bibliography, move it into `restricted/` and include
   it (LaTeX: `\input{../restricted/bib}`). Recompile and check that the output is unchanged.
6. Rewrite working files. Notes cite by authors and year and point to `restricted/sources.md`. Code and
   result tables use identifiers that name the technical or statistical role. Scripts read
   `restricted/data/`, print summaries only, and stop with a pointer to `sources.md` when a file is missing.
7. Outside the project. Ask the user before touching global instruction files (`~/.claude/CLAUDE.md`,
   `~/.codex/AGENTS.md` and similar), skills or memory; they load in every project.
8. Verify. `cleandesk audit`, `cleandesk scan` (expect no hits outside `restricted/`) and `cleandesk check`.
   Commit with a message that marks the boundary, such as "Isolate restricted material". Older history counts
   as restricted; do not rewrite it.
9. Ask the user to end this session, since its context holds the old material, and to continue in a new one.

Use the accurate terms of the discipline the work belongs to. Leaving out what tasks do not use is the
point; inventing euphemisms or code words is not.
