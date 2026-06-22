# WeChat Article Exporter

把微信公众号公开文章链接批量导出为便携的 Markdown，并将正文图片保存到本地相对目录。

项目由两个部分组成：

- Python CLI：负责输入读取、网页解析、图片下载、Markdown 写入和断点续传。
- `export-wechat-articles` Skill：指导 Codex 安全调用 CLI、检查结果并报告失败项。

## 使用边界

本工具只处理无需登录即可访问的公开页面，不提供 Cookie、登录绕过、验证码处理或反爬规避功能。请只导出你拥有权利、获得授权，或有合法使用依据的内容。仓库不包含文章正文、图片或真实链接清单。

## 安装

```powershell
git clone <repository-url>
cd wechat-article-exporter
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[excel]"
```

如果只使用 JSON、TXT 或 CSV 输入，可以执行：

```powershell
python -m pip install -e .
```

## 输入格式

JSON 可以是字符串数组，也可以是包含 `url` 字段的对象数组：

```json
[
  "https://mp.weixin.qq.com/s/example-id"
]
```

TXT 每行一个链接。CSV 和 XLSX 默认读取名为 `链接` 的列，可通过 `--column` 修改。

## 导出

```powershell
wechat-export --input .\links.json --output .\exports
```

常用参数：

```powershell
# 只验证输入，不访问网络
wechat-export --input .\links.json --output .\exports --dry-run

# 覆盖已经成功导出的文章
wechat-export --input .\links.json --output .\exports --overwrite

# 不下载图片，Markdown 保留远程图片 URL
wechat-export --input .\links.json --output .\exports --no-images

# 只处理前 10 篇，方便小规模验证
wechat-export --input .\links.json --output .\exports --limit 10

# 使用 down.mptext.top 的公开接口获取文章 HTML
wechat-export --input .\links.json --output .\exports --backend mptext

# 直连失败或页面结构不受支持时自动回退到 mptext
wechat-export --input .\links.json --output .\exports --backend auto
```

默认行为：

- 仅允许 `https://mp.weixin.qq.com/...`。
- 请求失败时自动重试，并在文章之间等待 1.5 秒。
- 图片保存到 `exports/images/{序号}/`。
- Markdown 中只写入相对图片路径。
- 每篇文章完成后更新 `exports/manifest.json`。
- 再次运行时跳过 manifest 中已经成功且文件仍存在的文章。

### mptext 后端

`--backend mptext` 调用 `https://down.mptext.top/api/public/v1/download` 的公开 HTML 接口，再由本工具完成图片本地化和 Markdown 写入。该接口目前无需 API 密钥。

使用这个后端意味着文章链接会发送给第三方服务，因此默认后端仍是 `direct`。如果你部署了兼容服务，可以通过 `--mptext-endpoint` 指向自己的接口。

输出示例：

```text
exports/
├── 001_文章标题.md
├── manifest.json
└── images/
    └── 001/
        └── 01.jpg
```

## Skill

Skill 位于 `skills/export-wechat-articles/`。在 Codex 中安装或引用该目录后，可以使用类似请求：

```text
把 links.xlsx 中“链接”列的公众号文章导出为 Markdown，先验证输入，再处理前 5 篇。
```

Skill 不复制下载实现，只调用仓库中的确定性 CLI。

## 本地数据

从原始工作目录迁移来的 Excel、链接、文章、图片和旧脚本保存在 `local-data/`。该目录已被 Git 忽略，不属于公开项目内容。

## 开发验证

```powershell
python -m pip install -e ".[excel,dev]"
python scripts/verify.py
```
