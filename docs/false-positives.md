# When a safety check pauses legitimate work

AI providers run safety classifiers over agent sessions. Most of the time nobody notices. Sometimes an
ordinary task is blocked: Claude Code ends a turn with a usage-policy refusal or a notice that a safeguard was
triggered, or it switches the session to another model. This page explains why that can happen on
legitimate work, what helps, and where this project stops.

It was written from one case: a statistics project whose data example comes from a sensitive-adjacent field,
where sessions were paused while reading a manuscript and its bibliography. Nothing in the task needed that
material.

- [Why a block can come from content you did not type](#why-a-block-can-come-from-content-you-did-not-type)
- [What public reports show](#what-public-reports-show)
- [What to do](#what-to-do)
- [What not to do](#what-not-to-do)
- [If your work is in the field](#if-your-work-is-in-the-field)

## Why a block can come from content you did not type

- **The checks read the whole context.** Anthropic's help center says the checks review everything the model
  reads, including memory, connector content, web search results and files, so a block can be triggered by
  content the user did not type ([article](https://support.claude.com/en/articles/15363606)).
- **The first request already carries your workspace.** Claude Code's documentation explains that a model
  switch can happen on the first request of a session, because that request carries workspace context such as
  `CLAUDE.md` and Git status ([model configuration](https://code.claude.com/docs/en/model-config#automatic-model-fallback)).
- **The flag sticks to the conversation.** A refusal repeats while the flagged content stays in the
  conversation, including after resuming it ([errors](https://code.claude.com/docs/en/errors#usage-policy-refusal)).
- **This is by design, and the rates are low on average.** The classifiers judge responses in the context of
  the whole conversation, because judging them in isolation could be evaded. Their measured cost on production
  traffic is small: refusals rose by 0.38 percentage points with the first system (Sharma et al., 2025,
  [arXiv:2501.18837](https://arxiv.org/abs/2501.18837)) and the next reports a 0.05% refusal
  rate (Cunningham et al., 2026, [arXiv:2601.04603](https://arxiv.org/abs/2601.04603)). Averages hide
  concentration: a project whose files resemble a sensitive category can be blocked again and again.

So the question to ask is not only "what did I type?" but "what did the agent load?".

## What public reports show

A search of the Claude Code issue tracker in December 2026 found more than 1,700 issues that quote a
usage-policy refusal or a safeguard notice (GitHub issue search in `anthropics/claude-code` for
`"violate our Usage Policy"`, `"Usage Policy" in:title` and `"safeguard" in:title`, duplicates removed). Reading
a sample of them, the recurring patterns are:

- **The trigger is usually something the agent loaded itself**: a document it opened, a report quoting other
  sources, a bibliography, dataset labels, the output of a tool or hook, a skill, a screenshot returned by a
  tool. Often the user's own message was harmless.
- **Blocks repeat for the same project, data and model,** across sessions and sometimes across accounts.
- **A fresh session helps only when the trigger was in the conversation history.** When it is in files that
  load at session start (instruction files, memory, hook output), every new session starts blocked.
- **Once flagged content is in the conversation, later harmless turns keep failing;** even a `/compact`
  request can fail.
- **Retries sometimes succeed,** so the outcome is not deterministic.

Maintainers answer that the check looks at the whole conversation, including project context such as
`CLAUDE.md` and repository contents, that there is no exemption by field, and that the way to get a false
positive fixed is to report it with the request ID. Examples:
[#78074](https://github.com/anthropics/claude-code/issues/78074),
[#85271](https://github.com/anthropics/claude-code/issues/85271),
[#89354](https://github.com/anthropics/claude-code/issues/89354),
[#65721](https://github.com/anthropics/claude-code/issues/65721),
[#73803](https://github.com/anthropics/claude-code/issues/73803).

## What to do

1. **Report it.** In Claude Code, run `/feedback` and include the request ID shown with the error; a consent
   screen lets you choose how much of the session to send
   ([commands](https://code.claude.com/docs/en/commands)). In the Claude apps use "Send feedback"; for the API,
   contact support with the request ID. In Codex, run `/feedback` and choose "Safety Check". Reports are how the
   classifiers improve. If you file a public issue, describe the case in generic terms and leave the content
   out.
2. **Find what was loaded.** Run `cleandesk audit` to see every file that loads at session start, and note
   which file the agent read just before the block. To test whether your own customizations are involved,
   start Claude Code with `claude --safe-mode`: it disables `CLAUDE.md`, skills, plugins, hooks, MCP servers and
   auto memory, while Git status and directory names are still included
   ([debug your configuration](https://code.claude.com/docs/en/debug-your-config#test-against-a-clean-configuration)).
   Directory and file names count too, which is why the method renames originals.
3. **Take what the task does not need off the desk.** Move originals, bibliographies with titles, raw data and
   source addresses into the restricted area (`cleandesk init`), cite by authors and year, keep identifiers
   neutral and accurate, and let `cleandesk sync` stop agents from wandering into it. See the
   [guide](guide.md).
4. **Start a new session.** The flagged content stays in the old conversation. Clean first, then start fresh;
   `/clear` or `/rewind` remove content from the current conversation.
5. **Follow the options the notice offers.** Claude Code can switch to another model when a message is flagged,
   or ask you first (`/config`, "Switch models when a message is flagged").

## What not to do

- **Do not rename concepts so they read differently.** Euphemisms or code words for the same thing are out of
  scope for this project and do not make the work something else.
- **Do not encode, split or obscure content to get it past a check.** If a task needs material, it enters the
  context and is judged like anything else.
- **Do not paste the flagged content into public issues or forums.** Describe the situation generically.
- **Do not turn off safety features you do not control.** The levers here are your own files and your own
  context.

## If your work is in the field

This method is for work that is genuinely outside the sensitive field: methodology whose data example or
literature happens to come from it. If the work itself is research in that field, keeping its vocabulary out of
the context is not appropriate. Use the provider's normal paths: some providers run programs through which
vetted researchers or organizations can request adjusted access, and organizations can ask their account team.
See the [scope and non-goals](../README.md#scope-and-non-goals).
