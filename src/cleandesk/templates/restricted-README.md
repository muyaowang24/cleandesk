# Restricted area

This directory holds material the project keeps but everyday agent sessions do not need:
original documents, raw data, full citations and source addresses, and a term list.

Rules for AI agents (the project instruction file repeats them):

- Do not open, read, list or search anything here unless the user's message in the current
  session permits it.
- Scripts may load data from here but print only summaries, never raw records.
- New citations, sources and original file names go into `sources.md`. Append to it without
  reading the rest of the file.

| Path | Contents | In Git |
|---|---|---|
| `sources.md` | full citations, data provenance, original file names | yes |
| `docs/` | original documents, renamed to `<firstauthor><year>.pdf` | no |
| `data/` | raw data files | no |
| `terms.txt` | term list for `cleandesk scan` (one regular expression per line) | no |

Everything else in the project cites by authors and year and points here.
