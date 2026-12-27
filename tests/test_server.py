import asyncio
import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from pypress import __version__, render, server
from pypress.config_file import CONFIG_FILE, load_or_create
from pypress.index_file import INDEX_FILE, sync
from pypress.server import (
    Broadcaster,
    _event_stream,
    _Site,
    create_app,
    embed_source,
)


@pytest.fixture
def client(docs: Path) -> Iterator[TestClient]:
    with TestClient(create_app(docs, watch=False), follow_redirects=False) as client:
        yield client


def _source(html: str) -> str:
    start = html.index('<script type="text/markdown" id="pp-source">')
    start = html.index(">", start) + 1
    return html[start : html.index("</script>", start)]


def _shell(html: str) -> str:
    start = html.index('<script type="text/markdown" id="pp-source">')
    return html[:start] + html[html.index("</script>", start) :]


def test_home_page_embeds_raw_markdown(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert _source(response.text).startswith("---\ntitle: Fixture Home")
    assert "<title>Fixture Home | Fixture Docs</title>" in response.text


def test_frontmatter_does_not_leak_into_shell(client: TestClient) -> None:
    shell = _shell(client.get("/").text)
    assert "description:" not in shell
    body = shell.partition("<body")[2]
    assert body
    assert "A tiny site used by the pypress tests" not in body


def test_page_has_nav_and_sidebar(client: TestClient) -> None:
    html = client.get("/guide/quickstart").text
    assert 'VPNavMenuLink VPNavBarMenuLink active" href="/guide/"' in html
    assert 'href="/guide/quickstart" aria-current="page"' in html
    assert "VPSidebarItem level-1 is-link is-active has-active" in html
    assert ">Advanced</bdi>" in html
    assert "pager-link prev" not in html
    assert 'class="VPLink link pager-link next" href="/guide/"' in html
    assert 'data-page-path="guide/quickstart.md"' in html
    assert 'data-page-dir="guide"' in html


def test_nested_page(client: TestClient) -> None:
    assert client.get("/guide/advanced/x").status_code == 200


def test_404_does_not_reflect_the_url(client: TestClient) -> None:
    response = client.get("/%0A%0A%3Cimg%20src=x%20onerror=alert(1)%3E")
    assert response.status_code == 404
    assert "onerror" not in response.text


def test_unknown_url_is_404_in_layout(client: TestClient) -> None:
    response = client.get("/does/not/exist")
    assert response.status_code == 404
    assert 'class="VPNav"' in response.text
    assert "PAGE NOT FOUND" in response.text
    assert "<title>404 | Fixture Docs</title>" in response.text


@pytest.mark.parametrize(
    ("url", "location"),
    [
        ("/installation.md", "/installation"),
        ("/guide/quickstart.md", "/guide/quickstart"),
        ("/guide", "/guide/"),
        ("/guide/index.md", "/guide/"),
    ],
)
def test_redirects(client: TestClient, url: str, location: str) -> None:
    response = client.get(url)
    assert response.status_code == 307
    assert response.headers["location"] == location


def test_docs_assets_are_served(client: TestClient) -> None:
    response = client.get("/logo.svg")
    assert response.status_code == 200
    assert response.text.startswith("<svg")


def test_public_folder_fallback(client: TestClient) -> None:
    response = client.get("/favicon.svg")
    assert response.status_code == 200
    assert "circle" in response.text


@pytest.mark.parametrize(
    "url",
    ["/node_modules/pkg/readme.md", "/.pypress.tmp", "/_pypress/missing", "/notes.md"],
)
def test_hidden_or_markdown_files_not_served(client: TestClient, url: str) -> None:
    assert client.get(url).status_code == 404


@pytest.mark.parametrize(
    "url",
    [
        "/../../etc/passwd",
        "/%2e%2e/%2e%2e/etc/passwd",
        "/..%2f..%2fetc%2fpasswd",
        "/guide/..%2F..%2F..%2Fpyproject.toml",
        "/%2E%2E/docs/index.md",
    ],
)
def test_path_traversal_returns_404(client: TestClient, url: str) -> None:
    assert client.get(url).status_code == 404


def test_packaged_static_assets(client: TestClient) -> None:
    response = client.get("/_pypress/static/js/app.js")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"
    assert "etag" in response.headers
    assert client.get(
        "/_pypress/static/vendor/markdown-it/markdown-it.min.js"
    ).is_success
    assert client.get("/_pypress/static/nope.js").status_code == 404


def test_index_json(client: TestClient) -> None:
    data = client.get("/_pypress/index.json").json()
    assert data["title"] == "Fixture Docs"
    urls = [page["url"] for page in data["pages"]]
    assert urls == [
        "/",
        "/guide/quickstart",
        "/guide/",
        "/guide/advanced/x",
        "/installation",
    ]


def test_lifespan_syncs_index_file(client: TestClient, docs: Path) -> None:
    assert (docs / INDEX_FILE).is_file()
    assert json.loads((docs / CONFIG_FILE).read_text())["title"] == "Fixture Docs"


def test_home_overview_without_index_md(docs: Path) -> None:
    (docs / "index.md").unlink()
    with TestClient(create_app(docs, watch=False)) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "- [Guide / Quickstart](/guide/quickstart)" in _source(response.text)


def test_page_deleted_after_indexing_is_404(client: TestClient, docs: Path) -> None:
    (docs / "installation.md").unlink()
    assert client.get("/installation").status_code == 404


def test_watch_task_starts_and_stops(docs: Path) -> None:
    with TestClient(create_app(docs, watch=True)) as client:
        assert client.get("/").status_code == 200


def test_watcher_failure_is_logged(
    docs: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def failing_watch(*_args: object) -> None:
        raise PermissionError("no access")

    monkeypatch.setattr(server.watcher, "watch", failing_watch)
    with caplog.at_level(logging.ERROR), TestClient(create_app(docs)) as client:
        assert client.get("/").status_code == 200
    assert "File watcher stopped" in caplog.text
    assert "no access" in caplog.text


def test_embed_source_escapes_script_and_comments() -> None:
    text = "a </script> b </SCRIPT x <!-- c -->"
    embedded = embed_source(text)
    assert "</script" not in embedded.lower()
    assert "<!--" not in embedded
    assert embedded == "a <\\/script> b <\\/SCRIPT x <\\!-- c -->"


def test_script_close_in_markdown_stays_inside_source(
    client: TestClient, docs: Path
) -> None:
    (docs / "installation.md").write_text("</script><b>x</b>\n", encoding="utf-8")
    html = client.get("/installation").text
    assert _source(html) == "<\\/script><b>x</b>\n"


async def test_broadcaster_fan_out_and_close() -> None:
    broadcaster = Broadcaster()
    first, second = broadcaster.subscribe(), broadcaster.subscribe()
    pending = [
        asyncio.ensure_future(anext(first)),
        asyncio.ensure_future(anext(second)),
    ]
    await asyncio.sleep(0)
    broadcaster.publish({"type": "reload"})
    assert [await p for p in pending] == [{"type": "reload"}, {"type": "reload"}]
    closing = asyncio.ensure_future(anext(first))
    await asyncio.sleep(0)
    broadcaster.close()
    with pytest.raises(StopAsyncIteration):
        await closing


async def test_event_stream_says_hello_then_forwards() -> None:
    broadcaster = Broadcaster()
    stream = _event_stream(broadcaster)
    assert json.loads((await anext(stream))["data"]) == {"type": "hello"}
    pending = asyncio.ensure_future(anext(stream))
    await asyncio.sleep(0)
    broadcaster.publish({"type": "reload", "path": "a.md"})
    assert json.loads((await pending)["data"])["path"] == "a.md"
    await stream.aclose()


async def test_site_refresh_broadcasts_nav_change(docs: Path) -> None:
    site = _Site(root=docs, index=sync(docs))
    events = site.broadcaster.subscribe()
    pending = asyncio.ensure_future(anext(events))
    await asyncio.sleep(0)

    (docs / "new.md").write_text("# New\n", encoding="utf-8")
    await site.refresh(["new.md"])

    event = await pending
    assert event == {
        "type": "reload",
        "path": "new.md",
        "paths": ["new.md"],
        "navChanged": True,
    }
    assert any(page.path == "new.md" for page in site.index.all_pages())
    await events.aclose()


async def test_deleted_page_leaves_the_navigation_until_restored(docs: Path) -> None:
    index = sync(docs)
    site = _Site(root=docs, index=index, settings=load_or_create(docs, index))
    before = site.config()
    stored = (docs / CONFIG_FILE).read_text()
    page = docs / "installation.md"
    text = page.read_text()
    assert "/installation" in json.dumps(before)

    page.unlink()
    await site.refresh(["installation.md"])
    assert "/installation" not in json.dumps(site.config())
    assert (docs / CONFIG_FILE).read_text() == stored

    page.write_text(text)
    await site.refresh(["installation.md"])
    assert site.config() == before


HOME_PAGE = """---
layout: home
hero:
  name: "Demo"
  text: "Docs </script><b>x</b>"
  actions:
    - theme: brand
      text: Start
      link: /installation
features:
  - title: Fast
    details: Very & quick
---

## Below the hero
"""


def test_home_layout_renders_hero_and_hides_sidebar(
    client: TestClient, docs: Path
) -> None:
    (docs / "index.md").write_text(HOME_PAGE, encoding="utf-8")
    html = client.get("/").text
    assert 'data-kind="home"' in html
    assert "VPNavBar home top" in html
    assert 'class="VPSidebar"' not in html
    assert '<span dir="auto" class="name clip" data-v-vp-hero>Demo</span>' in html
    assert 'class="VPButton no-icon medium brand" href="/installation"' in html
    assert "<bdi data-v-vp-feature>Very &amp; quick</bdi>" not in html
    assert "<bdi data-v-vp-feature>Very & quick</bdi>" in html
    assert 'id="pp-doc"' in html


def test_lucide_feature_icon_is_inlined(client: TestClient, docs: Path) -> None:
    page = "---\nlayout: home\nfeatures:\n  - {title: A, icon: 'lucide:rocket'}\n---\n"
    (docs / "index.md").write_text(page, encoding="utf-8")
    html = client.get("/").text
    assert '<div class="icon" data-v-vp-feature><svg class="pp-lucide' in html


def test_regular_page_is_a_doc_with_sidebar_and_aside(client: TestClient) -> None:
    html = client.get("/installation").text
    assert 'data-kind="doc"' in html
    assert "VPDoc has-sidebar has-aside" in html
    assert 'data-outline="2,2"' in html
    assert 'data-line-numbers="true"' in html


def test_sidebar_and_aside_false(client: TestClient, docs: Path) -> None:
    (docs / "installation.md").write_text(
        "---\nsidebar: false\naside: false\n---\n# I\n", encoding="utf-8"
    )
    html = client.get("/installation").text
    assert 'class="VPSidebar"' not in html
    assert 'class="VPDoc"' in html


def test_layout_page_has_no_doc_chrome(client: TestClient, docs: Path) -> None:
    (docs / "installation.md").write_text("---\nlayout: page\n---\n# I\n")
    html = client.get("/installation").text
    assert 'class="VPPage"' in html
    assert "VPDocFooter" not in html


CONFIG = {
    "title": "Configured",
    "titleTemplate": ":title - Configured",
    "styles": ["theme/custom.css", "missing.css"],
    "themeConfig": {
        "logo": "/logo.svg",
        "nav": [
            {"text": "Guide", "items": [{"text": "Start", "link": "/guide/quickstart"}]}
        ],
        "sidebar": {
            "/guide/": [
                {"text": "G", "items": [{"text": "Q", "link": "/guide/quickstart"}]}
            ]
        },
        "socialLinks": [{"icon": "github", "link": "https://github.com/x/y"}],
        "footer": {"message": "Made <b>here</b>", "copyright": "(c) 2026"},
    },
}


def test_site_config_file(docs: Path) -> None:
    (docs / CONFIG_FILE).write_text(json.dumps(CONFIG))
    (docs / "theme").mkdir()
    (docs / "theme" / "custom.css").write_text(":root{--x:1}")
    with TestClient(create_app(docs, watch=False)) as client:
        html = client.get("/guide/quickstart").text
        css = client.get("/theme/custom.css")
        home = client.get("/").text
    assert "<title>Quickstart - Configured</title>" in html
    assert 'href="/theme/custom.css?v=' in html
    assert "missing.css" not in html
    assert "VPFlyout VPNavMenuGroup VPNavBarMenuGroup active" in html
    assert ">Installation</span>" not in html
    assert ">G</bdi>" in html
    assert 'aria-label="github"' in html
    assert 'class="VPImage logo" src="/logo.svg"' in html
    assert "VPFooter has-sidebar" in html
    assert "Made <b>here</b>" in home
    assert css.text == ":root{--x:1}"
    assert json.loads((docs / CONFIG_FILE).read_text()) == CONFIG
    assert "Configured" not in (docs / INDEX_FILE).read_text()


def test_config_title_heads_the_overview(docs: Path) -> None:
    (docs / "index.md").unlink()
    (docs / CONFIG_FILE).write_text(json.dumps({"title": "Configured"}))
    with TestClient(create_app(docs, watch=False)) as client:
        html = client.get("/").text
    assert "# Configured\n" in _source(html)


async def test_config_change_reloads_without_rescan(
    docs: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = _Site(root=docs, index=sync(docs))
    events = site.broadcaster.subscribe()
    pending = asyncio.ensure_future(anext(events))
    await asyncio.sleep(0)

    def no_sync(root: Path) -> None:
        raise AssertionError("re-indexed on a config change")

    monkeypatch.setattr(server.index_file, "sync", no_sync)
    (docs / CONFIG_FILE).write_text(json.dumps({"title": "Live"}))
    await site.refresh([CONFIG_FILE])

    event = await pending
    assert event["navChanged"] is True
    assert site.title() == "Live"
    await events.aclose()


def test_asset_version_changes_with_files(tmp_path: Path) -> None:
    (tmp_path / "js").mkdir()
    script = tmp_path / "js" / "app.js"
    script.write_text("old")
    before = server.asset_version(tmp_path)
    assert before == server.asset_version(tmp_path)
    script.write_text("new code")
    assert server.asset_version(tmp_path) != before
    assert len(before) == 12


def test_asset_urls_carry_the_fingerprint(client: TestClient) -> None:
    html = client.get("/installation").text
    version = server.asset_version(render.STATIC_DIR)
    assert f"/_pypress/static/js/app.js?v={version}" in html
    assert f"?v={__version__}" not in html


def test_mermaid_script_is_offered_and_served(client: TestClient) -> None:
    html = client.get("/installation").text
    version = server.asset_version(render.STATIC_DIR)
    src = f"/_pypress/static/vendor/mermaid/mermaid.min.js?v={version}"
    assert f'data-mermaid-src="{src}"' in html
    assert f'<script defer src="{src}"' not in html
    script = client.get(src)
    assert script.status_code == 200
    assert "mermaid" in script.text[:2000]


def test_served_pages_keep_root_urls_and_live_reload(client: TestClient) -> None:
    html = client.get("/guide/quickstart").text
    assert 'data-pp-events="/_pypress/events"' in html
    assert 'data-pp-index="/_pypress/index.json"' in html
    assert "data-pp-prefix" not in html
    assert 'href="/installation"' in html
    assert '.html"' not in _shell(html)


def test_served_site_ignores_base(docs: Path) -> None:
    (docs / CONFIG_FILE).write_text(json.dumps({"base": "/repo/"}), encoding="utf-8")
    with TestClient(create_app(docs, watch=False)) as client:
        html = client.get("/installation").text
    assert "/repo/" not in html
