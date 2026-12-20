# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub: **Security > Report a vulnerability** on this repository.
Do not open a public issue for a vulnerability. You can expect a first answer within a week.

Examples of what to report: cleandesk printing a secret, a hidden string or a term from a term list; `sync` or
`init` overwriting content outside their generated blocks; the guard hook crashing or blocking a session in a way
that cannot be turned off.

## What cleandesk is not

- The guard hook, the permission rules and the ignore files that `sync` writes stop an honest agent from
  wandering. They are not a sandbox against a hostile agent or a malicious script. Bypasses of that kind are known
  limits, documented in [docs/agents.md](docs/agents.md), not vulnerabilities.
- The secret and invisible-character detectors are heuristics. They complement dedicated secret scanners and
  code review; a missed pattern is a bug worth reporting, not a vulnerability.

## Supported versions

The latest release receives fixes.
