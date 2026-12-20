"""Terminal and JSON output."""

from __future__ import annotations

import json
import os
import sys
from typing import Any, TextIO

from cleandesk import registry
from cleandesk.audit import SEVERITY_ORDER, AuditReport, LoadedFile
from cleandesk.detect import ERROR, INFO, WARNING, Finding
from cleandesk.terms import ScanResult, mask_terms

SYMBOLS = {ERROR: "✖", WARNING: "⚠", INFO: "ℹ"}
ASCII_SYMBOLS = {ERROR: "x", WARNING: "!", INFO: "i"}


class Style:
    def __init__(self, stream: TextIO, color: bool | None = None) -> None:
        if color is None:
            if os.environ.get("NO_COLOR"):
                color = False
            elif os.environ.get("FORCE_COLOR"):
                color = True
            else:
                color = stream.isatty()
        self.color = color
        encoding = (getattr(stream, "encoding", None) or "").lower()
        self.unicode = "utf" in encoding if encoding else True

    def _wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.color else text

    def bold(self, text: str) -> str:
        return self._wrap("1", text)

    def dim(self, text: str) -> str:
        return self._wrap("2", text)

    def red(self, text: str) -> str:
        return self._wrap("31", text)

    def yellow(self, text: str) -> str:
        return self._wrap("33", text)

    def green(self, text: str) -> str:
        return self._wrap("32", text)

    def cyan(self, text: str) -> str:
        return self._wrap("36", text)

    def severity(self, severity: str) -> str:
        symbol = (SYMBOLS if self.unicode else ASCII_SYMBOLS)[severity]
        paint = {ERROR: self.red, WARNING: self.yellow, INFO: self.cyan}[severity]
        return paint(f"{symbol} {severity:<7}")

    def dot(self) -> str:
        return "·" if self.unicode else "-"


def _agents_label(agents: tuple[str, ...], width: int = 28) -> str:
    """Short agent names that fit ``width`` characters, then "+N" for the rest."""
    names = [registry.short_name(a) for a in agents]
    shown: list[str] = []
    for i, name in enumerate(names):
        rest = len(names) - i - 1
        candidate = ", ".join([*shown, name]) + (f" +{rest}" if rest else "")
        if shown and len(candidate) > width:
            break
        shown.append(name)
    hidden = len(names) - len(shown)
    return ", ".join(shown) + (f" +{hidden}" if hidden else "")


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


MAX_CONDITIONAL_ROWS = 8


def print_audit(
    report: AuditReport,
    out: TextIO = sys.stdout,
    color: bool | None = None,
    *,
    verbose: bool = False,
) -> None:
    s = Style(out, color)
    w = out.write
    w(f"{s.bold('cleandesk audit')} {s.dot()} {report.root}\n")

    always = [f for f in report.files if f.when == registry.ALWAYS]
    other = [f for f in report.files if f.when != registry.ALWAYS]
    width = max([len(_label(f)) for f in report.files] + [24])
    width = min(width, 56)

    def row(f: LoadedFile) -> None:
        label = _label(f)
        if len(label) > width:
            label = "…" + label[-(width - 1) :]
        tokens = f"{f.tokens:>7,}"
        note = f"  {s.dim(f.note)}" if f.note else ""
        when = "" if f.when == registry.ALWAYS else f"  {s.dim('(' + f.when + ')')}"
        w(f"  {label:<{width}}  {f.scope:<8}  {_agents_label(f.agents):<28}{tokens}{when}{note}\n")

    w(f"\n{s.bold('Loaded at the start of every session')}\n")
    if always:
        w(s.dim(f"  {'FILE':<{width}}  {'SCOPE':<8}  {'AGENTS':<28}{'TOKENS':>7}\n"))
        for f in always:
            row(f)
    else:
        w(s.dim("  nothing found\n"))
    if other:
        w(f"\n{s.bold('Loaded only when relevant or when asked')}\n")
        shown = other if verbose else sorted(other, key=lambda f: -f.tokens)[:MAX_CONDITIONAL_ROWS]
        for f in shown:
            row(f)
        hidden = [f for f in other if f not in shown]
        if hidden:
            total = sum(f.tokens for f in hidden)
            w(s.dim(f"  ... {len(hidden)} more ({total:,} tokens); --verbose lists them\n"))

    totals = report.always_tokens()
    if totals:
        groups: dict[int, list[str]] = {}
        for agent, n in totals.items():
            groups.setdefault(n, []).append(agent)
        items = list(groups.items())
        parts = [f"{_agents_label(tuple(ids))} ~{n:,}" for n, ids in items[:4]]
        rest = items[4:]
        if rest:
            count = sum(len(ids) for _, ids in rest)
            low, high = rest[-1][0], rest[0][0]
            span = f"~{high:,}" if low == high else f"~{low:,} to ~{high:,}"
            parts.append(f"{count} more {span}")
        w(f"\n{s.bold('Tokens per session start:')} {f' {s.dot()} '.join(parts)}\n")
        w(s.dim("  (estimates: about 4 characters per token; models differ)\n"))

    findings = sorted(
        report.all_findings(), key=lambda pf: (SEVERITY_ORDER[pf[1].severity], pf[0], pf[1].line)
    )
    w(f"\n{s.bold('Findings')}\n")
    if not findings:
        w(f"  {s.green('none')}\n")
    for path, finding in findings:
        where = path if not finding.line else f"{path}:{finding.line}"
        w(f"  {s.severity(finding.severity)} {where}  {finding.message}\n")

    w(f"\n{s.bold('Also on the desk')}\n")
    notes: list[str] = []
    if report.documents_on_desk:
        notes.append(
            f"{_plural(len(report.documents_on_desk), 'document')} (PDF, image, office) agents "
            "can open: move them off-desk unless tasks need them"
        )
    for rel, servers in report.mcp_servers.items():
        notes.append(
            f"{_plural(len(servers), 'MCP server')} in {rel} ({', '.join(servers)}): "
            "their tool definitions load every session"
        )
    if report.terms_source:
        hits = sum(f.term_hits for f in report.files)
        notes.append(f"term list {report.terms_source}: {_plural(hits, 'hit')} in loaded files")
    else:
        notes.append("no term list configured (optional; see `cleandesk scan --help`)")
    if report.scanned_all:
        notes.append(f"checked {_plural(report.scanned_all, 'other file')} (--all)")
    for note in notes:
        w(f"  {s.dim(note)}\n")

    errors, warnings, infos = (report.count(x) for x in (ERROR, WARNING, INFO))
    summary = f"{_plural(errors, 'error')}, {_plural(warnings, 'warning')}, {infos} info"
    paint = s.red if errors else s.yellow if warnings else s.green
    w(f"\n{paint(summary)}\n")


