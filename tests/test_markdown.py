import json
import logging
import shutil
import subprocess
from pathlib import Path

import pytest

from pypress.markdown import (
    extract_headings,
    humanize,
    parse_page,
    plain_text,
    slugify,
    split_frontmatter,
)

ROOT = Path(__file__).parent.parent
SLUGS_FILE = ROOT / "tests" / "fixtures" / "slugs.json"
SLUG_JS = ROOT / "pypress" / "static" / "js" / "slug.js"
SLUG_CASES = json.loads(SLUGS_FILE.read_text(encoding="utf-8"))
NODE_CHECK = """
globalThis.window = {};
require(process.argv[1]);
const cases = require(process.argv[2]);
console.log(JSON.stringify(cases.map((c) => window.ppSlug.slugify(c.input))));
"""


@pytest.mark.parametrize("case", SLUG_CASES, ids=lambda case: case["input"])
def test_slugify_matches_shared_fixture(case: dict[str, str]) -> None:
    assert slugify(case["input"]) == case["slug"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_slug_js_matches_shared_fixture() -> None:
    result = subprocess.run(  # noqa: S603
        [
            shutil.which("node") or "node",
            "-e",
            NODE_CHECK,
            str(SLUG_JS),
            str(SLUGS_FILE),
        ],
        capture_output=True,
        check=True,
        text=True,
    )
    assert json.loads(result.stdout) == [case["slug"] for case in SLUG_CASES]


def test_split_frontmatter_returns_meta_and_body() -> None:
    meta, body = split_frontmatter("---\ntitle: Hi\norder: 3\n---\n# Body\n")
    assert meta == {"title": "Hi", "order": 3}
    assert body == "# Body\n"


def test_split_frontmatter_without_frontmatter() -> None:
    assert split_frontmatter("# Just text\n") == ({}, "# Just text\n")


def test_split_frontmatter_empty_block() -> None:
    assert split_frontmatter("---\n---\nbody") == ({}, "body")


def test_split_frontmatter_requires_start_of_file() -> None:
    text = "intro\n---\ntitle: x\n---\n"
    assert split_frontmatter(text) == ({}, text)


def test_split_frontmatter_broken_yaml_warns(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        meta, body = split_frontmatter("---\ntitle: [unclosed\n---\n# T\n")
    assert meta == {}
    assert body == "# T\n"
    assert "invalid frontmatter" in caplog.text


def test_split_frontmatter_non_mapping_yaml() -> None:
    assert split_frontmatter("---\n- a\n- b\n---\nx") == ({}, "x")


def test_extract_headings_levels_two_and_three_only() -> None:
    body = "# Title\n## Alpha\n### Beta\n#### Gamma\n"
    headings = extract_headings(body)
    assert [(h.level, h.text, h.id) for h in headings] == [
        (2, "Alpha", "alpha"),
        (3, "Beta", "beta"),
    ]


def test_extract_headings_skips_fenced_code() -> None:
    body = (
        "```bash\n# comment\n## also comment\n```\n"
        "~~~~\n## tilde\n~~~\nstill code\n~~~~\n"
        "## Real\n"
    )
    assert [h.text for h in extract_headings(body)] == ["Real"]


def test_extract_headings_deduplicates_ids_across_levels() -> None:
    body = "# Setup\n## Setup\n## Setup\n### Setup-1\n"
    assert [h.id for h in extract_headings(body)] == ["setup-1", "setup-2", "setup-1-1"]


def test_extract_headings_strips_closing_hashes_and_markup() -> None:
    body = "## The `Session` class ##\n##  Spaced  \n"
    headings = extract_headings(body)
    assert headings[0].text == "The Session class"
    assert headings[0].id == "the-session-class"
    assert headings[1].text == "Spaced"


def test_extract_headings_ignores_non_headings() -> None:
    body = "#hashtag\n    ## indented code\n####### seven\n"
    assert extract_headings(body) == ()


def test_parse_page_prefers_frontmatter_title() -> None:
    parsed = parse_page("---\ntitle: Meta\norder: 7\n---\n# Heading\n## Sub\n")
    assert parsed.title == "Meta"
    assert parsed.h1 == "Heading"
    assert parsed.order == 7
    assert [h.id for h in parsed.headings] == ["sub"]


def test_parse_page_falls_back_to_h1() -> None:
    parsed = parse_page("Intro\n\n# The *Title*\n")
    assert parsed.title == "The Title"
    assert parsed.order is None


def test_parse_page_without_title() -> None:
    parsed = parse_page("Just text.\n")
    assert parsed.title is None
    assert parsed.h1 is None


@pytest.mark.parametrize("order", ["'5'", "true", "1.5"])
def test_parse_page_ignores_non_integer_order(order: str) -> None:
    assert parse_page(f"---\norder: {order}\n---\n").order is None


def test_parse_page_ignores_blank_title() -> None:
    assert parse_page("---\ntitle: '  '\n---\n# H\n").title == "H"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("query-builder", "Query Builder"),
        ("ogm", "OGM"),
        ("api", "API"),
        ("cli_reference", "Cli Reference"),
        ("installation", "Installation"),
        ("v2", "V2"),
    ],
)
def test_humanize(name: str, expected: str) -> None:
    assert humanize(name) == expected


def test_plain_text_keeps_code_span_content() -> None:
    assert plain_text("Call `*args` and <b>bold</b>") == "Call *args and bold"
