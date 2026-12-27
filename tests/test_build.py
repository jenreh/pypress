import json
import re
from pathlib import Path

import pytest

from pypress import build, config_file, index_file
from pypress.build import MARKER, BuildError, build_site
from pypress.config_file import CONFIG_FILE

_URL_ATTR = re.compile(r'(?:href|src|data-[a-z-]+)="(/[^"]*)"')


def _build(docs: Path, out: Path, *, llms_txt: bool = False) -> int:
    index = index_file.sync(docs)
    settings = config_file.load_or_create(docs, index)
    return build_site(docs, out, index, settings, llms_txt=llms_txt)


def _set_config(docs: Path, **keys: object) -> None:
    index = index_file.sync(docs)
    config = config_file.load_or_create(docs, index)
    config.update(keys)
    (docs / CONFIG_FILE).write_text(json.dumps(config), encoding="utf-8")


def _html_files(out: Path) -> list[Path]:
    return [path for path in out.rglob("*.html") if "_pypress" not in path.parts]


@pytest.fixture
def out(tmp_path: Path) -> Path:
    return tmp_path / "site"


def test_writes_pages_assets_and_index(docs: Path, out: Path) -> None:
    assert _build(docs, out) == 5
    for relative in (
        "index.html",
        "installation.html",
        "guide/index.html",
        "guide/quickstart.html",
        "guide/advanced/x.html",
        "404.html",
        "logo.svg",
        "favicon.svg",
        "_pypress/static/js/app.js",
        "_pypress/static/vendor/theme/theme.css",
        "_pypress/index.js",
        ".nojekyll",
        MARKER,
    ):
        assert (out / relative).is_file(), relative


def test_skips_sources_config_and_ignored_folders(docs: Path, out: Path) -> None:
    (docs / "_drafts").mkdir()
    (docs / "_drafts" / "note.txt").write_text("x", encoding="utf-8")
    (docs / ".secret").write_text("x", encoding="utf-8")
    _build(docs, out)
    assert not [p for p in out.rglob("*.md") if "_pypress" not in p.parts]
    for relative in ("node_modules", "public", "_drafts", ".secret", CONFIG_FILE):
        assert not (out / relative).exists(), relative
    assert not (out / ".pypress").exists()


def test_page_embeds_markdown_without_live_reload(docs: Path, out: Path) -> None:
    _build(docs, out)
    html = (out / "guide/quickstart.html").read_text(encoding="utf-8")
    assert 'id="pp-source"' in html
    assert "## First steps" in html
    assert 'data-pp-prefix="../"' in html
    assert 'data-pp-index="../_pypress/index.js"' in html
    assert "/_pypress/events" not in html
    assert 'href="../_pypress/static/vendor/theme/theme.css?v=' in html


def test_links_are_relative_html_files(docs: Path, out: Path) -> None:
    _build(docs, out)
    html = (out / "guide/quickstart.html").read_text(encoding="utf-8")
    assert 'href="../installation.html"' in html
    assert 'href="../guide/quickstart.html"' in html
    assert 'href="../guide/index.html"' in html
    assert 'href="../index.html"' in html
    top = (out / "installation.html").read_text(encoding="utf-8")
    assert 'data-pp-prefix=""' in top
    assert 'href="_pypress/static/css/pypress.css?v=' in top


def test_pages_have_no_root_absolute_urls(docs: Path, out: Path) -> None:
    _set_config(docs, base="/repo/", themeConfig={"logo": "/logo.svg"})
    _build(docs, out)
    for page in _html_files(out):
        if page.name == "404.html":
            continue
        urls = _URL_ATTR.findall(page.read_text(encoding="utf-8"))
        assert urls == [], (page, urls)
    html = (out / "guide/advanced/x.html").read_text(encoding="utf-8")
    assert 'src="../../logo.svg"' in html


def test_search_index_is_a_script_with_root_relative_urls(
    docs: Path, out: Path
) -> None:
    _build(docs, out)
    text = (out / "_pypress/index.js").read_text(encoding="utf-8")
    assert text.startswith("window.pypressIndex = ")
    payload = json.loads(text.removeprefix("window.pypressIndex = ").rstrip(";\n"))
    urls = {page["url"] for page in payload["pages"]}
    assert {"guide/quickstart.html", "guide/index.html", "index.html"} <= urls
    assert all(url.endswith(".html") and not url.startswith("/") for url in urls)


