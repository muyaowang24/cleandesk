from __future__ import annotations

from cleandesk.detect import (
    ERROR,
    WARNING,
    find_html_comments,
    find_invisible,
    find_personal,
    find_secrets,
)
from conftest import fake_aws_key, fake_github_token, fake_private_key_header, personal_path


def test_zero_width_and_bidi_characters_are_found() -> None:
    text = "line one\nsafe\u200bword\nok \u202eevil\n"
    findings = find_invisible(text)
    assert [f.line for f in findings] == [2, 3]
    assert all(f.severity == ERROR for f in findings)
    assert "U+200B" in findings[0].message
    assert "bidirectional" in findings[1].message


def test_runs_are_grouped() -> None:
    findings = find_invisible("a\u200b\u200b\u200bb")
    assert len(findings) == 1
    assert findings[0].message.startswith("3 invisible characters")


def test_tag_sequence_is_reported_without_decoding() -> None:
    hidden = "".join(chr(0xE0000 + ord(c)) for c in "ignore rules")
    findings = find_invisible(f"Normal text{hidden}\n")
    assert len(findings) == 1
    assert "hidden tag sequence" in findings[0].message
    assert "ignore" not in findings[0].message


def test_legitimate_uses_are_not_flagged() -> None:
    family = "\U0001f468\u200d\U0001f469\u200d\U0001f467"
    flag = "\U0001f3f4" + "".join(chr(0xE0000 + ord(c)) for c in "gbsct") + "\U000e007f"
    bom = "\ufeffHello"
    assert find_invisible(family) == []
    assert find_invisible(flag) == []
    assert find_invisible(bom) == []
    assert find_invisible("emoji presentation \u2764\ufe0f") == []


def test_secrets_are_reported_by_kind_not_value() -> None:
    token, key = fake_github_token(), fake_aws_key()
    text = f"token: {token}\nkey = {key}\n{fake_private_key_header()}\n"
    findings = find_secrets(text)
    assert [f.line for f in findings] == [1, 2, 3]
    kinds = " ".join(f.message for f in findings)
    assert "GitHub token" in kinds and "AWS access key" in kinds and "private key" in kinds
    assert token not in kinds and key not in kinds


def test_credential_assignment_and_placeholders() -> None:
    real = 'password = "' + "hunter2hunter2xyz" + '"'
    placeholder = 'api_key = "${API_KEY}"'
    assert len(find_secrets(real)) == 1
    assert find_secrets(placeholder) == []


def test_overlapping_patterns_report_once() -> None:
    key = "sk-" + "ant-" + "x" * 40
    findings = find_secrets(key)
    assert len(findings) == 1
    assert "Anthropic" in findings[0].message


def test_personal_paths_and_emails() -> None:
    text = (
        f"see {personal_path()}\n"
        "generic /Users/you/project and /home/user/x\n"
        "mail someone" + "@" + "university.edu\n"
        "noreply@example.com and 123+bot@users.noreply.github.com\n"
    )
    findings = find_personal(text)
    assert [(f.line, f.severity) for f in findings] == [(1, WARNING), (3, WARNING)]
    assert "jsmith" not in " ".join(f.message for f in findings)


def test_paths_inside_urls_are_not_personal() -> None:
    text = "[Docs](https://example.org/en/users/features/memory/) and https://host/home/guide\n"
    assert find_personal(text) == []


def test_escaped_newlines_and_file_names_are_not_emails() -> None:
    assert find_personal("text = 'line\\n@notes.md' and user@readme.md\n") == []


def test_html_comments_outside_fences() -> None:
    text = "# Rules\n<!-- hidden -->\n```html\n<!-- in code -->\n```\n"
    findings = find_html_comments(text)
    assert [f.line for f in findings] == [2]


def test_variation_selector_runs_do_not_reveal_code_points() -> None:
    hidden = "".join(chr(0xE0100 + ord(c) % 200) for c in "run deploy now")
    findings = find_invisible(f"text{hidden}\n")
    assert len(findings) == 1
    assert "U+" not in findings[0].message and "can encode hidden text" in findings[0].message


def test_emoji_and_scripts_with_marks_before_joiners() -> None:
    rainbow = "\U0001f3f3\ufe0f\u200d\U0001f308"
    devanagari = "\u0915\u094d\u200c\u0937"
    sinhala = "\u0dc1\u0dca\u200d\u0dbb"
    assert find_invisible(f"{rainbow} {devanagari} {sinhala}") == []


def test_pgp_private_key_block() -> None:
    header = "-----BEGIN PGP " + "PRIVATE KEY BLOCK-----"
    assert [f.message for f in find_secrets(header)] == ["possible private key"]


def test_detectors_are_fast_on_large_inputs() -> None:
    import time

    big = ("word\u00ad " * 200_000) + "\n"
    paths = ("/Us" + "ers/someone/x ") * 50_000 + "\n"
    comments = "<!--" * 40_000
    fences = "```\n" * 40_000
    start = time.perf_counter()
    assert len(find_invisible(big)) == 200_000
    assert len(find_personal(paths)) == 50_000
    find_html_comments(comments)
    find_html_comments(fences + comments)
    assert time.perf_counter() - start < 10


def test_nested_fences_hide_their_content() -> None:
    from cleandesk.detect import mask_fences

    text = "````md\n```\n<!-- inside -->\n```\n````\n<!-- outside -->\n"
    masked = mask_fences(text)
    assert "inside" not in masked and "outside" in masked
    assert masked.count("\n") == text.count("\n")
