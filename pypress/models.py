"""Data model of the site index stored in ``pypress.json``."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

__all__ = ["Heading", "NavEntry", "Page", "Section", "SiteIndex", "page_url"]

INDEX_VERSION = 1


class Heading(BaseModel):
    model_config = ConfigDict(frozen=True)

    level: int
    text: str
    id: str


class Page(BaseModel):
    type: Literal["page"] = "page"
    path: str
    title: str
    order: int = 0
    hidden: bool = False
    headings: list[Heading] = Field(default_factory=list)
    # Set when ``order`` came from frontmatter; never written to pypress.json.
    explicit_order: bool = Field(default=False, exclude=True)

    @property
    def url(self) -> str:
        return page_url(self.path)

    @property
    def is_index(self) -> bool:
        return self.path == "index.md" or self.path.endswith("/index.md")


class Section(BaseModel):
    type: Literal["section"] = "section"
    dir: str
    title: str
    order: int = 0
    hidden: bool = False
    pages: list[Page] = Field(default_factory=list)

    def landing_page(self) -> Page | None:
        """The section's ``index.md``, else its first visible page."""
        visible = [page for page in self.pages if not page.hidden]
        own_index = f"{self.dir}/index.md"
        for page in visible:
            if page.path == own_index:
                return page
        return visible[0] if visible else None


NavEntry = Annotated[Page | Section, Field(discriminator="type")]


class SiteIndex(BaseModel):
    version: int = INDEX_VERSION
    title: str
    nav: list[NavEntry] = Field(default_factory=list)

    def all_pages(self) -> list[Page]:
        pages: list[Page] = []
        for entry in self.nav:
            if isinstance(entry, Section):
                pages.extend(entry.pages)
            else:
                pages.append(entry)
        return pages

    def to_json(self) -> str:
        return self.model_dump_json(indent=2) + "\n"

    @classmethod
    def from_json(cls, text: str) -> SiteIndex:
        return cls.model_validate_json(text)


def page_url(path: str) -> str:
    """``ogm/concepts.md`` -> ``/ogm/concepts``, ``x/index.md`` -> ``/x/``."""
    stem = path.removesuffix(".md")
    if stem == "index":
        return "/"
    if stem.endswith("/index"):
        return "/" + stem.removesuffix("index")
    return "/" + stem
