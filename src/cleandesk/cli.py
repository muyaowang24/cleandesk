"""Command-line interface."""

from __future__ import annotations

import argparse
import contextlib
import sys
import traceback
from pathlib import Path
from typing import TextIO

from cleandesk import __version__, registry
from cleandesk.audit import audit
from cleandesk.detect import ERROR, WARNING, strip_invisible
from cleandesk.guard import main as guard_main
from cleandesk.project import AGENTIGNORE, ConfigError, Project
from cleandesk.report import Style, audit_json, dump_json, print_audit, print_scan, scan_json
from cleandesk.scaffold import ScaffoldError, apply_init, plan_init
from cleandesk.sync import SyncError, apply_sync, plan_sync
from cleandesk.terms import TermListError, load_terms, mask_terms, scan

EXIT_OK, EXIT_FINDINGS, EXIT_ERROR = 0, 1, 2

DESCRIPTION = """\
Context hygiene for AI coding agents: see what your agent loads, keep everything else off its
desk. Run `cleandesk audit` in a project to start."""


def _color(args: argparse.Namespace) -> bool | None:
    return False if args.no_color else None


def _project(args: argparse.Namespace) -> Project:
    return Project.load(Path(args.directory))


def cmd_audit(args: argparse.Namespace, out: TextIO) -> int:
    project = _project(args)
    if args.budget is not None:
        project.config.budget = args.budget
    terms = load_terms(project, args.terms)
    report = audit(project, terms=terms, include_home=not args.project_only, scan_all=args.all)
    if args.json:
        dump_json(audit_json(report), out)
    else:
        print_audit(report, out, _color(args), verbose=args.verbose)
    failing = report.count(ERROR) + (report.count(WARNING) if args.strict else 0)
    return EXIT_FINDINGS if failing else EXIT_OK


def cmd_scan(args: argparse.Namespace, out: TextIO) -> int:
    project = _project(args)
    terms = load_terms(
        project, args.terms, ignore_case=not args.case_sensitive, fixed=args.fixed_strings
    )
    if terms is None:
        raise TermListError(
            "no term list found: pass --terms FILE, set $CLEANDESK_TERMS or "
            "$CLEANDESK_TERMS_FILE, or create restricted/terms.txt (`cleandesk init`)"
        )
    if args.paths:
        files = _expand(project, args.paths, Path(args.directory))
    else:
        files = project.files(include_ignored=args.all_files)
    result = scan(project, terms, files, with_lines=args.lines)
    if args.json:
        dump_json(scan_json(result), out)
    else:
        source = project.offdesk_source or "restricted/ (default)"
        print_scan(
            result,
            by_term=args.by_term,
            show_lines=args.lines,
            excluded=f" {Style(out, _color(args)).dot()} off-desk paths excluded ({source})",
            out=out,
            color=_color(args),
        )
    return EXIT_FINDINGS if result.hits else EXIT_OK


def _expand(project: Project, paths: list[str], base: Path) -> list[str]:
    """Turn command-line paths (relative to ``base``, the -C directory) into working files."""
    out: list[str] = []
    working = set(project.files())
    for raw in paths:
        path = Path(raw)
        if not path.is_absolute():
            path = base / path
        if not path.exists():
            raise ConfigError(f"no such file or directory: {raw}")
        rel = project.rel(path.resolve())
        if rel.startswith(".."):
            raise ConfigError(f"outside the project: {raw}")
        if path.is_dir():
            prefix = f"{rel}/" if rel else ""
            out.extend(f for f in sorted(working) if f.startswith(prefix))
        elif rel in working:
            out.append(rel)
    return sorted(dict.fromkeys(out))


