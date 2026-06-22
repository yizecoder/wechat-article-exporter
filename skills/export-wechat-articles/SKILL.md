---
name: export-wechat-articles
description: Export public WeChat Official Account articles from JSON, TXT, CSV, or XLSX link lists to portable local Markdown with downloaded relative-path images and a resumable manifest. Use when Codex needs to validate WeChat article links, run a small trial export, batch-export authorized public mp.weixin.qq.com content, use the optional down.mptext.top HTML export backend, or inspect export failures without using browser credentials.
---

# Export WeChat Articles

Use the bundled wrapper to invoke the repository's deterministic Python CLI. Keep user inputs and exported third-party content outside the Skill directory.

## Workflow

1. Confirm the input path, output path, and CSV/XLSX link column. Default the column to `链接`.
2. Confirm that the requested content is publicly accessible and that the user has a legitimate basis to export it. Do not request or use Cookie, Token, browser profiles, CAPTCHA bypass, or authenticated scraping.
3. Install the project dependencies when imports are unavailable:

   ```powershell
   python -m pip install -e ".[excel]"
   ```

4. Validate the input before accessing article pages:

   ```powershell
   python skills/export-wechat-articles/scripts/export_articles.py `
     --input <input-path> --output <output-path> --dry-run
   ```

5. Unless the user explicitly requests a full run, verify behavior with a small batch:

   ```powershell
   python skills/export-wechat-articles/scripts/export_articles.py `
     --input <input-path> --output <output-path> --limit 5
   ```

6. Run the full export only after the trial output has valid metadata, readable Markdown, and relative image references.
7. Read `manifest.json` and report success, skipped, and failed counts. Preserve failed records for retry; do not hide partial failure.

## Select a backend

- Use the default `--backend direct` when the public WeChat page contains `#js_content`.
- Use `--backend mptext` when the user accepts sending public article URLs to `down.mptext.top`. This public endpoint does not require an API key.
- Use `--backend auto` to try direct access first and send only failed URLs to the mptext-compatible endpoint.
- Use `--mptext-endpoint <url>` for a user-provided private deployment.

## Guardrails

- Keep the default `mp.weixin.qq.com` host restriction unless the user explicitly supplies another public host and explains the need.
- Preserve the default request delay. Increase it when the site returns rate-limit responses.
- Use `--overwrite` only when the user wants successful records fetched again.
- Use `--no-images` when the user wants remote image URLs retained.
- Do not commit input spreadsheets, link lists, exported articles, images, or manifests unless the user confirms publication rights.
- Do not infer that public web access grants redistribution permission.
- State clearly when the selected backend sends article URLs to a third-party service.

## Result checks

- Verify Markdown files use `images/{article-id}/{filename}` rather than drive-letter paths.
- Verify `manifest.json` exists after a non-dry run.
- Inspect failures by exception type and preserve the original URL-to-record mapping.
- Treat pages without `#js_content` as unsupported page structures, not empty successful exports.
