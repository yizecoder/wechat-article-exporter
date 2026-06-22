import tempfile
import unittest
from pathlib import Path

from wechat_exporter.manifest import load_manifest, save_manifest


class ManifestTests(unittest.TestCase):
    def test_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            manifest = {
                "version": 1,
                "records": {
                    "https://mp.weixin.qq.com/s/example": {
                        "status": "success",
                        "markdown_path": "001_example.md",
                    }
                },
            }

            save_manifest(path, manifest)

            self.assertEqual(load_manifest(path), manifest)
            self.assertFalse((path.parent / ".manifest.json.tmp").exists())


if __name__ == "__main__":
    unittest.main()
