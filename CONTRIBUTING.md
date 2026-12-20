# Contributing

Thank you for helping. The most useful contributions are corrections to what an agent loads or how it excludes
files, because agents change quickly.

## Ground rules

- **Scope.** cleandesk reduces what agents load to what tasks need. Contributions must keep the
  [scope and non-goals](README.md#scope-and-non-goals): no features that rename concepts into euphemisms or code
  words, and nothing that hides content a task needs from the provider's safety checks.
- **Neutral examples.** Keep examples, tests and documentation generic. Do not add the vocabulary of any
  specific sensitive field, real people's names, or data from real projects.
- **Nothing that leaks.** The tool never prints a secret, a hidden string or a term from a list. Keep it that
  way: findings report a kind and a line number.
- **No dependencies.** The package uses the Python standard library only.

## Development

```bash
git clone https://github.com/muyaowang24/cleandesk
cd cleandesk
python -m venv .venv && . .venv/bin/activate
python -m pip install --upgrade pip   # --group needs pip 25.1 or later
python -m pip install -e . --group dev
```

Run the same checks as CI:

```bash
ruff format --check . && ruff check . && mypy && pytest
```

Strings that look like credentials or personal paths in tests are assembled at run time (see
`tests/conftest.py`), so that the repository never contains one and secret scanners stay quiet.

## Changing what an agent loads or ignores

1. Update `src/cleandesk/registry.py` (the agent, its files, its ignore file and what it covers).
2. Update the agent's section in `docs/agents.md`, with a link to the agent's documentation.
3. Add or adjust a test in `tests/test_audit.py` or `tests/test_sync.py`.
4. If the README table changes, update it too.

## The guard and the plugin

There are two plugins. `plugins/cleandesk` holds the skills and nothing else: no hooks, scripts or extra
manifest fields, because the Claude plugin directory accepts those only from verified organizations (a test
checks this). `plugins/cleandesk-guard` holds the guard hook and is installed from this repository's
marketplace.

`plugins/cleandesk-guard/hooks/guard.py` is a copy of `src/cleandesk/guard.py`, because a plugin cannot reach
files outside its folder. After changing the guard, copy it
(`cp src/cleandesk/guard.py plugins/cleandesk-guard/hooks/`); a test fails if the copies differ. Validate both
plugins with `claude plugin validate ./plugins/cleandesk` and `claude plugin validate ./plugins/cleandesk-guard`.

## Pull requests

- Work on a short-lived branch named `<type>/<short-description>` (`feat`, `fix`, `docs`, `refactor`, `test`,
  `ci`, `chore`).
- One logical change per commit; subject in the imperative mood, sentence case, at most 72 characters.
- Every code change comes with tests. Documentation changes in the same pull request as the behavior.
- Add an entry under `Unreleased` in `CHANGELOG.md` for anything users will notice.
- Describe the change, why, and how you tested it; link the issue (`Closes #n`). CI must pass.
- Regenerate the README screenshot after output changes: `python scripts/screenshot.py`.

## Releases

Semantic Versioning with tags `vX.Y.Z`. The version is in `src/cleandesk/__init__.py` and
both `plugins/*/.claude-plugin/plugin.json` files (a test checks they agree).