def cmd_check(args: argparse.Namespace, out: TextIO) -> int:
    project = _project(args)
    s = Style(out, _color(args))
    failed = False
    lines: list[str] = []
    files = _expand(project, args.files, Path(args.directory)) if args.files else None

    if not args.no_terms:
        terms = load_terms(project, args.terms)
        if terms is None:
            lines.append(s.dim("terms   skipped (no term list)"))
        else:
            result = scan(project, terms, files if files is not None else project.files())
            if result.hits:
                failed = True
                lines.append(
                    s.red(f"terms   {result.total} hit(s) in {len(result.hits)} file(s): ")
                    + ", ".join(mask_terms(h.path, terms) for h in result.hits[:10])
                    + (" ..." if len(result.hits) > 10 else "")
                )
            else:
                lines.append(s.green(f"terms   ok ({result.files_scanned} files)"))

    if not args.no_audit:
        report = audit(project, include_home=False, scan_all=False)
        wanted = {ERROR, WARNING} if args.strict else {ERROR}
        problems = [
            (path, f)
            for path, f in report.all_findings()
            if f.severity in wanted and (files is None or path in files or path == "(budget)")
        ]
        if problems:
            failed = True
            for path, f in problems:
                where = f"{path}:{f.line}" if f.line else path
                lines.append(s.red(f"audit   {where}  {f.message}"))
        else:
            lines.append(s.green(f"audit   ok ({len(report.files)} auto-loaded files)"))

    if not args.no_sync:
        if (project.root / AGENTIGNORE).is_file():
            try:
                plan = plan_sync(project)
            except SyncError as exc:
                failed = True
                lines.append(s.red(f"sync    {exc}"))
            else:
                if plan.pending:
                    failed = True
                    stale = ", ".join(c.path for c in plan.pending)
                    lines.append(s.red(f"sync    out of date: {stale} (run `cleandesk sync`)"))
                else:
                    lines.append(s.green("sync    ok"))
        else:
            lines.append(s.dim(f"sync    skipped (no {AGENTIGNORE})"))

    if not args.quiet or failed:
        out.write("\n".join(lines) + "\n")
    return EXIT_FINDINGS if failed else EXIT_OK


def cmd_sync(args: argparse.Namespace, out: TextIO) -> int:
    project = _project(args)
    targets = list(registry.AGENTS) if args.all_targets else (args.target or None)
    plan = plan_sync(project, targets, claude_mode=args.claude_mode)
    s = Style(out, _color(args))
    if not plan.changes and not plan.notes:
        out.write(
            "no agents detected in this project; choose targets with --target "
            f"({', '.join(registry.AGENTS)}) or --all-targets\n"
        )
        return EXIT_OK
    for skipped in plan.skipped_patterns:
        out.write(s.yellow(f"note: Claude Code rules cannot express '{skipped}'; skipped\n"))
    if args.check:
        for change in plan.pending:
            out.write(s.red(f"out of date: {change.path}\n"))
        if not plan.pending:
            out.write(s.green("all generated files are up to date\n"))
        return EXIT_FINDINGS if plan.pending else EXIT_OK
    if args.dry_run:
        for change in plan.pending:
            out.write(change.diff())
        for note in plan.notes:
            out.write(s.dim(f"note: {note}\n"))
        if not plan.pending:
            out.write(s.green("nothing to change\n"))
        return EXIT_OK
    written = apply_sync(project, plan)
    for path in written:
        out.write(s.green(f"wrote {path}\n"))
    for change in plan.changes:
        if not change.changed:
            out.write(s.dim(f"up to date {change.path}\n"))
    for note in plan.notes:
        out.write(s.dim(f"note: {note}\n"))
    return EXIT_OK


def cmd_init(args: argparse.Namespace, out: TextIO) -> int:
    project = _project(args)
    s = Style(out, _color(args))
    plan = plan_init(project, directory=args.dir, instructions=args.instructions)
    if args.dry_run:
        for rel in plan.directories:
            out.write(f"would create directory {rel}/\n")
        for change in plan.changes:
            out.write(change.diff())
        for note in plan.notes:
            out.write(s.dim(f"note: {note}\n"))
        return EXIT_OK
    for path in apply_init(project, plan):
        out.write(s.green(f"wrote {path}\n"))
    for rel in plan.directories:
        out.write(s.green(f"created {rel}/\n"))
    for note in plan.notes:
        out.write(s.dim(f"note: {note}\n"))
    if not args.no_sync:
        project = _project(args)
        targets = args.target or None
        sync_plan = plan_sync(project, targets)
        for path in apply_sync(project, sync_plan):
            out.write(s.green(f"wrote {path}\n"))
        for note in sync_plan.notes:
            out.write(s.dim(f"note: {note}\n"))
        if not sync_plan.changes and not sync_plan.notes:
            out.write(
                s.yellow(
                    "note: no agents detected, so no agent settings were written; run "
                    "`cleandesk sync --target claude` (or another id from `cleandesk agents`)\n"
                )
            )
    out.write(
        "\nNext: move originals the tasks do not need into "
        f"{args.dir}/, then run `cleandesk audit`.\n"
    )
    return EXIT_OK


