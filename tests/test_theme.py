from typing import Any

import pytest

from pypress.theme import (
    Image,
    Pager,
    PageView,
    is_active,
    merge_config,
    normalize,
    page_view,
    prune_links,
    resolve_sidebar,
)

SIDEBAR = {
    "/ogm/": [
        {
            "text": "OGM",
            "items": [
                {"text": "Quickstart", "link": "/ogm/quickstart"},
                {"text": "Async", "link": "/ogm/async.html"},
                {"text": "API", "link": "/ogm/api"},
            ],
        }
    ],
    "/": [{"text": "Start", "items": [{"text": "Install", "link": "/installation"}]}],
}

CONFIG: dict[str, Any] = {
    "title": "runic",
    "markdown": {"lineNumbers": True},
    "themeConfig": {
        "logo": "/runic.svg",
        "nav": [
            {"text": "Home", "link": "/"},
            {
                "text": "OGM",
                "items": [
                    {"text": "Quickstart", "link": "/ogm/quickstart"},
                    {"text": "Async", "link": "/ogm/async"},
                ],
            },
            {"text": "Guide", "link": "/guide/", "activeMatch": "^/guide/"},
        ],
        "sidebar": SIDEBAR,
        "socialLinks": [
            {"icon": "github", "link": "https://github.com/x"},
            {"icon": {"svg": "<svg/>"}, "link": "https://x", "ariaLabel": "X"},
            {"icon": "lucide:mail", "link": "mailto:a@example.com"},
        ],
        "footer": {"message": "Hi", "copyright": "(c)"},
    },
}


def _view(url: str, path: str, **kwargs: Any) -> PageView:
    defaults: dict[str, Any] = {"kind": "doc", "title": "Async", "meta": {}}
    return page_view(CONFIG, path=path, url=url, **(defaults | kwargs))


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/ogm/async.html", "/ogm/async"),
        ("/ogm/async.md#x", "/ogm/async"),
        ("/rag/index.md", "/rag/"),
        ("/index.html", "/"),
        ("/a%20b?q=1", "/a b"),
    ],
)
def test_normalize(path: str, expected: str) -> None:
    assert normalize(path) == expected


def test_is_active() -> None:
    assert is_active("/ogm/async", "/ogm/async.html")
    assert is_active("/guide/x", "^/guide/", regex=True)
    assert not is_active("/ogm/async", "/ogm/api")
    assert not is_active("/ogm/async", None)


def test_resolve_sidebar_picks_longest_prefix_and_marks_active() -> None:
    (group,) = resolve_sidebar(SIDEBAR, "ogm/async.md", "/ogm/async")
    assert group.text == "OGM"
    assert group.has_active
    assert not group.active
    assert group.section_tag == "section"
    assert group.text_tag == "h2"
    assert [item.active for item in group.items] == [False, True, False]
    assert group.items[1].text_tag == "p"
    assert (
        resolve_sidebar(SIDEBAR, "installation.md", "/installation")[0].text == "Start"
    )


def test_resolve_sidebar_array_base_collapsed_and_loose_links() -> None:
    sidebar = {
        "/x/": {
            "base": "/x/",
            "items": [
                {"text": "Loose", "link": "a"},
                {"text": "More", "link": "https://e.com"},
                {
                    "text": "Closed",
                    "collapsed": True,
                    "items": [{"text": "B", "link": "b"}],
                },
                {
                    "text": "Open",
                    "collapsed": True,
                    "items": [{"text": "C", "link": "c"}],
                },
            ],
        }
    }
    groups = resolve_sidebar(sidebar, "x/c.md", "/x/c")
    assert [g.text for g in groups] == [None, "Closed", "Open"]
    assert [i.link for i in groups[0].items] == ["/x/a", "https://e.com"]
    assert groups[1].collapsible
    assert groups[1].collapsed
    assert groups[2].collapsible
    assert not groups[2].collapsed
    assert (
        resolve_sidebar([{"text": "A", "link": "/a"}], "a.md", "/a")[0].items[0].active
    )
    assert resolve_sidebar({"/y/": []}, "x.md", "/x") == ()
    assert resolve_sidebar(None, "x.md", "/x") == ()


