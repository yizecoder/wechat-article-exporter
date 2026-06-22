import tempfile
import unittest
from pathlib import Path

from wechat_exporter.exporter import ArticleExporter, validate_article_url


class FakeResponse:
    def __init__(
        self,
        *,
        text="",
        content=b"",
        content_type="text/html",
        status_code=200,
    ) -> None:
        self.text = text
        self.content = content
        self.headers = {"Content-Type": content_type}
        self.encoding = "utf-8"
        self.status_code = status_code

    def raise_for_status(self) -> None:
        return None


class FakeSession:
    def __init__(self, html: str) -> None:
        self.html = html
        self.requested_urls: list[str] = []

    def get(self, url: str, timeout: float, **kwargs: object) -> FakeResponse:
        self.requested_urls.append(url)
        if "down.mptext.top" in url:
            return FakeResponse(text=self.html)
        if url.startswith("https://mp.weixin.qq.com/"):
            return FakeResponse(text=self.html)
        return FakeResponse(content=b"synthetic-image", content_type="image/png")


class ArticleExporterTests(unittest.TestCase):
    def setUp(self) -> None:
        fixture = Path(__file__).parent / "fixtures" / "article.html"
        self.html = fixture.read_text(encoding="utf-8")

    def test_exports_markdown_with_relative_image(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            exporter = ArticleExporter(FakeSession(self.html), output)

            record = exporter.export("https://mp.weixin.qq.com/s/test", 1)

            markdown = (output / record.markdown_path).read_text(encoding="utf-8")
            self.assertEqual(record.image_count, 1)
            self.assertIn("published_at: \"2026-05-02\"", markdown)
            self.assertIn("images/001/01.png", markdown)
            self.assertNotIn(str(output), markdown)
            self.assertTrue((output / "images" / "001" / "01.png").is_file())

    def test_exports_through_mptext_backend(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            session = FakeSession(self.html)
            exporter = ArticleExporter(session, output, backend="mptext")

            record = exporter.export("https://mp.weixin.qq.com/s/test", 1)

            self.assertEqual(record.backend, "mptext")
            self.assertEqual(session.requested_urls[0], "https://down.mptext.top/api/public/v1/download")
            self.assertTrue((output / record.markdown_path).is_file())

    def test_rejects_non_wechat_host_by_default(self) -> None:
        with self.assertRaisesRegex(ValueError, "mp.weixin.qq.com"):
            validate_article_url("https://example.com/article")


if __name__ == "__main__":
    unittest.main()