def _inside(project: Project, path: Path) -> bool:
    return not project.rel(path).startswith("..")


def cmd_strip(args: argparse.Namespace, out: TextIO) -> int:
    project = _project(args)
    s = Style(out, _color(args))
    if args.files:
        paths = [Path(f) if Path(f).is_absolute() else Path.cwd() / f for f in args.files]
    else:
        report = audit(project, include_home=False)
        paths = [f.path for f in report.files if _inside(project, f.path)]
    found = 0
    for path in paths:
        label = project.rel(path) if _inside(project, path) else str(path)
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            out.write(s.dim(f"skipped {label}: not readable as UTF-8 text\n"))
            continue
        cleaned, count = strip_invisible(text)
        if not count:
            continue
        found += count
        if args.check:
            out.write(s.red(f"{label}: {count} invisible character(s)\n"))
        else:
            path.write_bytes(cleaned.encode("utf-8"))
            out.write(s.green(f"removed {count} invisible character(s) from {label}\n"))
    if not found:
        out.write(s.green("no invisible characters found\n"))
    return EXIT_FINDINGS if found and args.check else EXIT_OK


def cmd_agents(args: argparse.Namespace, out: TextIO) -> int:
    s = Style(out, _color(args))
    agents = list(registry.AGENTS.values())
    name_w = max(len(a.name) for a in agents)
    id_w = max(len(a.id) for a in agents)
    writes = {a.id: a.ignore_file or "-" for a in agents} | {"claude": ".claude/settings.json"}
    ignore_w = max(len(w) for w in writes.values())
    out.write(s.dim(f"{'AGENT':<{name_w}}  {'ID':<{id_w}}  {'SYNC WRITES':<{ignore_w}}  LOADS\n"))
    for agent in agents:
        files = [src.pattern for src in registry.PROJECT_SOURCES if agent.id in src.agents]
        if agent.id in registry.FIRST_MATCH:
            files.append("first of: " + ", ".join(registry.FIRST_MATCH[agent.id]))
        out.write(
            f"{s.bold(agent.name.ljust(name_w))}  {agent.id:<{id_w}}  "
            f"{writes[agent.id]:<{ignore_w}}  {s.dim(', '.join(files))}\n"
        )
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cleandesk", description=DESCRIPTION)
    parser.add_argument("--version", action="version", version=f"cleandesk {__version__}")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "-C", "--directory", default=".", metavar="DIR", help="project directory (default: .)"
    )
    common.add_argument("--no-color", action="store_true", help="disable colored output")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p = sub.add_parser(
        "audit",
        parents=[common],
        help="show what agents load automatically and flag what does not belong",
        description="List every file that agents load without being asked (instruction "
        "files, imports, parent-directory and home files, memory, skills), estimate tokens, "
        "and flag invisible characters, secrets, personal data, imports of off-desk paths and "
        "term-list hits. Exit code 1 if there are errors.",
    )
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--all", action="store_true", help="also check every on-desk file")
    p.add_argument(
        "--project-only",
        action="store_true",
        help="skip files outside the project (home and parent directories)",
    )
    p.add_argument("--budget", type=int, metavar="TOKENS", help="error above this many tokens")
    p.add_argument("--strict", action="store_true", help="fail on warnings too")
    p.add_argument("--verbose", action="store_true", help="list every conditional file")
    p.add_argument("--terms", metavar="FILE", help="term list (default: restricted/terms.txt)")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser(
        "scan",
        parents=[common],
        help="count term-list hits in on-desk files (never prints the terms)",
        description="Count matches of a term list in the content and names of on-desk files. "
        "Terms are referred to by their line number in the list (L3); matched text is never "
        "printed. Exit code 1 if there are hits.",
    )
    p.add_argument("paths", nargs="*", help="files or directories (default: whole project)")
    p.add_argument("--terms", metavar="FILE", help="term list (default: restricted/terms.txt)")
    p.add_argument("--by-term", action="store_true", help="counts per term instead of per file")
    p.add_argument("--lines", action="store_true", help="show line numbers of hits (no text)")
    p.add_argument("--fixed-strings", action="store_true", help="terms are literal strings")
    p.add_argument("--case-sensitive", action="store_true", help="match case")
    p.add_argument("--all-files", action="store_true", help="include Git-ignored files")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.set_defaults(func=cmd_scan)

    p = sub.add_parser(
        "check",
        parents=[common],
        help="CI and pre-commit gate: terms, auto-loaded files, generated ignore files",
        description="Fail (exit code 1) on term-list hits, errors in auto-loaded files, or "
        "ignore files that are out of date with .agentignore. With FILES (as pre-commit passes "
        "them), only those files are checked.",
    )
    p.add_argument("files", nargs="*", help="limit checks to these files")
    p.add_argument("--terms", metavar="FILE", help="term list (default: restricted/terms.txt)")
    p.add_argument("--no-terms", action="store_true", help="skip the term scan")
    p.add_argument("--no-audit", action="store_true", help="skip the auto-loaded file audit")
    p.add_argument("--no-sync", action="store_true", help="skip the ignore-file check")
    p.add_argument("--strict", action="store_true", help="fail on audit warnings too")
    p.add_argument("-q", "--quiet", action="store_true", help="print only failures")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser(
        "sync",
        parents=[common],
        help=f"write each agent's ignore settings from {AGENTIGNORE}",
        description=f"Copy the patterns of {AGENTIGNORE} into the ignore mechanism of every "
        "agent used in the project (detected from marker files) or of the agents you name. "
        "Existing content outside the generated block is kept.",
    )
    p.add_argument("--target", action="append", metavar="AGENT", help="agent id (repeatable)")
    p.add_argument("--all-targets", action="store_true", help="write for every known agent")
    p.add_argument(
        "--claude-mode",
        choices=("ask", "deny"),
        help="Claude Code rule type: ask (default, prompts the user) or deny",
    )
    p.add_argument("--check", action="store_true", help="exit 1 if anything is out of date")
    p.add_argument("--dry-run", action="store_true", help="show the changes without writing")
    p.set_defaults(func=cmd_sync)

    p = sub.add_parser(
        "init",
        parents=[common],
        help="set up a restricted area, .agentignore and access rules",
        description="Create .agentignore, a restricted directory with README, sources.md and "
        "terms.txt, Git ignore entries, and a 'Restricted material' section in the instruction "
        "file; then run sync. Existing files are kept.",
    )
    p.add_argument("--dir", default="restricted", help="restricted directory name")
    p.add_argument(
        "--instructions",
        action="append",
        metavar="FILE",
        help="instruction file to extend (default: CLAUDE.md and/or AGENTS.md)",
    )
    p.add_argument("--target", action="append", metavar="AGENT", help="sync target (repeatable)")
    p.add_argument("--no-sync", action="store_true", help="do not run sync afterwards")
    p.add_argument("--dry-run", action="store_true", help="show the changes without writing")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser(
        "strip",
        parents=[common],
        help="remove invisible characters from instruction files",
        description="Remove the invisible and bidirectional characters that `audit` reports from "
        "the given files, or from the project's auto-loaded files. Only counts are printed, never "
        "the characters or what they encode. With --check, report without changing anything.",
    )
    p.add_argument("files", nargs="*", help="files to clean (default: auto-loaded project files)")
    p.add_argument("--check", action="store_true", help="exit 1 if anything would be removed")
    p.set_defaults(func=cmd_strip)

    p = sub.add_parser("agents", parents=[common], help="list supported agents and their files")
    p.set_defaults(func=cmd_agents)

    sub.add_parser(
        "guard",
        help="Claude Code PreToolUse hook (reads the hook input on stdin)",
        description="Print an ask or deny decision when a tool call touches an off-desk path. "
        "Configure with CLEANDESK_GUARD=ask|deny|off.",
    ).set_defaults(func=None)
    return parser


def _tolerate_encoding_errors() -> None:
    """Never crash on a terminal or pipe that cannot show a file name (for example cp1252)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            with contextlib.suppress(ValueError, OSError):
                reconfigure(errors="replace")


def main(argv: list[str] | None = None, out: TextIO | None = None) -> int:
    _tolerate_encoding_errors()
    out = out or sys.stdout
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help(out)
        return EXIT_OK
    if args.command == "guard":
        return guard_main()
    try:
        return int(args.func(args, out))
    except (ConfigError, TermListError, SyncError, ScaffoldError) as exc:
        print(f"cleandesk: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        return 130
    except Exception:  # exit 1 means "findings", so a crash must not look like one
        traceback.print_exc()
        print("cleandesk: internal error; please report it", file=sys.stderr)
        return EXIT_ERROR
