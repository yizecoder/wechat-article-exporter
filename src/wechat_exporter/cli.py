from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .exporter import DEFAULT_MPTEXT_ENDPOINT, ArticleExporter, validate_article_url
from .http import build_session
from .inputs import load_urls
from .manifest import load_manifest, save_manifest
from .models import ExportRecord


def _configure_console_encoding() -> None:
    """Use UTF-8 when the host console defaults to a legacy Windows code page."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if not callable(reconfigure):
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            # Captured or already-closed streams may reject reconfiguration.
            continue


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wechat-export",
        description="将微信公众号公开文章批量导出为本地 Markdown。",
    )
    parser.add_argument("--input", required=True, type=Path, help="JSON/TXT/CSV/XLSX 输入文件")
    parser.add_argument("--output", required=True, type=Path, help="Markdown 输出目录")
    parser.add_argument("--column", default="链接", help="CSV/XLSX 的链接列名")
    parser.add_argument("--delay", type=float, default=1.5, help="文章请求间隔秒数")
    parser.add_argument("--timeout", type=float, default=20, help="单次请求超时秒数")
    parser.add_argument("--retries", type=int, default=3, help="网络重试次数")
    parser.add_argument("--limit", type=int, help="仅处理前 N 条链接")
    parser.add_argument("--overwrite", action="store_true", help="重新导出成功记录")
    parser.add_argument("--no-images", action="store_true", help="不下载图片")
    parser.add_argument("--dry-run", action="store_true", help="只读取并验证输入")
    parser.add_argument("--default-author", default="", help="网页未提供作者时使用的默认值")
    parser.add_argument(
        "--backend",
        choices=("direct", "mptext", "auto"),
        default="direct",
        help="导出后端：直连微信、mptext 公开接口或自动回退",
    )
    parser.add_argument(
        "--mptext-endpoint",
        default=DEFAULT_MPTEXT_ENDPOINT,
        help="mptext 兼容接口地址，可替换为私有部署",
    )
    parser.add_argument(
        "--allow-other-hosts",
        action="store_true",
        help="允许非 mp.weixin.qq.com 地址；默认关闭",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_console_encoding()
    args = build_parser().parse_args(argv)
    if args.delay < 0 or args.timeout <= 0 or args.retries < 0:
        print("参数错误：delay/retries 不能为负数，timeout 必须大于 0", file=sys.stderr)
        return 2
    if args.limit is not None and args.limit <= 0:
        print("参数错误：limit 必须大于 0", file=sys.stderr)
        return 2

    try:
        urls = load_urls(args.input, args.column)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"读取输入失败：{exc}", file=sys.stderr)
        return 2
    if args.limit:
        urls = urls[: args.limit]

    invalid: list[tuple[int, str]] = []
    for index, url in enumerate(urls, 1):
        try:
            validate_article_url(url, args.allow_other_hosts)
        except ValueError as exc:
            invalid.append((index, str(exc)))

    print(f"读取链接：{len(urls)} 条；无效：{len(invalid)} 条")
    for index, error in invalid:
        print(f"  [{index:03d}] {error}", file=sys.stderr)
    if args.dry_run:
        return 1 if invalid else 0

    args.output.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output / "manifest.json"
    try:
        manifest = load_manifest(manifest_path)
    except (OSError, ValueError) as exc:
        print(f"读取 manifest 失败：{exc}", file=sys.stderr)
        return 2

    session = build_session(args.retries)
    exporter = ArticleExporter(
        session=session,
        output_dir=args.output,
        timeout=args.timeout,
        download_images=not args.no_images,
        default_author=args.default_author,
        backend=args.backend,
        mptext_endpoint=args.mptext_endpoint,
    )
    failures = 0
    processed = 0
    skipped = 0

    for index, url in enumerate(urls, 1):
        if any(item_index == index for item_index, _ in invalid):
            record = ExportRecord(index=index, url=url, status="failed", error="无效链接")
            failures += 1
        else:
            existing = manifest["records"].get(url, {})
            existing_path = args.output / str(existing.get("markdown_path", ""))
            if (
                not args.overwrite
                and existing.get("status") == "success"
                and existing_path.is_file()
            ):
                print(f"[{index:03d}/{len(urls):03d}] 跳过已导出文章")
                skipped += 1
                continue
            try:
                print(f"[{index:03d}/{len(urls):03d}] 正在导出")
                record = exporter.export(url, index)
                processed += 1
                print(
                    f"  成功：{record.title}（后端 {record.backend}，图片 {record.image_count} 张）"
                )
            except Exception as exc:  # 单篇失败不应中断整个批次
                record = ExportRecord(
                    index=index,
                    url=url,
                    status="failed",
                    error=f"{type(exc).__name__}: {exc}",
                )
                failures += 1
                print(f"  失败：{record.error}", file=sys.stderr)

        manifest["records"][url] = record.to_dict()
        save_manifest(manifest_path, manifest)
        if args.delay and index < len(urls):
            time.sleep(args.delay)

    print(f"完成：新导出 {processed} 篇，跳过 {skipped} 篇，失败 {failures} 篇")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
