import json
import tempfile
import unittest
from pathlib import Path

from wechat_exporter.cli import main


class CliTests(unittest.TestCase):
    def test_dry_run_does_not_create_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "links.json"
            output_path = root / "output"
            input_path.write_text(
                json.dumps(["https://mp.weixin.qq.com/s/example"]),
                encoding="utf-8",
            )

            result = main(
                [
                    "--input",
                    str(input_path),
                    "--output",
                    str(output_path),
                    "--dry-run",
                ]
            )

            self.assertEqual(result, 0)
            self.assertFalse(output_path.exists())


if __name__ == "__main__":
    unittest.main()