def test_page_view_doc() -> None:
    view = _view("/ogm/async", "ogm/async.md")
    assert view.html_title == "Async | runic"
    assert view.logo == Image(src="/runic.svg")
    assert [item.active for item in view.nav] == [False, True, False]
    assert view.nav[1].items[1].current
    assert view.has_sidebar
    assert view.aside
    assert view.line_numbers
    assert view.prev == Pager("Quickstart", "/ogm/quickstart")
    assert view.next == Pager("API", "/ogm/api")
    assert view.outline == (2, 2)
    assert view.footer_message == "Hi"
    assert [s.icon for s in view.social_links] == ["github", None, None]
    assert [s.lucide for s in view.social_links] == [None, None, "mail"]
    assert view.social_links[2].label == "mail"
    assert view.social_links[1].svg == "<svg/>"
    assert view.social_links[1].label == "X"
    assert view.labels["outline"] == "On this page"


def test_page_view_regex_active_and_frontmatter_switches() -> None:
    meta = {"sidebar": False, "aside": "left", "footer": False, "outline": "deep"}
    view = _view("/guide/x", "guide/x.md", meta=meta)
    assert view.nav[2].active
    assert not view.has_sidebar
    assert view.aside
    assert view.aside_left
    assert view.footer_message is None
    assert view.outline == (2, 6)
    assert view.prev is None
    assert view.next is None


@pytest.mark.parametrize(
    ("outline", "expected"),
    [
        (False, None),
        (3, (3, 3)),
        ([2, 4], (2, 4)),
        ({"level": "deep", "label": "x"}, (2, 6)),
        ("junk", (2, 2)),
    ],
)
def test_outline_levels(outline: Any, expected: tuple[int, int] | None) -> None:
    assert _view("/x", "x.md", meta={"outline": outline}).outline == expected


def test_pager_overrides() -> None:
    meta = {"prev": False, "next": "Onward"}
    view = _view("/ogm/async", "ogm/async.md", meta=meta)
    assert view.prev is None
    assert view.next == Pager("Onward", "/ogm/api")
    meta = {"prev": {"text": "Elsewhere", "link": "/e"}}
    assert _view("/ogm/async", "ogm/async.md", meta=meta).prev == Pager(
        "Elsewhere", "/e"
    )
    assert _view("/ogm/api", "ogm/api.md").next is None


def test_doc_footer_labels_and_theme_switch_off() -> None:
    config = merge_config(
        CONFIG, {"themeConfig": {"docFooter": {"prev": False, "next": "Weiter"}}}
    )
    view = page_view(
        config, kind="doc", path="ogm/async.md", url="/ogm/async", title="A", meta={}
    )
    assert view.prev is None
    assert view.labels["next"] == "Weiter"


@pytest.mark.parametrize(
    ("template", "title", "expected"),
    [
        (None, "Async", "Async | runic"),
        (None, "runic", "runic"),
        (False, "Async", "Async"),
        (":title - Docs", "Async", "Async - Docs"),
        ("Docs", "Async", "Async | Docs"),
        ("runic", "Async", "Async"),
    ],
)
def test_html_title(template: Any, title: str, expected: str) -> None:
    meta = {} if template is None else {"titleTemplate": template}
    assert _view("/x", "x.md", title=title, meta=meta).html_title == expected


def test_home_view_hero_features_and_grid() -> None:
    meta = {
        "layout": "home",
        "hero": {"name": "runic", "image": {"light": "/l.svg", "dark": "/d.svg"}},
        "features": [
            {"title": "A", "icon": "<svg/>", "details": "d"},
            {"title": "B", "icon": {"src": "/i.png"}, "details": ["x", "y"]},
            {"title": "C", "link": "/c", "linkText": "Go"},
            {"title": "D"},
            {"title": "E", "icon": "lucide:rocket"},
        ],
    }
    view = _view("/", "index.md", meta=meta)
    assert view.kind == "home"
    assert not view.has_sidebar
    assert not view.aside
    assert view.hero_image == Image(light="/l.svg", dark="/d.svg")
    assert view.features[0].icon_html == "<svg/>"
    assert view.features[1].icon_image == Image(src="/i.png")
    assert view.features[1].details == ["x", "y"]
    assert view.features[2].link_text == "Go"
    assert view.features[0].lucide is None
    assert view.features[4].lucide == "rocket"
    assert view.features[4].icon_html is None
    assert view.features_grid == "grid-4"


