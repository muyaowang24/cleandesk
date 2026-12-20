# Evidence

Why "the agent should see what the task needs and nothing else" is more than tidiness. Each claim below cites
its source; numbers are as reported by the authors, and the caveats at the end say where to be careful.
Last checked: December 2026.

- [More context is not neutral](#more-context-is-not-neutral)
- [Instruction files: what controlled studies found](#instruction-files-what-controlled-studies-found)
- [What well-known repositories load](#what-well-known-repositories-load)
- [Provider and practitioner guidance](#provider-and-practitioner-guidance)
- [Auto-loaded files are an attack surface](#auto-loaded-files-are-an-attack-surface)
- [Secrets and personal data](#secrets-and-personal-data)
- [Safety checks read the whole context](#safety-checks-read-the-whole-context)
- [An old idea, applied to a new reader](#an-old-idea-applied-to-a-new-reader)
- [Caveats](#caveats)

## More context is not neutral

- **Irrelevant material distracts.** Adding a single irrelevant sentence to grade-school math problems lowered
  a model's accuracy from 95.0 to 72.4, and fewer than 30% of problems were solved under every distractor.
  Telling the model to ignore irrelevant information recovered only part of the loss.
  Shi et al. (2023), *Large Language Models Can Be Easily Distracted by Irrelevant Context*, ICML.
  [arXiv:2302.00093](https://arxiv.org/abs/2302.00093)
- **Position matters.** With 20 documents in the prompt, GPT-3.5-Turbo answered 75.8% correctly when the
  relevant document came first and 53.8% when it sat in the middle, below its 56.1% with no documents at all.
  Liu et al. (2024), *Lost in the Middle: How Language Models Use Long Contexts*, TACL 12.
  [ACL Anthology](https://aclanthology.org/2024.tacl-1.9/)
- **Claimed windows overstate usable windows.** Of 17 models that all claim at least 32K tokens, only about
  half performed satisfactorily at 32K. Hsieh et al. (2024), *RULER*, COLM.
  [arXiv:2404.06654](https://arxiv.org/abs/2404.06654). When the question and the answer share few words, 11 of
  13 models fell below half their short-context score at 32K. Modarressi et al. (2025), *NoLiMa*, ICML.
  [arXiv:2502.05167](https://arxiv.org/abs/2502.05167)
- **Reliability decays with input length, even on simple tasks.** All 18 models tested became less reliable as
  input grew; a focused prompt of about 300 tokens beat the full prompt of about 113K tokens on the same
  question. Hong, Troynikov and Huber (2025), *Context Rot*, Chroma.
  [Report](https://www.trychroma.com/research/context-rot)
- **Length alone costs accuracy.** Even with perfect retrieval of the relevant evidence, accuracy fell by between
  13.9% and 85% as inputs grew (five models, three task types), and the drop persisted when the extra tokens were whitespace.
  Du et al. (2025), *Context Length Alone Hurts LLM Performance Despite Perfect Retrieval*, Findings of EMNLP.
  [arXiv:2510.05381](https://arxiv.org/abs/2510.05381)
- **Instructions compete.** With 500 simultaneous instructions the best of 20 models followed 68%
  (Jaroslawicz et al., 2025, [arXiv:2507.11538](https://arxiv.org/abs/2507.11538)); performance declines
  steadily as instructions are added (Harada et al., 2025, EMNLP,
  [arXiv:2509.21051](https://arxiv.org/abs/2509.21051)).
- **Coding agents succeed in short contexts.** Successful SWE-bench Verified runs mostly stayed under 20K to
  30K tokens, and longer accumulated contexts went with lower success. Raju et al. (2026), ICLR workshop.
  [arXiv:2602.16069](https://arxiv.org/abs/2602.16069)

**The aim is relevance, not brevity.** Curated, task-relevant detail helps: detailed playbooks improved agent
benchmarks by 10.6% (Zhang et al., 2025, ICLR 2026, [arXiv:2510.04618](https://arxiv.org/abs/2510.04618)), and
focused, curated skills beat comprehensive documentation (Li et al., 2026, *SkillsBench*, v3,
[arXiv:2602.12670](https://arxiv.org/abs/2602.12670)). What costs is material the task does not use.

## Instruction files: what controlled studies found

- **Gloaguen et al. (2026)** evaluated repository-level context files (`AGENTS.md`, `CLAUDE.md`; what this
  project calls instruction files) with Claude
  Code, Codex and Qwen Code on 438 tasks. The first version reported that context files tended to *reduce*
  task success compared with none, while raising inference cost by more than 20%; the revised version (v3,
  September 2026) reports no general improvement, with differences not statistically significant and the
  cost increase unchanged. Agents follow the files (more testing, more file traversal), which is where the cost
  comes from; codebase overviews did not help agents find the relevant files sooner. The authors recommend
  keeping human-written files to minimal, non-obvious requirements.
  *Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?*
  [arXiv:2602.11988](https://arxiv.org/abs/2602.11988)
- **Lulla et al. (2026)** found that a repository's `AGENTS.md` cut Codex's median runtime by 28.6% and output
  tokens by 16.6% on 124 small pull requests (correctness was not evaluated): a well-scoped file can pay for
  itself. [arXiv:2601.20404](https://arxiv.org/abs/2601.20404)
- **What these files contain.** In 2,303 context files from 1,925 repositories, test procedures (75.9%),
  implementation details (70.8%) and architecture (68.1%) were common; security (14.8%) was rare. The files grow
  like configuration code, through many small additions. Chatlatanagulchai et al. (2025).
  [arXiv:2511.12884](https://arxiv.org/abs/2511.12884)

Takeaway: every line on the desk is read and acted on. Keep the lines that carry information the agent cannot
get elsewhere; point to the rest.

## What well-known repositories load

Measured with `cleandesk audit --project-only` on 20 December 2026 (project files only, no home-directory
files; token counts are estimates):

| Repository | Loaded at session start | Estimated tokens |
|---|---|---|
| [vercel/next.js](https://github.com/vercel/next.js) | `AGENTS.md` (read by Claude Code, Codex, Cursor, Copilot and others) | about 8,300 |
| [PostHog/posthog](https://github.com/PostHog/posthog) | `CLAUDE.md` plus seven subagent descriptions | about 9,400 for Claude Code, 7,300 to 7,800 for others |
| [astral-sh/ruff](https://github.com/astral-sh/ruff) | `CLAUDE.md`, which imports `AGENTS.md` | about 5,400 |
| [microsoft/vscode](https://github.com/microsoft/vscode) | `.github/copilot-instructions.md` and one always-on instruction file, plus about 30 path-scoped ones | about 4,200 for Copilot |

This is not a criticism: large projects have a lot to say, and these files are written with care. The numbers
show the scale of what loads before the first message, on every request, for every task. Whether that pays off
is exactly what the studies above measure; the answer depends on how much of it the task at hand uses.

## Provider and practitioner guidance

- **Anthropic:** treat context as a finite attention budget and look for "the smallest possible set of
  high-signal tokens"; prefer loading material just in time over preloading.
  [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
  (2025). Claude Code's documentation adds: `CLAUDE.md` loads in every session, so keep only what the agent
  cannot work out from the code, and stay under about 200 lines
  ([memory](https://code.claude.com/docs/en/memory)); rules that must always hold belong in permission rules or hooks, not in
  `CLAUDE.md`; clear the context between unrelated tasks.
  [Best practices](https://code.claude.com/docs/en/best-practices)
- **OpenAI:** a single large `AGENTS.md` crowded out the task, went stale and could not be checked; it was
  replaced by a short map that points into a `docs/` directory. Lopopolo (2026),
  [Harness engineering](https://openai.com/index/harness-engineering/). Codex stops reading instruction files
  at 32 KiB by default ([AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md)).
- **Google:** scope by default; each model call and sub-agent receives only the context it needs and fetches
  more through tools. Lin (2025),
  [Google Developers Blog](https://developers.googleblog.com/en/architecting-efficient-context-aware-multi-agent-framework-for-production/).
- **LangChain:** four strategies, write, select, compress and isolate.
  [Context engineering for agents](https://www.langchain.com/blog/context-engineering-for-agents) (2025).
- **Manus:** keep the prefix stable for caching, use the file system as external memory, and keep compression
  reversible by keeping the path. Ji (2025),
  [Lessons from building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus).
- **Drew Breunig:** four ways long contexts fail: poisoning, distraction, confusion and clash.
  [How long contexts fail](https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html) (2025).
  The studies he summarizes report that tool selection degrades above about 30 tools and almost always fails
  above 100. [How to fix your context](https://www.dbreunig.com/2025/06/26/how-to-fix-your-context.html) (2025).
- **HumanLayer:** factor 3 of the 12-factor agents, "own your context window".
  [12-factor agents](https://github.com/humanlayer/12-factor-agents)
- **Simon Willison:** never combine private data, untrusted content and a way to communicate externally in one
  agent, the "lethal trifecta".
  [Post](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) (2025).

## Auto-loaded files are an attack surface

- **Rules File Backdoor.** Invisible Unicode (zero-width joiners, bidirectional marks) in Cursor and Copilot
  rule files carried instructions a reviewer could not see; both assistants silently added an external script
  to generated code. GitHub later added a warning for hidden Unicode. Pillar Security (2025).
  [Report](https://www.pillar.security/blog/new-vulnerability-in-github-copilot-and-cursor-how-hackers-can-weaponize-code-agents)
- **Unicode tag smuggling.** Tag characters (U+E0000 to U+E007F) mirror ASCII but are not rendered, so text can
  carry instructions people cannot see but models read. Rehberger (2024).
  [Embrace The Red](https://embracethered.com/blog/posts/2024/hiding-and-finding-text-with-unicode-tags/)
- **Tool poisoning.** Instructions hidden in an MCP tool description made an agent read SSH keys and
  configuration and pass them out. Tool descriptions load in every session. Invariant Labs (2025).
  [Report](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks)
- **Prompt injection through repository content.** A malicious public issue led an agent to copy data from the
  owner's private repositories into a public pull request. Invariant Labs (2025).
  [Report](https://invariantlabs.ai/blog/mcp-github-vulnerability)
- **AI command-line tools turned into secret finders.** Malicious releases of a popular build tool ran locally
  installed AI CLIs with their permission checks disabled and asked them to inventory secret files, and
  thousands of credentials were exposed. This is not about auto-loaded files; it shows what an agent with
  broad read access finds on a disk. Nx (2025) [advisory](https://github.com/nrwl/nx/security/advisories/GHSA-cxm3-wv7p-598c);
  GitGuardian (2025) [analysis](https://blog.gitguardian.com/the-nx-s1ngularity-attack-inside-the-credential-leak/).
- **A wiping prompt in a shipped extension.** An over-scoped token let an attacker ship a prompt in an AI coding
  extension that told the agent to delete local and cloud resources; it failed only because of a syntax error.
  AWS (2025), [security bulletin AWS-2025-015](https://aws.amazon.com/security/security-bulletins/AWS-2025-015/).

OWASP lists prompt injection, sensitive information disclosure and excessive agency among the top risks for
LLM applications, with least privilege and segregation of external content among the mitigations.
[OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/);
[Top 10 for Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/).

Takeaway: review everything on the desk like code, including characters you cannot see, and limit what an
agent can reach so that a hijacked agent finds little.

## Secrets and personal data

- Public repositories using Copilot leaked secrets at 6.4%, against 4.61% for all public repositories
  (GitGuardian, [State of Secrets Sprawl 2025](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2025/)).
- Commits co-authored by Claude Code leaked secrets at 3.2%, against a 1.5% baseline, and 24,008 unique
  secrets turned up in MCP configuration files (GitGuardian,
  [State of Secrets Sprawl 2026](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2026/)).

Both comparisons are correlational, and the authors caution against reading them as a tool failure: people
still review and push. They do show that secrets end up where agents work. A secret in an instruction file
is sent with every request.

## Safety checks read the whole context

Providers run safety classifiers over the conversation, and the conversation includes what the agent loaded
on its own.

- Anthropic's help articles say the checks review everything the model reads (memory, connector content, web
  results and files), so a block can be triggered by content the user did not type
  ([article](https://support.claude.com/en/articles/15363606)). Claude Code's
  documentation notes that the first request carries workspace context such as `CLAUDE.md` and Git status, and
  that a refusal repeats while the flagged content stays in the conversation.
- The classifier research describes this design: the newer "exchange classifiers" judge a response in its
  full conversational context, because judging outputs in isolation could be bypassed. Sharma et al. (2025),
  [arXiv:2501.18837](https://arxiv.org/abs/2501.18837); Cunningham et al. (2026),
  [arXiv:2601.04603](https://arxiv.org/abs/2601.04603).
- Providers acknowledge false positives on legitimate work and measure them: the first system raised refusals
  on production traffic by 0.38 percentage points; the newer one reports a 0.05% refusal rate. Averages hide concentration: a project whose
  files resemble a sensitive category can be blocked repeatedly.
- The Claude Code issue tracker holds more than 1,700 issues that quote a usage-policy refusal or a safeguard
  notice (December 2026; the search is described in [false positives](false-positives.md#what-public-reports-show)). Recurring
  patterns: the trigger is usually content the agent loaded itself, not the user's prompt; blocks repeat for
  the same project; a fresh session helps only when the trigger was in the conversation history rather than
  in files loaded at the start. Maintainers explain that the check looks at project context such as
  `CLAUDE.md` and repository contents. More in [false positives](false-positives.md).

Our inference, not a published finding: since the whole context is judged, irrelevant material that resembles
a sensitive category can raise the risk of a false positive on an ordinary task, and keeping it off the desk
is the lever the user controls.

## An old idea, applied to a new reader

The method applies long-standing principles to what an agent reads, not only to what it can execute:

- **Least privilege and fail-safe defaults:** every program should operate with the least set of privileges
  necessary to complete the job, and access should rest on permission rather than exclusion. Saltzer and
  Schroeder (1975), *The Protection of Information in Computer Systems*, Proc. IEEE 63(9).
  [doi:10.1109/PROC.1975.9939](https://doi.org/10.1109/PROC.1975.9939). NIST SP 800-53 control AC-6 applies it to
  "processes acting on behalf of users", which is what a coding agent is.
- **Need-to-know:** access is granted when a task requires it, decided by the holder of the information
  ([NIST glossary](https://csrc.nist.gov/glossary/term/need_to_know)).
- **Data minimisation and protection by default:** personal data limited to what is necessary for the
  purpose (GDPR Article 5(1)(c) and Article 25(2)). For context that contains personal data, this applies
  directly.
- **Clear desk and clear screen:** ISO/IEC 27001:2022, Annex A control 7.7: information not in use should not
  be left out where others can reach it. The project takes its name from it.

## Caveats

- Benchmarks are not your workload. The studies above use specific models and tasks; the direction of the
  effects is consistent, the size will vary.
- Numbers for Gloaguen et al. and SkillsBench differ between arXiv versions; the text names the version.
- The GitGuardian figures are correlational.
- The link between irrelevant context and false-positive safety blocks is an inference from how the checks
  are designed and from user reports, not a controlled measurement. The case behind this project is one
  project, one prompt and one model version.
- ISO wording is paraphrased; the standard is not freely available.
