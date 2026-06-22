import json
import tempfile
import unittest
from pathlib import Path

from wechat_exporter.inputs import load_urls


class LoadUrlsTests(unittest.TestCase):
    def test_loads_string_and_object_json_items(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "links.json"
            path.write_text(
                json.dumps(
                    [
                        "https://mp.weixin.qq.com/s/one",
                        {"url": "https://mp.weixin.qq.com/s/two"},
                    ]
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                load_urls(path),
                [
                    "https://mp.weixin.qq.com/s/one",
                    "https://mp.weixin.qq.com/s/two",
                ],
            )

    def test_rejects_unknown_extension(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "links.bin"
            path.write_bytes(b"data")
            with self.assertRaisesRegex(ValueError, "不支持的输入格式"):
                load_urls(path)


if __name__ == "__main__":
    unittest.main()