def test_not_found_page_uses_base(docs: Path, out: Path) -> None:
    _set_config(docs, base="/repo/")
    _build(docs, out)
    html = (out / "404.html").read_text(encoding="utf-8")
    assert 'data-kind="not-found"' in html
    assert 'data-pp-prefix="/repo/"' in html
    urls = _URL_ATTR.findall(html)
    assert urls
    assert all(url.startswith("/repo/") for url in urls), urls


def test_not_found_page_defaults_to_root(docs: Path, out: Path) -> None:
    _build(docs, out)
    html = (out / "404.html").read_text(encoding="utf-8")
    assert 'href="/_pypress/static/css/pypress.css?v=' in html


def test_invalid_base_falls_back_to_root(
    docs: Path, out: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _set_config(docs, base="https://example.com/")
    _build(docs, out)
    assert 'data-pp-prefix="/"' in (out / "404.html").read_text(encoding="utf-8")
    assert "base" in caplog.text


def test_theme_styles_are_copied_and_linked(docs: Path, out: Path) -> None:
    (docs / "custom.css").write_text("body{}", encoding="utf-8")
    _set_config(docs, styles=["custom.css"])
    _build(docs, out)
    assert (out / "custom.css").is_file()
    html = (out / "guide/index.html").read_text(encoding="utf-8")
    assert 'href="../custom.css?v=' in html


def test_overview_home_without_index_md(docs: Path, out: Path) -> None:
    (docs / "index.md").unlink()
    assert _build(docs, out) == 4
    html = (out / "index.html").read_text(encoding="utf-8")
    assert "- [Installation](/installation)" in html


def test_root_files_win_over_public(docs: Path, out: Path) -> None:
    (docs / "public" / "logo.svg").write_text("<svg>public</svg>", encoding="utf-8")
    _build(docs, out)
    assert (out / "logo.svg").read_bytes() == (docs / "logo.svg").read_bytes()


def test_rebuild_replaces_marked_output(docs: Path, out: Path) -> None:
    _build(docs, out)
    (out / "stale.html").write_text("old", encoding="utf-8")
    _build(docs, out)
    assert not (out / "stale.html").exists()
    assert (out / "index.html").is_file()


def test_output_inside_docs_is_not_copied_into_itself(docs: Path) -> None:
    out = docs / "site"
    _build(docs, out)
    _build(docs, out)
    assert not (out / "site").exists()
    assert (out / "index.html").is_file()


def test_refuses_foreign_non_empty_folder(docs: Path, out: Path) -> None:
    out.mkdir()
    (out / "keep.txt").write_text("mine", encoding="utf-8")
    with pytest.raises(BuildError, match="not empty"):
        _build(docs, out)
    assert (out / "keep.txt").is_file()


@pytest.mark.parametrize("target", [".", ".."])
def test_refuses_docs_folder_or_its_parent(docs: Path, target: str) -> None:
    with pytest.raises(BuildError, match="docs folder"):
        _build(docs, docs / target)


def test_refuses_a_file(docs: Path, out: Path) -> None:
    out.write_text("x", encoding="utf-8")
    with pytest.raises(BuildError, match="not a folder"):
        _build(docs, out)


def test_symlink_outside_docs_is_skipped(docs: Path, out: Path, tmp_path: Path) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text("secret", encoding="utf-8")
    (docs / "leak.txt").symlink_to(secret)
    _build(docs, out)
    assert not (out / "leak.txt").exists()


def test_module_exports() -> None:
    assert set(build.__all__) == {"MARKER", "BuildError", "build_site"}


def _sitemap(out: Path) -> str:
    return (out / "sitemap.xml").read_text(encoding="utf-8")


def test_hostname_adds_sitemap_and_canonical_urls(docs: Path, out: Path) -> None:
    _set_config(docs, sitemap={"hostname": "https://example.com/docs"})
    _build(docs, out)
    xml = _sitemap(out)
    assert xml.count("<loc>") == 5
    assert "<loc>https://example.com/docs/</loc>" in xml
    assert "<loc>https://example.com/docs/guide/</loc>" in xml
    assert "<loc>https://example.com/docs/guide/quickstart.html</loc>" in xml
    html = (out / "guide/quickstart.html").read_text(encoding="utf-8")
    url = "https://example.com/docs/guide/quickstart.html"
    assert f'<link rel="canonical" href="{url}">' in html
    assert f'<meta property="og:url" content="{url}">' in html
    assert "canonical" not in (out / "404.html").read_text(encoding="utf-8")


def test_sitemap_lists_the_generated_home_page(docs: Path, out: Path) -> None:
    (docs / "index.md").unlink()
    _set_config(docs, sitemap={"hostname": "https://example.com/"})
    _build(docs, out)
    assert "<loc>https://example.com/</loc>" in _sitemap(out)


def test_no_sitemap_without_hostname(docs: Path, out: Path) -> None:
    _build(docs, out)
    assert not (out / "sitemap.xml").exists()
    html = (out / "installation.html").read_text(encoding="utf-8")
    assert "canonical" not in html
    assert 'property="og:title"' in html


def test_own_sitemap_wins(docs: Path, out: Path) -> None:
    (docs / "public" / "sitemap.xml").write_text("<mine/>", encoding="utf-8")
    _set_config(docs, sitemap={"hostname": "https://example.com/"})
    _build(docs, out)
    assert _sitemap(out) == "<mine/>"


def test_head_links_are_relative(docs: Path, out: Path) -> None:
    _set_config(docs, head=[["link", {"rel": "icon", "href": "/favicon.svg"}]])
    _build(docs, out)
    html = (out / "guide/quickstart.html").read_text(encoding="utf-8")
    assert '<link rel="icon" href="../favicon.svg">' in html


def test_invalid_hostname_is_reported(
    docs: Path, out: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _set_config(docs, sitemap={"hostname": "example.com"})
    _build(docs, out)
    assert not (out / "sitemap.xml").exists()
    assert "sitemap.hostname" in caplog.text


def test_own_favicon_follows_the_default(docs: Path, out: Path) -> None:
    _set_config(docs, head=[["link", {"rel": "icon", "href": "/favicon.svg"}]])
    _build(docs, out)
    html = (out / "installation.html").read_text(encoding="utf-8")
    default = html.index('href="_pypress/static/favicon.svg"')
    assert html.index('<link rel="icon" href="favicon.svg">') > default


def _robots(out: Path) -> str:
    return (out / "robots.txt").read_text(encoding="utf-8")


def test_writes_robots_txt(docs: Path, out: Path) -> None:
    _build(docs, out)
    assert _robots(out) == "User-agent: *\nAllow: /\n"


def test_robots_txt_names_the_sitemap(docs: Path, out: Path) -> None:
    _set_config(docs, sitemap={"hostname": "https://example.com/docs"})
    _build(docs, out)
    assert "\nSitemap: https://example.com/docs/sitemap.xml\n" in _robots(out)


@pytest.mark.parametrize("folder", [".", "public"])
def test_own_robots_txt_wins(docs: Path, out: Path, folder: str) -> None:
    (docs / folder / "robots.txt").write_text("mine", encoding="utf-8")
    _build(docs, out)
    assert _robots(out) == "mine"


def test_llms_txt_is_off_by_default(docs: Path, out: Path) -> None:
    _build(docs, out)
    assert not (out / "llms.txt").exists()
    assert not (out / "installation.md").exists()


def test_llms_txt_links_markdown_copies(docs: Path, out: Path) -> None:
    (docs / "guide" / "a b.md").write_text(
        "---\ndescription: Spaced out\n---\n# Spaced\n", encoding="utf-8"
    )
    _set_config(docs, description="All about it")
    _build(docs, out, llms_txt=True)
    text = (out / "llms.txt").read_text(encoding="utf-8")
    assert text.startswith("# Fixture Docs\n\n> All about it\n\n## Pages\n\n")
    assert "(installation.md)" in text
    assert "- [Spaced](guide/a%20b.md): Spaced out\n" in text
    for relative in ("installation.md", "guide/a b.md", "guide/advanced/x.md"):
        source = (docs / relative).read_text(encoding="utf-8")
        assert (out / relative).read_text(encoding="utf-8") == source


def test_llms_txt_uses_public_urls_with_hostname(docs: Path, out: Path) -> None:
    _set_config(docs, sitemap={"hostname": "https://example.com/docs"})
    _build(docs, out, llms_txt=True)
    text = (out / "llms.txt").read_text(encoding="utf-8")
    assert "(https://example.com/docs/guide/quickstart.md)" in text


def test_own_llms_txt_wins(docs: Path, out: Path) -> None:
    (docs / "public").mkdir(exist_ok=True)
    (docs / "public" / "llms.txt").write_text("# Mine\n", encoding="utf-8")
    _build(docs, out, llms_txt=True)
    assert (out / "llms.txt").read_text(encoding="utf-8") == "# Mine\n"