def _label(f: LoadedFile) -> str:
    return f"  @{f.display}" if f.scope == "import" else f.display


def audit_json(report: AuditReport) -> dict[str, Any]:
    return {
        "root": str(report.root),
        "files": [
            {
                "path": f.display,
                "scope": f.scope,
                "agents": list(f.agents),
                "when": f.when,
                "tokens": f.tokens,
                "lines": f.lines,
                "imported_by": f.imported_by,
                "term_hits": f.term_hits,
                "note": f.note,
                "findings": [_finding(x) for x in f.findings],
            }
            for f in report.files
        ],
        "tokens_per_session": report.always_tokens(),
        "findings": [{"path": p, **_finding(x)} for p, x in report.all_findings()],
        "mcp_servers": report.mcp_servers,
        "documents_on_desk": report.documents_on_desk,
        "terms_source": report.terms_source,
        "summary": {
            "errors": report.count(ERROR),
            "warnings": report.count(WARNING),
            "info": report.count(INFO),
        },
    }


def _finding(f: Finding) -> dict[str, Any]:
    return {"line": f.line, "kind": f.kind, "severity": f.severity, "message": f.message}


def print_scan(
    result: ScanResult,
    *,
    by_term: bool,
    show_lines: bool,
    excluded: str,
    out: TextIO = sys.stdout,
    color: bool | None = None,
) -> None:
    s = Style(out, color)
    w = out.write
    head = (
        f"{_plural(len(result.hits), 'file')} with hits ({_plural(result.total, 'hit')}) "
        f"{s.dot()} {_plural(len(result.terms), 'term')} from {result.terms.source} {s.dot()} "
        f"{_plural(result.files_scanned, 'file')} scanned{excluded}"
    )
    w((s.red(head) if result.hits else s.green(head)) + "\n")
    if result.skipped:
        parts = ", ".join(f"{n} {reason}" for reason, n in sorted(result.skipped.items()))
        w(s.dim(f"content not scanned (names were): {parts}\n"))
    if not result.hits:
        return
    w("\n")
    if by_term:
        for line, (hits, files) in result.by_term().items():
            w(f"  term L{line:<5} {_plural(hits, 'hit'):>10} in {_plural(files, 'file')}\n")
        return
    shown = {h.path: mask_terms(h.path, result.terms) for h in result.hits}
    width = min(max(len(p) for p in shown.values()), 70)
    for h in result.hits:
        name_note = f"  {s.dim('(in file name)')}" if h.name and not h.content else ""
        name_note = name_note or (f"  {s.dim('(also in file name)')}" if h.name else "")
        label = shown[h.path]
        path = label if len(label) <= width else "…" + label[-(width - 1) :]
        w(f"  {path:<{width}}  {h.total:>5}{name_note}\n")
        if show_lines and h.lines:
            w(s.dim(f"  {'':<{width}}  lines {', '.join(map(str, h.lines))}\n"))


def scan_json(result: ScanResult) -> dict[str, Any]:
    return {
        "terms_source": result.terms.source,
        "terms": len(result.terms),
        "files_scanned": result.files_scanned,
        "total_hits": result.total,
        "skipped": result.skipped,
        "files": [
            {
                "path": mask_terms(h.path, result.terms),
                "hits": h.total,
                "content": {f"L{k}": v for k, v in h.content.items()},
                "name": {f"L{k}": v for k, v in h.name.items()},
                "lines": h.lines,
            }
            for h in result.hits
        ],
        "by_term": {f"L{k}": {"hits": v[0], "files": v[1]} for k, v in result.by_term().items()},
    }


def dump_json(data: Any, out: TextIO = sys.stdout) -> None:
    json.dump(data, out, indent=2, ensure_ascii=False)
    out.write("\n")
