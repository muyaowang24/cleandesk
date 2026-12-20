<p align="center">
  <img src="docs/assets/logo.svg" width="112" alt="cleandesk logo: an AI sparkle lights one page, while another file and a padlock stay in the dark">
</p>

<h1 align="center">cleandesk</h1>

<p align="center">
  <strong>Context hygiene for AI coding agents.</strong><br>
  Your agent should see what the task needs, and nothing else.
</p>

<p align="center">
  <a href="https://github.com/muyaowang24/cleandesk/actions/workflows/ci.yml"><img src="https://github.com/muyaowang24/cleandesk/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-blue.svg" alt="Python 3.11 or later">
  <img src="https://img.shields.io/badge/dependencies-none-brightgreen.svg" alt="No dependencies">
  <a href="#claude-code-plugin"><img src="https://img.shields.io/badge/Claude%20Code-plugin-d97757.svg" alt="Claude Code plugin"></a>
</p>

**Has a safety check stopped an ordinary task, or moved your session to an older model?** Often the trigger is
not what you typed but a file your agent loaded on its own. The checks review everything the model reads
([Anthropic](https://support.claude.com/en/articles/15363606)), and Claude Code re-runs a flagged request on an
earlier model by default, even the first request of a session, which already carries your `CLAUDE.md`
([docs](https://code.claude.com/docs/en/model-config#automatic-model-fallback)). When the trigger is a file that
loads at session start, every new session starts flagged again ([what helps](docs/false-positives.md)).

AI coding agents read on their own. Before you type a word, Claude Code, Codex, Cursor, Gemini CLI and
Copilot load instruction files, the files those import, `CLAUDE.md` files from parent folders, memory,
skill descriptions and MCP tool definitions. During the session they read notes, papers, data and Git
history. Everything they read stays in the context, where it

- **is judged as a whole by safety checks**, so legitimate work can be flagged, or moved off the model you
  chose, over material it never needed ([within limits](#scope-and-non-goals));
- **costs tokens** on every request, whether or not the task uses it;
- **competes for attention**: irrelevant context makes answers worse;
- **can leak or mislead**: secrets, personal data and invisible instructions travel along.

**cleandesk shows you what your agent loads and helps you keep everything else off its desk:** fewer false
flags, so legitimate work can stay on the latest model, and fewer tokens spent on material the task does not
use. It is not a way around safety checks: nothing is renamed, encoded or hidden, and what a task needs stays
in the context and is checked as before. It is a method (three tiers, seven rules) and a small toolkit with no
dependencies that applies the method to 28 agents, backed by a [sourced reference](docs/agents.md) of what
each one loads and how it keeps files out.

<p align="center">
  <img src="docs/assets/audit.svg" width="900" alt="Output of cleandesk audit on a demo project: nine files load at session start, about 4,000 tokens for Claude Code including a CLAUDE.md in a parent folder; findings: an invisible character, a term-list hit, a possible GitHub token and a home-directory path">
</p>

In this demo, one `@import` of an architecture document is 2,754 of the 4,007 tokens Claude Code loads
before the first message. A one-line pointer instead ("see `docs/architecture.md`") brings that to 1,253.
In well-known open-source repositories, instruction files alone add 4,000 to 9,000 tokens to every session
([measured](docs/evidence.md#what-well-known-repositories-load)).

**Who needs what.** Most projects only need `cleandesk audit` and `cleandesk check`: a short, clean set of
instruction files. The restricted area and the term list are for projects that keep material tasks rarely
need: original documents, raw data, client files, full citations.

## Quickstart

Audit any project without installing cleandesk (needs [uv](https://docs.astral.sh/uv/)):

```bash
uvx --from git+https://github.com/muyaowang24/cleandesk cleandesk audit
```

Or install the command once:

```bash
pipx install git+https://github.com/muyaowang24/cleandesk
```

Then, in a project:

```bash
cleandesk audit    # what every agent loads at session start, and what does not belong
cleandesk init     # .agentignore, a restricted/ area, access rules, settings for detected agents
cleandesk check    # one gate for CI and pre-commit
```

### Claude Code plugin

```text
/plugin marketplace add muyaowang24/cleandesk
/plugin install cleandesk@cleandesk
/plugin install cleandesk-guard@cleandesk
```

Then run `/cleandesk:audit`. `cleandesk` adds the skills; `cleandesk-guard` adds a hook that asks you before
Claude reads anything listed in `.agentignore`, and stops content searches (Grep, `grep -r`, `rg`, `git grep`)
that would sweep through it. They are separate plugins so that the skills can be listed in the Claude plugin
directory, which accepts hooks only from verified organizations.

### In CI and pre-commit

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/muyaowang24/cleandesk
    rev: v0.1.0
    hooks:
      - id: cleandesk-check
```

```yaml
# .github/workflows/cleandesk.yml (job steps)
- uses: actions/checkout@v7
- uses: muyaowang24/cleandesk@v0.1.0
  with:
    args: --strict
    terms: ${{ secrets.CLEANDESK_TERMS }}   # optional: the term list, kept out of the repository
```

Secrets are not passed to workflows triggered from forks, so on pull requests from forks the term check is
skipped; the other checks still run.

### Or let your agent do it

Paste this into Claude Code, Codex or any agent that can run commands:

> Run `uvx --from git+https://github.com/muyaowang24/cleandesk cleandesk audit` in this project. Fix every
> error it reports without printing flagged content, then propose what to move into a restricted area.
> Re-run the audit and show me the token estimate before and after.

## Why it matters

| | What goes wrong | Evidence |
|---|---|---|
| **False positives** | Safety checks read everything the model reads, so a block, or a switch to an earlier model, can come from content you did not type. | The Claude Code tracker holds more than 1,700 issues that quote a usage-policy refusal or a safeguard notice; maintainers point to project context such as `CLAUDE.md` and repository contents. The link to irrelevant context is an inference, not a controlled measurement. |
| **Focus** | Irrelevant material makes answers worse, and length alone costs accuracy. | One irrelevant sentence lowered accuracy from 95.0 to 72.4 on a math benchmark (Shi et al., 2023). Accuracy fell by between 14% and 85% as inputs grew, even with perfect retrieval (Du et al., 2025). |
| **Cost** | Always-loaded files are paid for on every request, and agents act on every line. | Repository context files raised coding-agent cost by more than 20% without a general gain in task success (Gloaguen et al., 2026). |
| **Security** | Auto-loaded files are an attack surface, and an agent that can read everything can be turned into a search engine for secrets. | Invisible Unicode in rules files steered Copilot and Cursor (Pillar Security, 2025). Malware ran locally installed AI command-line tools to inventory secret files on developers' machines (the s1ngularity attack, 2025). |
| **Privacy** | Secrets and personal data ride along with every request. | Claude Code-assisted commits leaked secrets at 3.2%, against a 1.5% baseline (GitGuardian, 2026; correlational). |

Sources, numbers and caveats: [docs/evidence.md](docs/evidence.md).

## What `cleandesk audit` shows

- **Every file loaded at session start**, per agent, with a token estimate: instruction files, the files
  they import, `CLAUDE.md` files in parent folders, home-directory files, the memory index, and skill and
  subagent descriptions.
- **Invisible characters** (zero-width, bidirectional controls, Unicode tags) that can hide instructions
  from a human reviewer.
- **Likely secrets**, reported by kind and line, never printed.
- **Personal paths and e-mail addresses** in files that Git would publish.
- **Imports that pull off-desk material** (paths listed in `.agentignore`) into every session.
- **Hits from your own term list** (client names, code names, vocabulary your methods do not use), as
  counts only.
- **What else is on the desk**: MCP servers, and PDFs or images the agent can open.

It exits with code 1 on errors. Use `--json` for tools, `--budget 4000` to fail when more than 4,000 tokens
load at session start, and `--all` to check every file Git would publish before you make a repository public.
`cleandesk strip` removes invisible characters without printing them.

## The method

**The agent should see what the task needs and nothing else.** Most of what fills a context is not
needed: a test statistic does not depend on the title of the paper its data came from, and a bug fix does
not need last quarter's meeting notes. So the fix is not to disguise anything but to stop loading
irrelevant material, and to write the project in the vocabulary of the discipline the work actually
belongs to.

<p align="center">
  <img src="docs/assets/tiers.svg" width="900" alt="Three tiers: on the desk (always loaded, small and clean), in the drawers (working files, read when a task needs them), in the locked cabinet (restricted area, read only with permission in the current session)">
</p>

| Tier | What | Rule |
|---|---|---|
| **On the desk**: always loaded | instruction files and their imports, memory index, skill descriptions, MCP tool definitions | small and clean; reviewed like code |
| **In the drawers**: working files | code and comments, notes, manuscript body, result tables, script output | read when a task needs them; cite by authors and year; neutral, accurate identifiers |
| **In the locked cabinet**: restricted area | original documents, raw data, full citations, source addresses, the term list | read only with explicit permission in the current session |

**Off-desk paths** are the ones listed in `.agentignore`: the restricted area, secret files and anything
else agents should not read without your permission. cleandesk leaves them out of its scans and writes
them into each agent's own settings.

### Seven rules

1. **Load what the task needs.** Everything else stays in a drawer or in the cabinet.
2. **Keep the desk small.** Always-loaded files are paid for on every request and read on every task.
3. **Point, don't paste.** A one-line pointer beats an `@import` of a long document.
4. **Originals go in the cabinet.** Working files cite by authors and year and point to
   `restricted/sources.md`.
5. **Print summaries, not records.** Scripts read raw data and report only what the task needs.
6. **Enforce with settings, not only with words.** Instruction files advise; permission rules and ignore
   files enforce. cleandesk writes both from one `.agentignore`.
7. **One task per session.** Start fresh for each task; a restricted task gets its own session and ends
   with a clean note.

The full guide covers diagnosis, the restricted area, working practice and migration:
[docs/guide.md](docs/guide.md).

## Commands

| Command | What it does |
|---|---|
| `cleandesk audit` | Lists what agents load automatically, estimates tokens and flags what does not belong. |
| `cleandesk init` | Creates `.agentignore`, a `restricted/` area (README, `sources.md`, `terms.txt`, `docs/`, `data/`), Git ignore entries and a "Restricted material" section in `CLAUDE.md` and/or `AGENTS.md` (creating `AGENTS.md` if neither exists), then runs `sync` for the agents it detects. |
| `cleandesk sync` | Writes `.agentignore` into each agent's own mechanism: Claude Code permission rules (secret files always denied), `.cursorignore`, `.geminiignore`, `.aiignore` and more. `--check` for CI, `--dry-run` to preview. |
| `cleandesk scan` | Counts term-list hits in file contents and names. Never prints a term or a match: terms are named by line number (`term L3`). |
| `cleandesk check` | Fails on term hits, errors in auto-loaded files, or stale ignore files. Built for pre-commit and CI. |
| `cleandesk strip` | Removes the invisible characters `audit` reports, printing only counts. |
| `cleandesk guard` | Claude Code PreToolUse hook: asks before off-desk paths are read, and stops content searches that would include them. |
| `cleandesk agents` | Lists the supported agents and the files each one loads. |

Options and exit codes: [docs/cli.md](docs/cli.md).

## Supported agents

| Agent | Loads automatically (project) | `cleandesk sync` writes |
|---|---|---|
| Claude Code | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/`, `CLAUDE.md` in parent folders, `@` imports, memory index, skill and subagent descriptions; `AGENTS.md` when there is no `CLAUDE.md` | `ask` (or `deny`) rules in `.claude/settings.json` |
| OpenAI Codex | `AGENTS.override.md` or else `AGENTS.md`, from the repository root down, and in `~/.codex/` | a note: Codex has no ignore file (use a permission profile) |
| Gemini CLI, Gemini Code Assist | `GEMINI.md` with `@` imports, `~/.gemini/GEMINI.md` | `.geminiignore`, `.aiexclude` |
| GitHub Copilot | `.github/copilot-instructions.md`, `.github/instructions/`, `AGENTS.md`; `CLAUDE.md` and `GEMINI.md` in the CLI and cloud agent | the paths for its content-exclusion setting |
| Cursor | `.cursor/rules/` (always-apply rules), `AGENTS.md`, `CLAUDE.md` | `.cursorignore` |
| Windsurf (Devin Desktop) | `AGENTS.md`, `.devin/rules/`, `.windsurf/rules/`, `CLAUDE.md` | `.devinignore` (and a legacy `.codeiumignore`) |
| JetBrains AI Assistant, Junie | `.aiassistant/rules/`, `.junie/`, `AGENTS.md` | `.aiignore` |
| Cline, Roo Code, Kilo Code | `.clinerules`, `.roo/rules/`, `.kilocode/rules/`, `AGENTS.md` | `.clineignore`, `.rooignore`, `.kilocodeignore` |
| Aider | nothing until you name files with `--read` | `.aiderignore` |
| Continue, Augment, Kiro, Crush, Warp | `.continue/rules/`, `.augment/rules/`, `.kiro/steering/`, `CRUSH.md`, `WARP.md`, `AGENTS.md` | `.continueignore`, `.augmentignore`, `.kiroignore`, `.crushignore`, `.warpindexingignore` |
| Qwen Code | `QWEN.md`, `AGENTS.md`, `.qwen/rules/` | nothing needed: it reads `.agentignore` itself |
| Zed, OpenCode, Amp, Goose, Amazon Q, Factory Droid, Antigravity, OpenHands, Trae, Tabnine | their rules files, `AGENTS.md` or the first of several fallbacks | a note on each agent's own setting |

What each agent loads, how its exclusion works and where it falls short, with sources:
[docs/agents.md](docs/agents.md).

## Scope and non-goals

The project started from one specific problem: methodological work (statistics, machine learning,
computing) whose data example comes from a sensitive-adjacent field, blocked by safety checks over material
the work did not use. For that use, and for everything else here, these limits hold:

- This is for reducing **false positives** on work that is genuinely outside the sensitive field. If the work
  itself is research in that field, this method is not appropriate: use the provider's normal paths.
- It does not hide anything. Everything that enters the context is still judged by the classifier; material is
  only kept out of the context when the task does not need it. The original material stays intact and available.
- It is not a code-word scheme. Replacing domain concepts by euphemisms that mean the same thing is out of scope.
  The rule is to use the methodological discipline's own terms where they are the accurate description (for a
  statistics project: parameter, contrast, site, state, reference, row, calibration, false discovery rate), and
  to leave out domain detail that the method does not use.
- When a false positive happens anyway, report it to the provider (the pause dialog usually has a feedback link).
- It is not a security boundary. Permission rules, ignore files and the guard hook stop an honest agent from
  wandering; they are not a sandbox against a hostile one. For hard isolation, use a sandbox or a separate
  checkout without the material.
- It does not replace secret scanning or code review. The audit flags likely secrets and hidden characters in
  the files agents load; dedicated scanners and human review still apply.

## Privacy

cleandesk runs locally, makes no network requests, collects no telemetry and has no dependencies. It never
prints a secret, a hidden string or a term from your list; findings name a kind and a line number. It
changes files only when you run `init`, `sync` or `strip`; `init` and `sync` keep your own content outside the
blocks they generate.

## Status

Version 0.1. The method was written from one case: a statistics project whose data example comes from a
sensitive-adjacent field. A prompt that had paused sessions reliably (the session read a manuscript and its
bibliography) ran without a pause after the migration. That was appropriate because the work was
methodological, the material it left out was not needed for the task, and the originals stayed available.
It is one project, one prompt and one model version, so it is anecdotal. This repository uses its own
method: its agents load about 1,000 tokens at session start. The other benefits rest on the published evidence in
[docs/evidence.md](docs/evidence.md). Reports of what works and what does not are welcome.

## Documentation

- [Guide](docs/guide.md): diagnosis, the restricted area, working practice, migration.
- [Agent reference](docs/agents.md): what each agent loads and how to keep files out, with sources.
- [Evidence](docs/evidence.md): the research and incidents behind the rules.
- [False positives](docs/false-positives.md): when a safety check pauses legitimate work.
- [Cases](docs/cases.md): common situations and what to do about them.
- [CLI reference](docs/cli.md) and [FAQ](docs/faq.md).
- [Templates](templates/): instruction-file sections and settings for each agent.

## Contributing

Issues and pull requests are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Corrections to the agent
reference are especially useful, because agents change quickly.

## License

[MIT](LICENSE)
