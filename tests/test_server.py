import asyncio
import json
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from pypress import server
from pypress.index_file import INDEX_FILE, sync
from pypress.server import (
    Broadcaster,
    _event_stream,
    _Site,
    create_app,
    embed_json,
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
    assert "<title>Fixture Home · Fixture Docs</title>" in response.text


def test_frontmatter_does_not_leak_into_shell(client: TestClient) -> None:
    shell = _shell(client.get("/").text)
    assert "description:" not in shell
    assert "A tiny site used by the pypress tests" not in shell


def test_page_has_nav_and_sidebar(client: TestClient) -> None:
    html = client.get("/guide/quickstart").text
    assert '<a href="/guide/" aria-current="page">Guide</a>' in html
    assert 'href="/guide/quickstart" aria-current="page">Quickstart</a>' in html
    assert '<h2 class="pp-group-title">Advanced</h2>' in html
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
    assert 'class="pp-topbar"' in response.text
    assert "There is no page at" in _source(response.text)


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


def _home_data(html: str) -> dict:
    start = html.index('<script type="application/json" id="pp-home-data">')
    start = html.index(">", start) + 1
    return json.loads(html[start : html.index("</script>", start)])


def test_home_layout_embeds_hero_and_hides_sidebar(
    client: TestClient, docs: Path
) -> None:
    (docs / "index.md").write_text(HOME_PAGE, encoding="utf-8")
    html = client.get("/").text
    assert 'class="pp-home pp-no-sidebar pp-no-aside"' in html
    assert 'id="pp-home"' in html
    data = _home_data(html)
    assert data["hero"]["text"] == "Docs </script><b>x</b>"
    assert data["features"] == [{"title": "Fast", "details": "Very & quick"}]


def test_regular_page_has_no_home_data(client: TestClient) -> None:
    html = client.get("/installation").text
    assert 'class=""' in html
    assert "pp-home-data" not in html


def test_sidebar_and_aside_false(client: TestClient, docs: Path) -> None:
    (docs / "installation.md").write_text(
        "---\nsidebar: false\naside: false\n---\n# I\n", encoding="utf-8"
    )
    html = client.get("/installation").text
    assert 'class=" pp-no-sidebar pp-no-aside"' in html


def test_embed_json_is_script_safe() -> None:
    embedded = embed_json({"a": "</script><!-- & ü"})
    assert "<" not in embedded
    assert ">" not in embedded
    assert "&" not in embedded
    assert json.loads(embedded) == {"a": "</script><!-- & ü"}
