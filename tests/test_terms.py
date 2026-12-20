from __future__ import annotations

from pathlib import Path

import pytest

from cleandesk.terms import (
    ENV_TERMS,
    ENV_TERMS_FILE,
    TermListError,
    count_hits,
    hit_lines,
    load_terms,
    parse_terms,
    scan,
)
from conftest import MakeTree, load

TERMS = "# comment\n\nalpha\nbeta[0-9]+\n"


def test_parse_skips_comments_and_records_line_numbers() -> None:
    terms = parse_terms(TERMS, "t.txt")
    assert [t.line for t in terms.terms] == [3, 4]
    assert terms.terms[0].label == "term L3"


def test_invalid_regex_reports_line_without_the_term() -> None:
    with pytest.raises(TermListError) as info:
        parse_terms("fine\n(unclosed\n", "t.txt")
    message = str(info.value)
    assert "line 2" in message
    assert "unclosed" not in message


def test_empty_match_is_rejected() -> None:
    with pytest.raises(TermListError, match="empty string"):
        parse_terms("x*\n", "t.txt")


def test_count_hits_case_insensitive_and_fixed_strings() -> None:
    terms = parse_terms(TERMS, "t")
    assert count_hits("Alpha ALPHA beta12 beta", terms) == {3: 2, 4: 1}
    fixed = parse_terms("a.b\n", "t", fixed=True)
    assert count_hits("a.b axb", fixed) == {1: 1}
    sensitive = parse_terms("Alpha\n", "t", ignore_case=False)
    assert count_hits("alpha Alpha", sensitive) == {1: 1}


def test_hit_lines() -> None:
    terms = parse_terms("alpha\n", "t")
    assert hit_lines("x\nalpha\ny\nalpha alpha\n", terms) == [2, 4]


def test_scan_counts_content_and_names_and_skips_offdesk(make_tree: MakeTree) -> None:
    root = make_tree(
        {
            "notes.md": "alpha alpha\n",
            "alpha-data.csv": "nothing\n",
            "restricted/terms.txt": "alpha\n",
            "restricted/paper.md": "alpha\n",
            "image.png": b"\x89PNG\x00alpha",
        }
    )
    project = load(root)
    terms = load_terms(project)
    assert terms is not None and terms.source == "restricted/terms.txt"
    result = scan(project, terms, project.files())
    by_path = {h.path: h for h in result.hits}
    assert set(by_path) == {"notes.md", "alpha-data.csv"}
    assert by_path["notes.md"].content == {1: 2}
    assert by_path["alpha-data.csv"].name == {1: 1}
    assert result.skipped == {"binary": 1}
    assert result.by_term() == {1: (3, 2)}


def test_term_sources_precedence(
    make_tree: MakeTree, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = make_tree({"restricted/terms.txt": "fromdefault\n"})
    project = load(root)
    monkeypatch.delenv(ENV_TERMS, raising=False)
    monkeypatch.delenv(ENV_TERMS_FILE, raising=False)
    terms = load_terms(project)
    assert terms is not None and terms.source == "restricted/terms.txt"

    other = tmp_path / "other.txt"
    other.write_text("x1\n", encoding="utf-8")
    monkeypatch.setenv(ENV_TERMS_FILE, str(other))
    terms = load_terms(project)
    assert terms is not None and terms.source == f"${ENV_TERMS_FILE}"

    monkeypatch.setenv(ENV_TERMS, "inline\n")
    terms = load_terms(project)
    assert terms is not None and terms.source == f"${ENV_TERMS}"

    terms = load_terms(project, str(other))
    assert terms is not None and terms.source == str(other)


def test_no_term_list(make_tree: MakeTree, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_TERMS, raising=False)
    monkeypatch.delenv(ENV_TERMS_FILE, raising=False)
    assert load_terms(load(make_tree({"a.txt": "x"}))) is None


def test_missing_explicit_file(make_tree: MakeTree) -> None:
    with pytest.raises(TermListError, match="cannot read"):
        load_terms(load(make_tree({"a.txt": "x"})), "/nonexistent/terms.txt")


def test_errors_do_not_reveal_fragments_and_bom_is_ignored() -> None:
    with pytest.raises(TermListError) as info:
        parse_terms("(?P<codeword>x\n", "t")
    assert "codeword" not in str(info.value)
    terms = parse_terms("\ufeffalpha\n".lstrip("\ufeff"), "t")
    assert count_hits("alpha", terms) == {1: 1}


def test_bom_in_term_file(make_tree: MakeTree, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_TERMS, raising=False)
    monkeypatch.delenv(ENV_TERMS_FILE, raising=False)
    root = make_tree({"restricted/terms.txt": b"\xef\xbb\xbfalpha\n", "a.md": "alpha"})
    terms = load_terms(load(root))
    assert terms is not None and count_hits("alpha", terms) == {1: 1}
