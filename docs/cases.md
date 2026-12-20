# Cases

Situations where context hygiene pays off. The first is the case behind this project, described without its
details. The others are typical situations written as composites, not reports about specific people or
organizations. Each one names the symptom, what was on the desk, and what to do.

| # | Situation | Main lever |
|---|---|---|
| 1 | [Methodology with a data example from a sensitive-adjacent field](#1-methodology-with-a-data-example-from-a-sensitive-adjacent-field) | restricted area |
| 2 | [A forgotten file in a parent folder](#2-a-forgotten-file-in-a-parent-folder) | audit |
| 3 | [An architecture document imported into every session](#3-an-architecture-document-imported-into-every-session) | point, don't paste |
| 4 | [A secret in an instruction file](#4-a-secret-in-an-instruction-file) | audit |
| 5 | [A rules file copied from the internet](#5-a-rules-file-copied-from-the-internet) | audit |
| 6 | [Client work under a non-disclosure agreement](#6-client-work-under-a-non-disclosure-agreement) | term list and check |
| 7 | [Scripts that print records](#7-scripts-that-print-records) | summaries only |
| 8 | [A repository about to be published](#8-a-repository-about-to-be-published) | audit --all |
| 9 | [Too many tools before the first message](#9-too-many-tools-before-the-first-message) | audit, fewer servers |
| 10 | [Long sessions that drift](#10-long-sessions-that-drift) | one task per session |

## 1. Methodology with a data example from a sensitive-adjacent field

**Symptom.** A statistics project: the questions are about the calibration of a test statistic, and the data
example is a public data set from a sensitive-adjacent field. Sessions were paused at the moment the agent read
the manuscript or its bibliography, more often as sessions grew longer, and the same prompt was paused in this
project but not in others.

**On the desk.** Paper titles and venue names through the manuscript's bibliography; reading notes with full
citations; data-file and column names from the source; an instruction file describing the application rather
than the statistics.

**What helped.** A restricted area with the originals, `sources.md` and the bibliography, included into the
manuscript by `\input` so the compiled output stayed the same; notes citing by authors and year; columns named
for their statistical role; instruction files written in the vocabulary of statistics; a boundary commit. A
prompt that had paused sessions reliably then ran without a pause. That was appropriate because the work was
methodological, nothing the task used was left out, and the originals stayed available. It is one project, one
prompt and one model version. See [false positives](false-positives.md).

## 2. A forgotten file in a parent folder

**Symptom.** Every project under one folder costs more, and the agent follows conventions from an unrelated
project.

**On the desk.** A `CLAUDE.md` in a parent folder (`~/work/CLAUDE.md`), written for one project long ago.
Claude Code loads `CLAUDE.md` files from every directory above the one it starts in.

**What to do.** `cleandesk audit` lists such files with the scope `parent`. Move project-specific content into
that project, and keep parent files to what truly applies to everything below them.

## 3. An architecture document imported into every session

**Symptom.** Thousands of tokens load on every request, yet the agent still searches for the right files.

**On the desk.** `@docs/architecture.md` in `CLAUDE.md`, which inlines the whole document into every session.

**What to do.** Replace the import with a one-line pointer ("The architecture is described in
`docs/architecture.md`") so the agent reads it when a task needs it. In a controlled study, codebase overviews
in context files did not help agents reach the relevant files sooner, and context files raised cost by more than
20% ([evidence](evidence.md#instruction-files-what-controlled-studies-found)).

## 4. A secret in an instruction file

**Symptom.** None visible. A deploy token pasted into `CLAUDE.md` months ago is sent with every request and sits
in the repository history.

**What to do.** `cleandesk audit` reports "possible GitHub token" with a line number and never prints the value.
Remove it, rotate the token, keep secrets in the environment or a secret manager, and list secret files in
`.agentignore`: `cleandesk sync` denies them in Claude Code and adds them to the other agents' ignore files,
whose coverage varies (see the [agent reference](agents.md)).

## 5. A rules file copied from the internet

**Symptom.** Generated code contains something nobody asked for, such as a script from an unknown address.

**On the desk.** A shared rules file with invisible characters: zero-width or bidirectional characters, or
Unicode tag characters that spell out instructions a reviewer cannot see but the model reads
([evidence](evidence.md#auto-loaded-files-are-an-attack-surface)).

**What to do.** `cleandesk audit` flags invisible characters by code point and line, without decoding hidden
text into your session, and `cleandesk strip` removes them, printing only counts. Review rule files like code,
and run `cleandesk check` in CI so they cannot come back unnoticed.

## 6. Client work under a non-disclosure agreement

**Symptom.** Client names and internal code names show up in notes, commit messages and agent output.

**What to do.** Put the names in `restricted/terms.txt` (untracked), run `cleandesk scan` to find them by count
and line number, and add `cleandesk check` to pre-commit. In CI, pass the list as a secret (`CLEANDESK_TERMS`)
instead of committing it. Keep client documents in the restricted area and give the agent summaries.

## 7. Scripts that print records

**Symptom.** An analysis script prints rows of customer records, and they land in the agent's context.

**What to do.** Keep raw data in `restricted/data/`, have scripts print summaries (counts, rates, model output),
and make them stop with a pointer to `restricted/sources.md` when the data are missing. For personal data this
is also what data minimisation asks for.

## 8. A repository about to be published

**Symptom.** Home-directory paths, e-mail addresses and machine-specific notes in instruction files and docs.

**What to do.** `cleandesk audit --all` flags home-directory paths and e-mail addresses in every file Git would
publish (not in ignored, personal files). Move personal instructions into `CLAUDE.local.md`, which Claude Code
loads but Git ignores.

## 9. Too many tools before the first message

**Symptom.** Thousands of tokens of tool definitions load before you type, and the agent picks the wrong tool.

**What to do.** `cleandesk audit` lists the MCP servers configured in the project. Turn off servers a project
does not use, and keep skill descriptions short: both load in every session. Tool selection is reported to
degrade above about 30 tools ([evidence](evidence.md#provider-and-practitioner-guidance)).

## 10. Long sessions that drift

**Symptom.** Answers get worse late in a long session.

**What to do.** One task per session; clear the context between unrelated tasks; let subagents do broad searches
and return short results. Successful coding-agent runs mostly stay under 20K to 30K tokens
([evidence](evidence.md#more-context-is-not-neutral)).
