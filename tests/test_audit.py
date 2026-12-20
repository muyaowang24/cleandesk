from __future__ import annotations

from pathlib import Path

from cleandesk.audit import audit, claude_project_dir_name, find_imports
from cleandesk.detect import ERROR, INFO, WARNING
from cleandesk.terms import parse_terms
from conftest import MakeTree, fake_github_token, load, write_tree


def by_display(report):  # type: ignore[no-untyped-def]
    return {f.display: f for f in report.files}


def test_find_imports_skips_code_and_mentions() -> None:
    text = (
        "See @docs/style.md and @~/.claude/extra.md.\n"
        "Email me at a@example.com, ping @alice.\n"
        "`@not/this.md`\n"
        "```\n@nor/this.md\n```\n"
        "Spaces: @Design\\ Docs/x.md\n"
        "Packages: @next/swc and @scope/name-core, but @./local/README\n"
    )
    assert find_imports(text) == [
        (1, "docs/style.md"),
        (1, "~/.claude/extra.md"),
        (7, "Design Docs/x.md"),
        (8, "./local/README"),
    ]


def test_project_files_imports_and_agents(make_tree: MakeTree, home: Path) -> None:
    root = make_tree(
        {
            "CLAUDE.md": "# Project\n@docs/style.md\n",
            "docs/style.md": "Use short sentences.\n@nested.md\n",
            "docs/nested.md": "Nested import.\n",
            "AGENTS.md": "Shared rules.\n",
            ".cursor/rules/always.mdc": "---\nalwaysApply: true\n---\nAlways.\n",
            ".cursor/rules/py.mdc": "---\nglobs: '*.py'\n---\nPython only.\n",
            ".github/copilot-instructions.md": "Copilot rules.\n",
        }
    )
    report = audit(load(root), home=home)
    files = by_display(report)
    assert files["docs/style.md"].scope == "import"
    assert files["docs/style.md"].imported_by == "CLAUDE.md"
    assert files["docs/nested.md"].imported_by == "docs/style.md"
    assert "claude" not in files["AGENTS.md"].agents  # CLAUDE.md exists, so no fallback
    assert "codex" in files["AGENTS.md"].agents
    assert files[".cursor/rules/always.mdc"].when == "always"
    assert files[".cursor/rules/py.mdc"].when == "conditional"
    totals = report.always_tokens()
    assert totals["claude"] == sum(
        files[k].tokens for k in ("CLAUDE.md", "docs/style.md", "docs/nested.md")
    )
    assert "cursor" in totals and "copilot" in totals


