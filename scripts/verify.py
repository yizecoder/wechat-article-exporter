#!/usr/bin/env python
"""Run deterministic checks used before publishing the repository."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMMANDS = [
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
    ["ruff", "check", "."],
    [sys.executable, "-m", "wechat_exporter", "--help"],
    [
        sys.executable,
        "skills/export-wechat-articles/scripts/export_articles.py",
        "--help",
    ],
]


def main() -> int:
    for command in COMMANDS:
        print(f"> {' '.join(command)}", flush=True)
        completed = subprocess.run(command, cwd=ROOT, check=False)
        if completed.returncode:
            return completed.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
