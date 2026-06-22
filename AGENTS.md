# Project Guidelines

## Scope

This repository provides a Python CLI and a Codex Skill for exporting public
WeChat Official Account articles to local Markdown.

## Commands

```powershell
python -m pip install -e ".[excel,dev]"
python -m unittest discover -s tests -v
ruff check .
python -m wechat_exporter --help
```

## Safety

- Do not add Cookie, Token, browser profile, authentication bypass, or CAPTCHA handling.
- Keep `local-data/` and exported third-party content out of Git.
- Use synthetic HTML fixtures in tests; do not commit full third-party articles or images.
- Keep image references relative to each Markdown output directory.
- Preserve rate limiting and restrict URLs to `mp.weixin.qq.com` by default.

## Architecture

- Put reusable implementation in `src/wechat_exporter/`.
- Keep the Skill thin; it should invoke the deterministic CLI rather than duplicate it.
- Add or update tests for parser, input, path, or network-behavior changes.