def test_imported_file_keeps_its_direct_readers(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({"CLAUDE.md": "@AGENTS.md\n", "AGENTS.md": "Shared rules.\n"})
    report = audit(load(root), home=home)
    agents_md = by_display(report)["AGENTS.md"]
    assert agents_md.scope == "import" and {"claude", "codex", "cursor"} <= set(agents_md.agents)
    totals = report.always_tokens()
    assert totals["codex"] == agents_md.tokens
    assert totals["claude"] == agents_md.tokens + by_display(report)["CLAUDE.md"].tokens


def test_claude_reads_agents_md_when_no_claude_md(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({"AGENTS.md": "Rules.\n"})
    report = audit(load(root), home=home)
    assert "claude" in by_display(report)["AGENTS.md"].agents


def test_import_into_offdesk_path_is_an_error(make_tree: MakeTree, home: Path) -> None:
    root = make_tree(
        {
            "CLAUDE.md": "@restricted/sources.md\n@missing.md\n",
            "restricted/sources.md": "originals\n",
        }
    )
    report = audit(load(root), home=home)
    claude = by_display(report)["CLAUDE.md"]
    messages = [(f.severity, f.message) for f in claude.findings]
    assert (ERROR, "imports an off-desk path (restricted/sources.md)") in messages
    assert (WARNING, "import target not found") in messages
    assert "restricted/sources.md" not in by_display(report)


def test_findings_in_loaded_files(make_tree: MakeTree, home: Path) -> None:
    root = make_tree(
        {
            "AGENTS.md": f"token {fake_github_token()}\nzero\u200bwidth\n<!-- note -->\n",
        }
    )
    report = audit(load(root), home=home)
    kinds = {(f.kind, f.severity) for f in by_display(report)["AGENTS.md"].findings}
    assert ("secret", ERROR) in kinds
    assert ("invisible", ERROR) in kinds
    assert ("hidden-comment", INFO) in kinds
    assert report.count(ERROR) == 2


def test_html_comments_flagged_unless_only_claude_reads_the_file(
    make_tree: MakeTree, home: Path
) -> None:
    root = make_tree({"CLAUDE.md": "<!-- Cursor and Copilot read this -->\nRules\n"})
    write_tree(home, {".claude/CLAUDE.md": "<!-- stripped by Claude Code -->\nRules\n"})
    files = by_display(audit(load(root), home=home))
    assert files["~/.claude/CLAUDE.md"].findings == []
    assert [f.kind for f in files["CLAUDE.md"].findings] == ["hidden-comment"]


def test_first_match_agents(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({".rules": "Zed rules.\n", "AGENTS.md": "Shared.\n", "CLAUDE.md": "Claude.\n"})
    files = by_display(audit(load(root), home=home))
    assert "zed" in files[".rules"].agents and "zed" not in files["AGENTS.md"].agents
    assert "opencode" in files["AGENTS.md"].agents and "opencode" not in files["CLAUDE.md"].agents
    only_claude = make_tree({"CLAUDE.md": "Claude.\n"}, name="p2")
    files = by_display(audit(load(only_claude), home=home))
    assert {"opencode", "kilo", "amp", "zed", "cursor"} <= set(files["CLAUDE.md"].agents)


def test_parent_home_memory_skills_and_subagents(tmp_path: Path, home: Path) -> None:
    parent = tmp_path / "work"
    root = parent / "proj"
    write_tree(parent, {"CLAUDE.md": "Parent rules.\n"})
    write_tree(root, {"README.md": "x\n"})
    (root / ".git").mkdir()
    memory_dir = home / ".claude" / "projects" / claude_project_dir_name(root) / "memory"
    write_tree(
        home,
        {
            ".claude/CLAUDE.md": "User rules.\n",
            ".claude/skills/demo/SKILL.md": "---\nname: demo\ndescription: Demo skill\n---\n"
            + "Body text.\n" * 50,
            ".claude/agents/reviewer.md": "---\nname: reviewer\ndescription: Reviews\n---\nBody\n",
            ".codex/AGENTS.md": "Codex user rules.\n",
        },
    )
    memory_dir.mkdir(parents=True)
    (memory_dir / "MEMORY.md").write_text("line\n" * 300, encoding="utf-8")

    report = audit(load(root), home=home)
    files = by_display(report)
    assert (
        files["~/../work/CLAUDE.md"].scope == "parent" if "~/../work/CLAUDE.md" in files else True
    )
    scopes = {f.scope for f in report.files}
    assert {"parent", "home", "memory", "skill", "subagent"} <= scopes
    memory = next(f for f in report.files if f.scope == "memory")
    assert memory.lines == 200
    skill = next(f for f in report.files if f.scope == "skill")
    assert skill.tokens < 10  # only name and description count at start

    project_only = audit(load(root), home=home, include_home=False)
    assert {f.scope for f in project_only.files} <= {"project", "import", "parent", "skill"}
    assert not any(f.scope in ("home", "memory") for f in project_only.files)


def test_term_hits_budget_mcp_and_documents(make_tree: MakeTree, home: Path) -> None:
    root = make_tree(
        {
            "CLAUDE.md": "secretproject details\n" + "word " * 400,
            ".mcp.json": '{"mcpServers": {"github": {}, "files": {}}}',
            "papers/a.pdf": b"%PDF-1.4",
        }
    )
    project = load(root)
    project.config.budget = 100
    terms = parse_terms("secretproject\n", "t")
    report = audit(project, home=home, terms=terms)
    claude = by_display(report)["CLAUDE.md"]
    assert claude.term_hits == 1
    assert any(f.kind == "terms" for f in claude.findings)
    assert any(p == "(budget)" for p, _ in report.all_findings())
    assert report.mcp_servers == {".mcp.json": ["files", "github"]}
    assert report.documents_on_desk == ["papers/a.pdf"]


def test_scan_all_checks_other_files(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({"src/config.py": f"TOKEN = '{fake_github_token()}'\n", "AGENTS.md": "ok\n"})
    report = audit(load(root), home=home, scan_all=True)
    assert report.scanned_all == 1
    assert [(p, f.kind) for p, f in report.project_findings] == [("src/config.py", "secret")]


def test_claude_project_dir_name() -> None:
    assert claude_project_dir_name(Path("/Users/you/my.proj")) == "-Users-you-my-proj"


def test_first_match_for_codex_and_warp(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({"AGENTS.override.md": "o\n", "AGENTS.md": "a\n", "WARP.md": "w\n"})
    files = by_display(audit(load(root), home=home))
    assert "codex" in files["AGENTS.override.md"].agents
    assert "codex" not in files["AGENTS.md"].agents
    assert "warp" in files["WARP.md"].agents and "warp" not in files["AGENTS.md"].agents


def test_parent_agents_md_only_below_home(tmp_path: Path) -> None:
    home = tmp_path / "home"
    root = home / "work" / "proj"
    write_tree(home, {"work/AGENTS.md": "parent rules\n"})
    write_tree(tmp_path, {"AGENTS.md": "above home\n"})
    write_tree(root, {"README.md": "x\n"})
    (root / ".git").mkdir()
    report = audit(load(root), home=home)
    parents = {f.display: f.agents for f in report.files if f.scope == "parent"}
    assert parents == {"~/work/AGENTS.md": ("opencode", "amp")}


def test_home_first_match_falls_back_to_claude_md(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({"README.md": "x\n"})
    write_tree(home, {".claude/CLAUDE.md": "user rules\n"})
    files = by_display(audit(load(root), home=home))
    assert {"claude", "opencode", "kilo"} <= set(files["~/.claude/CLAUDE.md"].agents)
    write_tree(home, {".config/opencode/AGENTS.md": "own\n"})
    files = by_display(audit(load(root), home=home))
    assert "opencode" not in files["~/.claude/CLAUDE.md"].agents


def test_unreadable_and_oversized_files_stay_visible(make_tree: MakeTree, home: Path) -> None:
    root = make_tree(
        {"CLAUDE.md": "@data/big.md\n@data/raw.md\n", "data/raw.md": b"\x00\x01binary"}
    )
    (root / "data/big.md").write_text("x" * 2_100_000, encoding="utf-8")
    report = audit(load(root), home=home)
    files = by_display(report)
    assert files["data/big.md"].tokens == 525_000
    assert [f.kind for f in files["data/big.md"].findings] == ["unreadable"]
    assert [f.kind for f in files["data/raw.md"].findings] == ["unreadable"]
    assert report.always_tokens()["claude"] > 525_000


def test_symlink_loops_and_unknown_users_do_not_crash(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({"CLAUDE.md": "@notes/self.md\n@~nosuchuser12345/x.md\n"})
    (root / "notes").mkdir()
    (root / "notes/self.md").symlink_to(root / "notes/self.md")
    (root / ".claude/rules").mkdir(parents=True)
    (root / ".claude/rules/loop.md").symlink_to(root / ".claude/rules/loop.md")
    (root / ".mcp.json").write_text("[]", encoding="utf-8")
    report = audit(load(root), home=home, scan_all=True)
    kinds = [f.kind for f in by_display(report)["CLAUDE.md"].findings]
    assert kinds.count("import") == 2


def test_symlinked_rule_folders_are_followed(make_tree: MakeTree, home: Path) -> None:
    root = make_tree({"shared-rules/style.md": "Style.\n"})
    (root / ".claude/rules").mkdir(parents=True)
    (root / ".claude/rules/shared").symlink_to(root / "shared-rules", target_is_directory=True)
    assert ".claude/rules/shared/style.md" in by_display(audit(load(root), home=home))


def test_glob_mentions_are_not_imports_and_depth_is_per_agent(
    make_tree: MakeTree, home: Path
) -> None:
    assert find_imports("See @docs/*.md and @notes/[ab].md\n") == []
    chain = {f"l{i}.md": f"@l{i + 1}.md\n" for i in range(1, 6)}
    root = make_tree({"CLAUDE.md": "@l1.md\n", "GEMINI.md": "@l1.md\n", **chain, "l6.md": "end\n"})
    files = by_display(audit(load(root), home=home))
    assert "claude" in files["l4.md"].agents and "claude" not in files["l5.md"].agents
    assert "gemini" in files["l5.md"].agents