@pytest.mark.parametrize(
    ("count", "grid"),
    [(0, ""), (2, "grid-2"), (3, "grid-3"), (6, "grid-6"), (5, "grid-4")],
)
def test_features_grid(count: int, grid: str) -> None:
    meta = {"layout": "home", "features": [{"title": str(i)} for i in range(count)]}
    assert _view("/", "index.md", meta=meta).features_grid == grid


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("/a.svg", Image(src="/a.svg")),
        ({"src": "/a", "alt": "A"}, Image(src="/a", alt="A")),
        ({}, None),
        (3, None),
    ],
)
def test_logo_variants(value: Any, expected: Image | None) -> None:
    config = merge_config(CONFIG, {"themeConfig": {"logo": value}})
    view = page_view(config, kind="doc", path="x.md", url="/x", title="X", meta={})
    assert view.logo == expected


def test_merge_config_and_site_options() -> None:
    loaded = {
        "title": None,
        "appearance": "dark",
        "markdown": {
            "lineNumbers": False,
            "tableWrapper": {"before": "<div>", "after": "</div>"},
        },
        "themeConfig": {"siteTitle": False},
    }
    config = merge_config(CONFIG, loaded)
    assert config["title"] == "runic"
    assert config["themeConfig"]["nav"] == CONFIG["themeConfig"]["nav"]
    view = page_view(config, kind="page", path="x.md", url="/x", title="X", meta={})
    assert view.appearance == "dark"
    assert not view.line_numbers
    assert view.table_wrapper == ("<div>", "</div>")
    assert not view.show_site_title
    assert view.kind == "page"
    assert not view.aside
    assert (
        page_view(
            {}, kind="not-found", path="", url="/", title="404", meta={}
        ).appearance
        is True
    )
    assert (
        page_view(
            {"appearance": False}, kind="doc", path="", url="/", title="", meta={}
        ).appearance
        is False
    )


def test_layout_from_frontmatter_and_not_found() -> None:
    assert _view("/x", "x.md", meta={"layout": "page"}).kind == "page"
    view = _view("/", "", kind="not-found", title="404")
    assert view.kind == "not-found"
    assert not view.has_sidebar
    assert view.html_title == "404 | runic"


def _exists(link: str) -> bool:
    return "gone" not in link


def test_prune_links_drops_dead_links_and_empty_groups() -> None:
    config = {
        "title": "Docs",
        "themeConfig": {
            "logo": "/gone.svg",
            "nav": [
                {"text": "Old", "link": "/gone"},
                {"text": "App", "link": "/gone-app/", "target": "_self"},
                {"text": "Menu", "items": [{"text": "Old", "link": "/gone"}]},
                {"text": "Note"},
            ],
            "sidebar": {
                "/gone/": [{"text": "Old", "link": "/gone/a"}],
                "/guide/": {
                    "base": "/guide/",
                    "items": [
                        {"text": "A", "link": "a"},
                        {"text": "Old", "link": "gone"},
                        {
                            "text": "Group",
                            "link": "gone",
                            "items": [{"text": "B", "link": "b"}],
                        },
                    ],
                },
            },
        },
    }
    assert prune_links(config, _exists) == {
        "title": "Docs",
        "themeConfig": {
            "logo": "/gone.svg",
            "nav": [
                {"text": "App", "link": "/gone-app/", "target": "_self"},
                {"text": "Note"},
            ],
            "sidebar": {
                "/guide/": {
                    "base": "/guide/",
                    "items": [
                        {"text": "A", "link": "a"},
                        {"text": "Group", "items": [{"text": "B", "link": "b"}]},
                    ],
                },
            },
        },
    }


def test_prune_links_resolves_base_before_checking() -> None:
    seen: list[str] = []

    def exists(link: str) -> bool:
        seen.append(link)
        return True

    config = {
        "themeConfig": {"sidebar": {"/g/": {"base": "/g/", "items": [{"link": "a"}]}}}
    }
    assert prune_links(config, exists) == config
    assert seen == ["/g/a"]


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"themeConfig": None},
        {"themeConfig": {"nav": "x", "sidebar": 3}},
        {"themeConfig": {"nav": [1], "sidebar": {"/": None}}},
        {"themeConfig": {"nav": [], "sidebar": {"/": []}}},
        {"themeConfig": {"sidebar": [{"text": "Empty", "items": []}]}},
    ],
)
def test_prune_links_leaves_other_shapes_alone(config: dict[str, Any]) -> None:
    assert prune_links(config, _exists) == config
