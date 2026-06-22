from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(slots=True)
class ParsedArticle:
    title: str
    author: str
    published_at: str
    content_html: str


@dataclass(slots=True)
class ExportRecord:
    index: int
    url: str
    status: str
    title: str = ""
    markdown_path: str = ""
    image_count: int = 0
    backend: str = ""
    error: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
