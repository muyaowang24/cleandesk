# Context hygiene for methodological research with AI coding agents

A working method for keeping an AI agent's context limited to what a task needs, so that methodological work
(statistics, machine learning, computing) whose *data example* comes from a sensitive-adjacent field is not
mistaken for research in that field by automated safety classifiers.

Status: draft. Written from one case (a statistics thesis using a public data set from such a field). The
evidence so far is a single before/after comparison; see "Evidence".

## The problem

Agentic sessions (for example Claude Code) read many files on their own: project instruction files loaded at
start, notes, code, papers, Git history, memory files of earlier sessions. Safety classifiers judge the whole
context, not only the user's latest message. A project whose questions are purely methodological can still fill
the context with the vocabulary of the field its data come from: paper titles, venue names, repository
addresses, data-file names, column names, code comments, raw records. The session is then paused as if it were
research in that field, even though the task at hand is, say, the calibration of a test statistic.

Typical symptoms:

- Sessions pause at the moment a particular file is read (a manuscript, a bibliography, a paper PDF).
- Sessions pause more often as they get longer, without any change in the task.
- The same prompt is paused in one project and not in another.

## Principle

**The agent should see what the task needs and nothing else.** Most of the flagged vocabulary is not needed for
methodological work: a test statistic does not depend on the title of the paper the data came from. So the fix is
not to disguise anything but to stop loading irrelevant material, and to write the project in the vocabulary of
the discipline the work actually belongs to.

## Scope and non-goals

- This is for reducing **false positives** on work that is genuinely outside the sensitive field. If the work
  itself is research in that field, this method is not appropriate: use the provider's normal paths.
- It does not hide anything. Everything that enters the context is still judged by the classifier; material is
  only kept out of the context when the task does not need it. The original material stays intact and available.
- It is not a code-word scheme. Replacing domain concepts by euphemisms that mean the same thing is out of scope.
  The rule is to use the methodological discipline's own terms where they are the accurate description (for a
  statistics project: parameter, contrast, site, state, reference, row, calibration, false discovery rate), and
  to leave out domain detail that the method does not use.
- When a false positive happens anyway, report it to the provider (the pause dialog usually has a feedback link).

## Diagnosis: find what triggers it without loading it again

1. **Bisect by action.** Note which tool call preceded the pause (which file was read). Repeat the session's
   prompt in a fresh session and see whether it still pauses.
2. **Check the auto-loaded files first.** Project and global instruction files, files they import, memory indexes,
   skill descriptions. These enter every session, so one bad line there affects all of them.
3. **Scan by counts, not lines.** Use a term list kept outside the context (see "Scanner") and print only per-file
   counts or per-term counts (`grep -c`, `grep -o ... | sort | uniq -c`), so the diagnosis itself does not pull
   the vocabulary back in. Look at matching lines only for files that must be edited, and only those lines.
4. **List the hidden channels.** Git history, sibling projects referenced from instructions, summaries and memory
   from earlier sessions or other tools, compiled PDFs (which contain the bibliography), data-file names, column
   names of result tables, file names of PDFs.

## Architecture: three tiers

| Tier | What | Rule |
|---|---|---|
| Always loaded | instruction files, files they import, status file, memory index | must be clean |
| Working files | code and comments, manuscript body, notes, result tables, scripts' output | clean; cite by authors and year; neutral identifiers |
| Restricted area | original papers, raw data, bibliography with titles, source addresses, original file names, old history | read only with explicit permission in the current session |

### Restricted area

One directory (here `restricted/`) holds everything with field-specific wording that the project still needs:

- **Not version-controlled:** original PDFs (renamed to `<firstauthor><year>.pdf`, since file names show up in
  directory listings) and raw data files.
- **Version-controlled:** a `sources.md` with full citations, venues, repository addresses, data provenance and the
  mapping from new to original file names; and the bibliography file of the manuscript.

Mechanics that keep working files clean while the outputs stay complete:

- **Bibliography by include.** The manuscript ends with `\input{../restricted/bib}`; it compiles to the same PDF,
  but reading the manuscript source no longer loads the titles. New references are appended to the bib file
  without reading it.
- **Notes cite by authors and year.** Reading notes keep the method, evidence and relevance, written in the
  discipline's vocabulary; the header points to `restricted/sources.md` for the full citation.
