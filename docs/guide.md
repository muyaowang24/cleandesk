# The cleandesk guide

The README states the principle and the three tiers. This guide is the full method: how to find what does
not belong, how the restricted area works, how to work day to day, and how to migrate a project.

- [Diagnosis](#diagnosis)
- [The three tiers in detail](#the-three-tiers-in-detail)
- [The restricted area](#the-restricted-area)
- [Access rules](#access-rules)
- [Enforcement: settings, not only words](#enforcement-settings-not-only-words)
- [Working practice](#working-practice)
- [Migration procedure](#migration-procedure)
- [The term list and the scanner](#the-term-list-and-the-scanner)

## Diagnosis

Start with what loads without being asked, because one bad line there affects every session.

1. **Audit the auto-loaded tier.** `cleandesk audit` lists instruction files and their imports for every
   agent, `CLAUDE.md` files in parent folders (easy to forget: a file two folders up loads into every project
   below it), home-directory files, the memory index, and skill and subagent descriptions, with token
   estimates and findings. Without the tool, Claude Code's `/context` command shows the same for one
   session of one agent.
2. **Note what was read before a problem.** If a session went wrong (an answer drifted, a long file was
   pulled in, or a safety check paused the session), note which tool call came right before it and which
   file it read. That file is the first candidate.
3. **Count, don't read.** Keep a term list outside the agent's view (see
   [the scanner](#the-term-list-and-the-scanner)) and print counts per file (`cleandesk scan`), so that the
   diagnosis does not load the material again. Look at matching lines only in files you must edit, and only
   those lines (`cleandesk scan --lines` gives line numbers without text).
4. **List the hidden channels.** Material reaches the context through more doors than the files you open:
   - Git history (`git log -p`, `git show`, blame) and commit messages;
   - sibling projects or parent folders referenced from instruction files;
   - memory and notes from earlier sessions or other tools;
   - compiled documents (a PDF built from your sources contains its bibliography);
   - file names in directory listings (`ls`, `find`, `tree`), data-file names, column names in result tables;
   - MCP tool descriptions, which load in every session;
   - tool output: a script that prints raw records puts them into the context.

## The three tiers in detail

| Tier | What | Rule |
|---|---|---|
| **On the desk**: always loaded | instruction files and their imports, the memory index, skill and subagent descriptions, MCP tool definitions | must be clean and small; reviewed like code |
| **In the drawers**: working files | code and comments, manuscript body, notes, result tables, script output | clean; read when a task needs them; cite by authors and year; neutral, accurate identifiers |
| **In the locked cabinet**: restricted area | original documents, raw data, bibliography with titles, source addresses, original file names, old history, the term list | read only with explicit permission in the current session |

**On the desk.** Keep only what an agent cannot work out from the repository and needs on most tasks:
commands to build and test, conventions that are not visible in the code, decisions that are not written
down anywhere else. Provider guidance converges here: Anthropic's documentation suggests keeping
`CLAUDE.md` under about 200 lines ([agent reference](agents.md#claude-code)), and OpenAI replaced a large
`AGENTS.md` with a short map that points to documentation
(see [evidence](evidence.md#provider-and-practitioner-guidance)). Replace `@imports` of long
documents with one-line pointers the agent can follow when a task needs them. Move task-specific
instructions into skills or path-scoped rules, which load only when relevant.

**In the drawers.** Working files are what tasks read. They should say what the task needs in the
vocabulary of the discipline the work belongs to, cite sources by authors and year, and use identifiers that
describe the role a value plays (`group_code`, `level_code`, `share_of_total`, `n_obs`), not where the data came
from.

**In the locked cabinet.** Everything with detail the method does not use, kept intact and available.

## The restricted area

One directory (by default `restricted/`) holds everything the project keeps but everyday tasks do not need.
`cleandesk init` creates it.

- **Not version-controlled:** original documents in `restricted/docs/`, renamed to `<firstauthor><year>.pdf`
  (file names show up in directory listings), raw data in `restricted/data/`, and the term list
  `restricted/terms.txt`.
- **Version-controlled:** `restricted/sources.md` with full citations, venues, addresses, data provenance and
  the mapping from new to original file names; and, for a manuscript, its bibliography file.

Mechanics that keep working files clean while the outputs stay complete:

- **Bibliography by include.** The manuscript ends with `\input{../restricted/bib}` (or the equivalent in
  your toolchain). It compiles to the same document, but reading the manuscript source no longer loads the
  titles. New references are appended to the bibliography without reading it.
- **Notes cite by authors and year.** Reading notes keep the method, evidence and relevance, written in the
  discipline's vocabulary. Their header points to `restricted/sources.md` for the full citation.
- **Data loaded by scripts, never printed.** Scripts read `restricted/data/` and report summaries, never raw
  records. If a data file is missing, the script stops with a pointer to `sources.md` instead of containing
  the download address.
- **Neutral identifiers.** Column names and labels describe the statistical or technical role, and
  categorical values can be stored as integer codes, as many statistical libraries do, with the mapping kept
  next to the data.
- **History boundary.** One commit ("Isolate restricted material") marks the boundary. Older history counts as
  restricted, because earlier versions of files were not cleaned. Do not rewrite history to clean it.
- **Compiled documents.** Do not extract text from the project's compiled documents (they contain the
  bibliography); work on the sources.

None of this changes what the work is. If a task needs the original records or the full citations, it runs
as a [restricted session](#working-practice) where they are visible as they are.

## Access rules

`cleandesk init` adds this section to `CLAUDE.md` or `AGENTS.md`
([template](../templates/restricted-material.md)):

```markdown
## Restricted material

- `restricted/` holds originals that everyday tasks do not need: documents, data, full citations
  and source addresses (see `restricted/README.md`).
- Do not open, read, list or search anything under `restricted/`, or any other path listed in
  `.agentignore`, unless the user's message in the current session permits it. Exclude these
  paths from searches (`grep -r --exclude-dir=restricted`, `git grep ... -- ':!restricted'`).
- Scripts may load `restricted/data/` but print only summaries, never raw records.
- Do not extract text from this project's compiled documents (PDFs); work on the sources.
- Everyday files cite sources by authors and year. A new title, address or original file name
  goes into `restricted/sources.md` only; append to it without reading it.
- When a task needs restricted content, say so and ask first.
```

Apply the same rule to anything outside the project that loads or is searched automatically: global
instruction files, skills that create notes (their templates should write titles to the sources file), and
memory from earlier sessions. Add a line for sibling projects or earlier-session summaries the agent should
not read without permission.

## Enforcement: settings, not only words

An instruction file asks; a setting enforces. Use both.

- **`.agentignore`** lists every off-desk path, in gitignore syntax. It is the single source.
- **`cleandesk sync`** writes it into each agent's own mechanism: Claude Code permission rules (`ask` by
  default, so Claude Code asks you on each access; `--claude-mode deny` to block; secret files such as `.env`
  and `*.pem` are always denied), `.cursorignore`, `.geminiignore`, `.aiignore`, `.devinignore`,
  `.clineignore`, `.kiroignore` and others. Content outside the generated block is kept, and the Claude Code
  rules it wrote last time are replaced, so removing a pattern removes its rules. Run
  `cleandesk sync --check` in CI to catch drift.
- **The guard hook** (the `cleandesk-guard` plugin, or `cleandesk guard` in your hook settings) asks before a
  file tool or shell command touches an off-desk path, and stops content searches (Claude Code's Grep,
  `grep -r`, `rg`, `git grep`) that would sweep through off-desk folders, telling the agent how to exclude
  them. Listings (Glob, `ls`, `find`) still show file names, which is why originals are renamed.

These stop an honest agent from wandering. They are not a sandbox: a script can open any file, and each
agent's ignore file has its own gaps (see the [agent reference](agents.md)). For hard isolation, work in a
checkout or container without the material.

## Working practice

- **Everyday session.** Start a fresh session per task. The always-loaded tier is clean, so most work (code,
  simulations, the manuscript body, notes, reports) never touches the restricted area. Keep your own prompts
  in the discipline's vocabulary too (its accurate terms, not substitutes; see the
  [scope](../README.md#scope-and-non-goals)), and do not paste raw source text or screenshots of documents.
- **Restricted session.** For a task that needs the originals (reading a new paper, checking a citation,
  looking at old history), open a separate session, name the file it may read, and write the result back as
  a clean note. Later sessions read the note, not the original. The Claude Code plugin's
  `/cleandesk:restricted-session` walks an agent through it.
- **After a problem.** In a new session, say which file or action preceded it; locate the cause by counts
  (as in [diagnosis](#diagnosis)) and move it into the restricted area or rewrite it.
- **Short sessions.** Long sessions accumulate context. One task per session keeps it small; use `/clear` (or
  your agent's equivalent) between unrelated tasks.

## Migration procedure

1. Check that the working tree is clean; commit first.
2. Count what is there: `cleandesk audit` for the auto-loaded tier, and `cleandesk scan` for term hits per file
   (tracked files, instruction files, memory, skills, related projects).
3. Run `cleandesk init`. It creates `.agentignore`, `restricted/` with `README.md`, `sources.md` and
   `terms.txt`, Git ignore entries, the access rules, and the settings of each agent it detects (choose
   others with `--target`).
4. Write `restricted/sources.md` from the existing headers and bibliography, before editing them.
5. Move originals into the restricted area, renaming documents to `<firstauthor><year>.pdf`.
6. Move the bibliography into an included file; recompile and check for errors.
7. Rewrite note headers to authors and year; rewrite body wording in the discipline's terms.
8. Rename identifiers in code and result tables (headers and coded values only; check that the numbers are
   unchanged).
9. Remove addresses and spelled-out records from code; make scripts stop with a pointer instead of
   downloading.
10. Update global instruction files and skills the same way.
11. Run `cleandesk check`; expect no term hits outside `restricted/`. Commit with the boundary message
    ("Isolate restricted material").
12. End the session used for the migration (its context is full of the old material) and continue in a new
    one.

The Claude Code plugin's `/cleandesk:migrate` skill follows these steps.

## The term list and the scanner

The term list holds the words that should not appear on the desk: client or partner names under a
non-disclosure agreement, internal code names, personal names, or the vocabulary of a field your methods do
not use. It is itself sensitive, so it lives in the restricted area (`restricted/terms.txt`, one regular
expression per line, untracked by default) and is read only by the scanner, never by the agent.

`cleandesk scan` prints file names and counts only. Terms are named by their line number in the list, so
neither the terms nor the matched text enter the agent's context:

```console
$ cleandesk scan
2 files with hits (5 hits) · 12 terms from restricted/terms.txt · 214 files scanned
  docs/notes.md        4
  data/export_a.csv    1  (in file name)
$ cleandesk scan --by-term
  term L3      4 hits in 1 file
  term L9      1 hit in 1 file
$ cleandesk scan --lines docs/notes.md
  docs/notes.md        4
                       lines 12, 40, 41
```

In CI, pass the list as a secret instead of committing it: `CLEANDESK_TERMS` holds the list itself and
`CLEANDESK_TERMS_FILE` a path to it. An approximation with standard tools, if you cannot install
cleandesk (it uses grep's regular-expression syntax and does not scan file names):

```bash
grep -vE '^[[:space:]]*(#|$)' restricted/terms.txt > /tmp/terms.patterns
git ls-files -z -- ':!restricted' | grep -zvE '\.(pdf|png)$' \
  | xargs -0 grep -ciEf /tmp/terms.patterns | grep -v ':0$'
```
