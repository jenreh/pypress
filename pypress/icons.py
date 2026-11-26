"""I/O: inline SVG of a Lucide icon from the vendored ``icon-nodes.json``."""

import json
import logging
from functools import cache
from importlib import resources

from markupsafe import Markup, escape

__all__ = ["lucide_svg"]

log = logging.getLogger(__name__)

_NODES = ("static", "vendor", "lucide", "icon-nodes.json")
_SVG_ATTRS = (
    'xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true"'
)

type _Node = tuple[str, dict[str, str]]


@cache
def _icons() -> dict[str, list[_Node]]:
    path = resources.files("pypress").joinpath(*_NODES)
    icons = json.loads(path.read_text(encoding="utf-8"))
    log.debug("Loaded Lucide icons: %d", len(icons))
    return icons


def lucide_svg(name: str) -> Markup:
    """Return the icon as ``<svg>`` markup, or an empty string if unknown."""
    nodes = _icons().get(name)
    if nodes is None:
        log.warning("Unknown Lucide icon: %r", name)
        return Markup("")
    body = "".join(
        f"<{tag} {' '.join(f'{k}="{escape(v)}"' for k, v in attrs.items())}/>"
        for tag, attrs in nodes
    )
    css = f"pp-lucide lucide-{escape(name)}"
    # Every value from the icon data is escaped above.
    return Markup(f'<svg class="{css}" {_SVG_ATTRS}>{body}</svg>')  # noqa: S704
