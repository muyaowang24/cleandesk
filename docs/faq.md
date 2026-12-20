# FAQ

**Is this a way to get around safety checks?**
No. Everything that enters the context is still judged; cleandesk only helps you stop loading material a task
does not need, and it says so in its [scope and non-goals](../README.md#scope-and-non-goals). It recommends
reporting false positives, and it is not appropriate for work that is itself research in a sensitive field.
Most users will care about the other effects: better answers, lower cost, fewer leaks.

**Does it send anything anywhere?**
No. cleandesk runs locally, makes no network requests, collects no telemetry and has no dependencies.

**Will it print my secrets or my term list?**
No. Findings name a kind and a line number. Terms are referred to by their line number in the list (`term L3`),
and hidden text is reported by code point, never decoded.

**How accurate are the token numbers?**
They are estimates: about four characters per token for ASCII text and one token per other character. Tokenizers
differ between models; use the numbers to compare files and to set budgets, not for billing.

**Which agents are supported?**
More than 20: Claude Code, Codex, Gemini CLI, GitHub Copilot, Cursor, Windsurf, JetBrains, Zed, Cline, Roo Code,
Kilo Code, Aider, Continue, Augment, Kiro, Crush, Warp, Qwen Code, Goose, OpenCode, Amp, Amazon Q, Factory Droid,
Antigravity, OpenHands and Trae. Coverage differs; see the [agent reference](agents.md).

**Why `.agentignore` and not `.aiignore` or my agent's own file?**
Each agent has its own file and its own semantics, and some have none. `.agentignore` is one source that
`cleandesk sync` translates into each agent's mechanism (Qwen Code reads it directly). `.aiignore` is JetBrains'
file, which `sync` also writes.

**Is an ignore file enough?**
No. Ignore files and permission rules stop an honest agent from wandering, but most do not cover the terminal, and
none is a sandbox. For hard limits, use your agent's sandbox or a checkout that does not contain the material.

**Do I need the restricted area?**
Only if you keep material that tasks rarely need: originals, raw data, full citations, client documents. Many
projects only need the audit and a shorter instruction file.

**Does the guard hook slow Claude Code down?**
It is a short Python script that reads one JSON object and a small ignore file, so it is quick. It needs `python3`
on the `PATH`. Set `CLEANDESK_GUARD=off` to disable it.

**Can I use it in CI?**
Yes: `cleandesk check` exits with 1 on problems. Use the [GitHub Action](../templates/github/cleandesk.yml) or the
[pre-commit hook](../templates/pre-commit-config.yaml), and pass a term list as a secret (`CLEANDESK_TERMS`).

**Why Python?**
It runs everywhere agents run, the standard library covers everything the tool needs, and `uvx` or `pipx` run it
without touching your project's environment.

**How do I report a wrong fact about an agent?**
Open an issue or a pull request with a link to the agent's documentation. Agents change quickly; corrections are
the most useful contribution.
