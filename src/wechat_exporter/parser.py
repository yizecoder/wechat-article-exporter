from __future__ import annotations

import re
from pathlib import Path

from bs4 import BeautifulSoup

from .models import ParsedArticle


WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def parse_article_html(html: str) -> ParsedArticle:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("#js_content")
    if content is None:
        raise ValueError("页面中找不到 #js_content 正文区域")

    title = _first_text(soup, ["h1.rich_media_title", "h1#activity-name", "h1"])
    if not title:
        title = _meta_content(soup, "property", "og:title") or "未命名文章"

    author = _first_text(soup, ["#js_name", ".rich_media_meta_nickname"])
    if not author:
        author = _meta_content(soup, "name", "author")

    published_at = _first_text(soup, ["#publish_time", "em#publish_time"])
    if not published_at:
        published_at = _meta_content(soup, "property", "article:published_time")

    return ParsedArticle(
        title=_normalize_text(title),
        author=_normalize_text(author),
        published_at=_normalize_text(published_at),
        content_html=str(content),
    )


def safe_filename(value: str, max_length: int = 100) -> str:
    value = re.sub(r"[\x00-\x1f<>:\"/\\|?*]", "", value)
    value = re.sub(r"[\u200b-\u200d\ufeff]", "", value)
    value = re.sub(r"\s+", " ", value).strip(" .")
    if not value:
        value = "未命名文章"
    if Path(value).stem.upper() in WINDOWS_RESERVED_NAMES:
        value = f"_{value}"
    return value[:max_length].rstrip(" .")


def _first_text(soup: BeautifulSoup, selectors: list[str]) -> str:
    for selector in selectors:
        node = soup.select_one(selector)
        if node:
            value = node.get_text(" ", strip=True)
            if value:
                return value
    return ""


def _meta_content(soup: BeautifulSoup, attribute: str, value: str) -> str:
    node = soup.find("meta", attrs={attribute: value})
    return str(node.get("content", "")).strip() if node else ""


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()
