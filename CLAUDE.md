@README.md

# Working instructions

This project documents and builds a method for context hygiene: keeping an AI agent's context limited to what a
task needs, so that methodological work is not misread by safety classifiers. `README.md` is the method and the
canonical document; extend it rather than creating parallel documents.

- **Vocabulary.** Never write field-specific terms (the vocabulary the method is about) into any file, commit
  message, chat or search query of this project. Describe them generically ("field vocabulary", "domain terms").
  Term lists for the scanner live only in a `restricted/` directory, read by scripts, never by the agent.
- **Privacy.** The project is meant to become open source: no personal names, paths, project details or data from
  the case it came from. Examples stay generic.
- **Scope.** Reducing false positives on work that is genuinely outside the sensitive field; never disguising
  domain research or a code-word scheme. Keep the "Scope and non-goals" section of the README intact.
- **Language.** Only the chat replies to the user are in Chinese. Everything else is in English: files,
  documents, artifacts, commit messages, code and comments, prompts to subagents or other models, tool-call
  descriptions, and the agent's own reasoning.
- **Git.** The Git directory is at `/Users/wangmuyao/.gitstore/context-hygiene.git` (`.git` here is a pointer
  file; pass `--repo muyaowang24/context-hygiene` to `gh`). A `post-commit` hook pushes every commit to the private
  repository `github.com/muyaowang24/context-hygiene`; after committing, check that `autopush.log` in the Git
  directory ends with `ok`. Keep the working tree clean after each completed change.
- **Publishing.** Making the repository public, adding a license or posting it anywhere needs the user's explicit
  approval.

## Repository maintenance

Maintain the project as a professional open-source repository from the start, even while there is one developer.

- **Branches.** `main` is always in a releasable state. Every change goes on a short-lived branch named
  `<type>/<short-description>` (types: `feat`, `fix`, `docs`, `refactor`, `test`, `ci`, `chore`) and reaches
  `main` through a pull request. Commit directly to `main` only when the user says so.
- **Commits.** One logical change per commit. Subject in the imperative mood, sentence case, at most 72
  characters, no trailing period; a body that explains why when it is not obvious. Never commit secrets,
  generated files or anything under `restricted/` that is meant to stay untracked.
- **Pull requests.** Description with summary, motivation and how it was tested; link the issue it resolves
  (`Closes #n`). CI must pass. Squash-merge and delete the branch, only after the user approves the merge.
- **Issues.** Planned work and known bugs are GitHub issues with labels, not TODO lists in files. Large
  features get an issue before work starts.
- **Versioning.** Semantic Versioning with tags `vX.Y.Z`. `CHANGELOG.md` in the Keep a Changelog format; every
  user-visible change adds an entry under `Unreleased` in the same pull request.
- **Structure.** Follow the conventions of the language the tool is written in (package directory, `tests/`).
  Longer guides go in `docs/` once the README becomes too long; reusable instruction-file and skill templates in
  `templates/`; CI, issue and pull-request templates in `.github/`. Community files at the top level as they
  become relevant: `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `LICENSE` (needs approval, see
  "Publishing"). Create a directory when its first real file exists; do not scaffold empty trees.
- **Quality.** Every code change comes with tests. Formatting and lint configuration are checked in and run in
  CI together with the tests. Documentation is updated in the same pull request as the behavior it describes.
- **Git state.** Before starting, check the branch and `git status`. At the end of each task: working tree clean,
  branch pushed, merged branches deleted locally and on GitHub, and a short report of the state (branch, open
  pull request, CI result).
