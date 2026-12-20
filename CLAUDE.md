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
