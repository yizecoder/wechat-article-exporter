import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wechat_exporter.cli import _configure_console_encoding, main


class CliTests(unittest.TestCase):
    def test_configures_legacy_console_as_utf8(self) -> None:
        stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        with patch.object(sys, "stdout", stream):
            _configure_console_encoding()
            self.assertEqual(sys.stdout.encoding.lower(), "utf-8")
            sys.stdout.write("中文输出")
            sys.stdout.flush()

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
