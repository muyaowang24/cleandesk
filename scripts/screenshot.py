"""Regenerate docs/assets/audit.svg: run `cleandesk audit` on a demo project and draw the output.

Usage: python scripts/screenshot.py

The demo project and a fake home directory are built in a temporary directory. Strings that look
like credentials or personal paths are assembled at run time, so none appears in this repository.
"""

from __future__ import annotations

import html
import io
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "audit.svg"

FILLER = (
    "Prefer small functions with clear names. Every handler validates its input, logs a request id "
    "and returns typed errors. Database access goes through the repository layer; never call the "
    "driver from a handler. Integration tests use the docker compose setup in the dev folder. "
)


def write(base: Path, files: dict[str, str | bytes]) -> None:
    for rel, content in files.items():
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")


def build_demo(tmp: Path) -> tuple[Path, Path]:
    home = tmp / "home"
    project = home / "work" / "acme-api"
    token = "gh" + "p_" + "Zx9" * 12
    write(
        home,
        {
            ".claude/CLAUDE.md": "Answer briefly. Use British spelling.\n",
            ".claude/skills/changelog/SKILL.md": "---\nname: changelog\ndescription: Update the "
            "changelog from merged pull requests.\n---\n" + FILLER * 6,
            ".claude/skills/release/SKILL.md": "---\nname: release\ndescription: Tag and publish "
            "a release after checks pass.\n---\n" + FILLER * 9,
            "work/CLAUDE.md": "# Notes for every project in ~/work\n" + FILLER * 14,
        },
    )
    write(
        project,
        {
            "CLAUDE.md": "# Acme API\nArchitecture: @docs/architecture.md\n"
            f"Staging deploy token: {token}\nProject Falcon launches in March.\n" + FILLER * 3,
            "docs/architecture.md": "# Architecture\n" + FILLER * 40,
            "AGENTS.md": "# Shared rules\nRun make test before every commit.\u200b\n"
            "Data lives in /Us" + "ers/dana/acme-data.\n" + FILLER * 4,
            ".cursor/rules/style.mdc": "---\nalwaysApply: true\n---\n" + FILLER * 2,
            ".github/copilot-instructions.md": FILLER * 2,
            ".mcp.json": '{"mcpServers": {"github": {}, "postgres": {}, "browser": {}}}',
            "papers/vendor-whitepaper.pdf": b"%PDF-1.4",
            "papers/benchmark-2025.pdf": b"%PDF-1.4",
            "restricted/terms.txt": "project falcon\n",
        },
    )
    (project / ".git").mkdir()
    return project, home


ANSI = re.compile(r"\x1b\[([0-9;]*)m")
COLORS = {"31": "#ff7b72", "32": "#3fb950", "33": "#d29922", "36": "#39c5cf"}


def to_svg(text: str, title: str) -> str:
    lines = text.rstrip("\n").split("\n")
    char_w, line_h, pad = 8.4, 19, 18
    width = int(max(len(ANSI.sub("", line)) for line in lines) * char_w + 2 * pad)
    height = int(len(lines) * line_h + 2 * pad + 34)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{html.escape(title)}">',
        "<style>text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;"
        "font-size:14px;fill:#e6edf3;white-space:pre}.b{font-weight:700}.d{fill:#8b949e}</style>",
        f'<rect width="{width}" height="{height}" rx="10" fill="#0d1117"/>',
        '<circle cx="20" cy="18" r="6" fill="#ff5f57"/><circle cx="40" cy="18" r="6" '
        'fill="#febc2e"/><circle cx="60" cy="18" r="6" fill="#28c840"/>',
    ]
    y = 34 + pad
    for line in lines:
        spans: list[str] = []
        bold = dim = False
        color: str | None = None
        pos = 0
        for match in [*ANSI.finditer(line), None]:
            end = match.start() if match else len(line)
            chunk = line[pos:end]
            if chunk:
                classes = " ".join(c for c, on in (("b", bold), ("d", dim)) if on)
                attrs = f' class="{classes}"' if classes else ""
                if color:
                    attrs += f' style="fill:{color}"'
                spans.append(f"<tspan{attrs}>{html.escape(chunk)}</tspan>")
            if match is None:
                break
            for code in (match.group(1) or "0").split(";"):
                if code == "0":
                    bold = dim = False
                    color = None
                elif code == "1":
                    bold = True
                elif code == "2":
                    dim = True
                elif code in COLORS:
                    color = COLORS[code]
            pos = match.end()
        out.append(f'<text x="{pad}" y="{y}" xml:space="preserve">{"".join(spans)}</text>')
        y += line_h
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main() -> int:
    sys.path.insert(0, str(ROOT / "src"))
    from cleandesk.cli import main as cli_main

    with tempfile.TemporaryDirectory() as tmp:
        project, home = build_demo(Path(tmp).resolve())
        os.environ.update({"HOME": str(home), "USERPROFILE": str(home), "FORCE_COLOR": "1"})
        os.environ.pop("NO_COLOR", None)
        os.chdir(project)
        buf = io.StringIO()
        cli_main(["audit"], out=buf)
        text = buf.getvalue().replace(str(project), "~/work/acme-api")
    prompt = "\x1b[32m$\x1b[0m cleandesk audit\n"
    OUT.write_text(to_svg(prompt + text, "cleandesk audit output"), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
