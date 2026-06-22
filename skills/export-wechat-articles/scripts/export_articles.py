#!/usr/bin/env python
"""Run the repository CLI from a checked-out Skill directory."""

from __future__ import annotations

import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT = REPOSITORY_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from wechat_exporter.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
