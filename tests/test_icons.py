import logging

import pytest

from pypress.icons import lucide_svg


def test_lucide_svg_builds_inline_svg() -> None:
    svg = lucide_svg("rocket")
    assert svg.startswith('<svg class="pp-lucide lucide-rocket"')
    assert 'viewBox="0 0 24 24"' in svg
    assert 'stroke="currentColor"' in svg
    assert 'aria-hidden="true"' in svg
    assert svg.count("<path ") == 4
    assert svg.endswith("</svg>")


def test_lucide_svg_keeps_element_kinds() -> None:
    svg = lucide_svg("circle")
    assert '<circle cx="12" cy="12" r="10"/>' in svg


@pytest.mark.parametrize("name", ["no-such-icon", "", "../x", "Rocket"])
def test_unknown_icon_is_empty_and_logged(
    name: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING, logger="pypress.icons"):
        assert lucide_svg(name) == ""
    assert "Unknown Lucide icon" in caplog.text
