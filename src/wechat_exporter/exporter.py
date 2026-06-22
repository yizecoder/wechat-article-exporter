from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import html2text
from bs4 import BeautifulSoup

from .models import ExportRecord
from .parser import parse_article_html, safe_filename


CONTENT_TYPE_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
}

DEFAULT_MPTEXT_ENDPOINT = "https://down.mptext.top/api/public/v1/download"


def validate_article_url(url: str, allow_other_hosts: bool = False) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("文章链接必须是完整的 HTTPS URL")
    if not allow_other_hosts and parsed.hostname != "mp.weixin.qq.com":
        raise ValueError("默认只允许 mp.weixin.qq.com；如确有需要可使用 --allow-other-hosts")


class ArticleExporter:
    def __init__(
        self,
        session: object,
        output_dir: Path,
        timeout: float = 20,
        download_images: bool = True,
        default_author: str = "",
        backend: str = "direct",
        mptext_endpoint: str = DEFAULT_MPTEXT_ENDPOINT,
    ) -> None:
        self.session = session
        self.output_dir = output_dir
        self.timeout = timeout
        self.download_images = download_images
        self.default_author = default_author
        self.backend = backend
        self.mptext_endpoint = mptext_endpoint

    def export(self, url: str, index: int) -> ExportRecord:
        article, used_backend = self._fetch_article(url)
        soup = BeautifulSoup(article.content_html, "html.parser")
        image_count = self._process_images(soup, url, f"{index:03d}")
        markdown_body = self._to_markdown(str(soup))
        title = safe_filename(article.title)
        markdown_name = f"{index:03d}_{title}.md"
        markdown_path = self.output_dir / markdown_name
        author = article.author or self.default_author
        document = self._build_document(
            title=article.title,
            author=author,
            published_at=article.published_at,
            source_url=url,
            body=markdown_body,
        )
        _atomic_write_text(markdown_path, document)
        return ExportRecord(
            index=index,
            url=url,
            status="success",
            title=article.title,
            markdown_path=markdown_name,
            image_count=image_count,
            backend=used_backend,
        )

    def _fetch_article(self, url: str):
        if self.backend == "direct":
            return self._fetch_and_parse(url, "direct"), "direct"
        if self.backend == "mptext":
            return self._fetch_and_parse(url, "mptext"), "mptext"

        try:
            return self._fetch_and_parse(url, "direct"), "direct"
        except Exception as direct_error:
            try:
                return self._fetch_and_parse(url, "mptext"), "mptext"
            except Exception as mptext_error:
                raise RuntimeError(
                    f"direct 后端失败：{direct_error}; mptext 后端失败：{mptext_error}"
                ) from mptext_error

    def _fetch_and_parse(self, url: str, backend: str):
        if backend == "mptext":
            response = self.session.get(
                self.mptext_endpoint,
                params={"url": url, "format": "html"},
                timeout=self.timeout,
            )
        else:
            response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        if getattr(response, "status_code", 200) == 204 or not response.text.strip():
            raise ValueError(f"{backend} 后端没有返回文章内容")
        if getattr(response, "encoding", None) in {None, "ISO-8859-1"}:
            response.encoding = "utf-8"
        return parse_article_html(response.text)

    def _process_images(self, soup: BeautifulSoup, article_url: str, article_id: str) -> int:
        downloaded = 0
        for position, image in enumerate(soup.find_all("img"), 1):
            source = image.get("data-src") or image.get("data-original") or image.get("src")
            if not source or str(source).startswith("data:"):
                continue
            remote_url = urljoin(article_url, str(source))
            if self.download_images:
                local_name = self._download_image(remote_url, article_id, position)
                if local_name:
                    image["src"] = f"images/{article_id}/{local_name}"
                    downloaded += 1
            else:
                image["src"] = remote_url
            image.attrs.pop("data-src", None)
            image.attrs.pop("data-original", None)
        return downloaded

    def _download_image(self, url: str, article_id: str, position: int) -> str:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            return ""
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        extension = _image_extension(url, response.headers.get("Content-Type", ""))
        filename = f"{position:02d}{extension}"
        image_path = self.output_dir / "images" / article_id / filename
        _atomic_write_bytes(image_path, response.content)
        return filename

    @staticmethod
    def _to_markdown(html: str) -> str:
        converter = html2text.HTML2Text()
        converter.ignore_images = False
        converter.ignore_links = False
        converter.body_width = 0
        return converter.handle(html).strip()

    @staticmethod
    def _build_document(
        title: str,
        author: str,
        published_at: str,
        source_url: str,
        body: str,
    ) -> str:
        metadata = {
            "title": title,
            "author": author,
            "published_at": published_at,
            "source_url": source_url,
        }
        lines = ["---"]
        lines.extend(
            f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in metadata.items()
        )
        lines.extend(["---", "", f"# {title}", "", body, ""])
        return "\n".join(lines)


def _image_extension(url: str, content_type: str) -> str:
    normalized_type = content_type.split(";", 1)[0].strip().lower()
    if normalized_type in CONTENT_TYPE_EXTENSIONS:
        return CONTENT_TYPE_EXTENSIONS[normalized_type]

    query_format = parse_qs(urlparse(url).query).get("wx_fmt", [""])[0].lower()
    if query_format in {"jpeg", "jpg", "png", "gif", "webp"}:
        return ".jpg" if query_format == "jpeg" else f".{query_format}"

    suffix = Path(urlparse(url).path).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"}:
        return ".jpg" if suffix == ".jpeg" else suffix
    return ".jpg"


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def _atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.part")
    temporary.write_bytes(content)
    temporary.replace(path)
