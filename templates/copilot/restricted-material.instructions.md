---
applyTo: "**"
---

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