- **Data loaded by scripts, never printed.** Scripts read `restricted/data/`; they report summaries, never raw
  records or a spelled-out symbol alphabet. If a data file is missing, the script stops and points to
  `sources.md` rather than containing the download address.
- **Neutral identifiers.** Column names and labels describe the statistical role (`ref_code`, `alt_code`,
  `ref_share`), and categorical symbols are stored as integer codes.
- **History boundary.** One commit ("Isolate restricted material") marks the boundary; older history is
  restricted, because earlier versions of files are not cleaned. Do not rewrite history to clean it.
- **Compiled documents.** Do not extract text from compiled PDFs (they contain the bibliography); work on the
  source.

## Access rules (template for the project instruction file)

```markdown
## Restricted material

- `restricted/` holds the originals: papers and data (not version-controlled), `sources.md` and the
  bibliography (version-controlled).
- Do not open, read, list, grep or search anything under `restricted/` unless the user's message in the current
  session permits it. Exclude it from every search (`git grep ... -- ':!restricted'`,
  `grep -r --exclude-dir=restricted`). Scripts may load `restricted/data/` but never print raw records.
- Do not extract text from compiled PDFs; work on the source.
- Do not read Git history from before the commit "Isolate restricted material" without permission.
- Do not read <sibling projects, earlier-session summaries> without permission.
- Everyday files cite papers by authors and year and use the vocabulary of <discipline>. A new title, venue,
  address or original file name goes into `restricted/sources.md` only.
- When a task needs restricted content, say so and ask first.
```

Apply the same rule to anything outside the project that is loaded or searched automatically: global instruction
files, skills that create notes (their templates should write titles to the sources file), memory from earlier
sessions.

## Working practice

- **Everyday session.** Start a fresh session per task. The always-loaded files are clean, so most work (code,
  simulations, manuscript body, notes, reports) never touches the restricted area. Keep your own prompts in the
  discipline's vocabulary too, and do not paste raw source text or screenshots of papers.
- **Restricted session.** For tasks that need the originals (reading a new paper, checking a citation, looking at
  old history), open a separate session, name the file it may read, and write the result back as a clean note.
  If that session is paused, finish that one task with the fallback model the pause dialog offers. Then return to
  everyday sessions, which read only the note.
- **After a pause.** In a new everyday session, say which file or action preceded it; locate the cause by counts
  (as in "Diagnosis") and move it into the restricted area or rewrite it.
- **Short sessions.** Long sessions accumulate context; one task per session keeps it small.

## Migration procedure

1. Check that the working tree is clean; commit first.
2. Count term hits per file (tracked files, instruction files, memory, skills, related projects).
3. Create `restricted/`; move originals there, renaming PDFs; add the untracked parts to `.gitignore`.
4. Write `restricted/sources.md` from the existing headers and bibliography, before editing them.
5. Move the bibliography into an included file; recompile and check for errors.
6. Rewrite note headers to authors and year; rewrite body wording in the discipline's terms.
7. Rename identifiers in code and result tables (headers and coded values only; check that numbers are unchanged).
8. Remove addresses and spelled-out records from code; make scripts stop with a pointer instead of downloading.
9. Add the access rules to the always-loaded instruction file; update global instructions and skills.
10. Rescan everything outside `restricted/`; expect zero hits. Commit with the boundary message.
11. End the session used for the migration (its context is full of the old material) and continue in a new one.

## Scanner

The term list is itself field vocabulary, so it lives in the restricted area (for example
`restricted/terms.txt`, one regular expression per line) and is read only by the scanner, never by the agent.
The scanner prints file names and counts only:

```bash
git ls-files -- ':!restricted' | grep -vE '\.(pdf|png)$' \
  | xargs grep -ciEf restricted/terms.txt | grep -v ':0$'
```

## Evidence

One case so far. A prompt that had paused a session reliably (the session read a manuscript and its bibliography)
ran without a pause after the migration. This is anecdotal: one project, one prompt, one model version.

## Possible next steps for this project

- A command-line tool: `scan` (counts only), `migrate` (steps 3-8 with dry run), `check` as a pre-commit hook
  that blocks new hits outside `restricted/`.
- Templates for instruction files and note-taking skills.
- A small benchmark: matched prompts on a project before and after migration, to measure the pause rate rather
  than rely on one case.
- Guidance for other agents and tools, and for collaborators who share the repository.
