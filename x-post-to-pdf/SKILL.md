---
name: "X Post to PDF"
description: "抓取 X (Twitter) 推文并转换为 PDF。支持普通推文和 X Article 长文章，自动下载所有图片并保持在正确位置。使用苹果设计风格，适用于保存推文、归档文章、离线阅读等场景。"
---

# X Post to PDF

将 X (Twitter) 推文链接自动转换为精美的 PDF 文档，支持普通推文和 X Article 长文章。

## What This Skill Does

1. **抓取推文内容**：使用 fxtwitter API 获取完整推文数据
2. **下载所有图片**：自动下载封面图和文章中嵌入的插图
3. **保持图片位置**：图片放在文章中的正确位置（不是全部堆在开头）
4. **保留代码块**：完整保留 X Article 中的代码块（支持多种语言高亮）
5. **转换 Markdown**：自动将推文内容格式化为 Markdown
6. **生成 PDF**：自动探测 Chrome / Chromium / Edge / Brave，并用 headless 模式渲染为专业 PDF
7. **保存文件**：默认只保存 PDF 到 `~/Downloads` 目录，也可通过参数或环境变量自定义

---

## Prerequisites

- Python 3.6+
- Chrome / Chromium 系浏览器：Google Chrome、Chromium、Microsoft Edge 或 Brave
- Python 库：`requests`、`markdown`

---

## Quick Start

### 基础用法

```bash
# 转换单条推文
python3 scripts/x-post-to-pdf.py https://x.com/username/status/1234567890

# 转换 X Article 长文章
python3 scripts/x-post-to-pdf.py https://x.com/dotey/status/2023152141129429340

# 自定义输出目录
python3 scripts/x-post-to-pdf.py -o ./output https://x.com/username/status/1234567890

# 手动指定浏览器
python3 scripts/x-post-to-pdf.py --browser /path/to/chrome https://x.com/username/status/1234567890
```

**输出**：默认只保存 PDF 到 `~/Downloads/`

---

## Step-by-Step Guide

### 步骤 1：首次使用 - 安装依赖

```bash
# 安装 Python 依赖
pip3 install requests markdown
```

### 步骤 2：运行转换

```bash
python3 scripts/x-post-to-pdf.py <推特链接>
```

可选参数：
```bash
python3 scripts/x-post-to-pdf.py --output-dir ./output <推特链接>
python3 scripts/x-post-to-pdf.py --browser google-chrome <推特链接>
python3 scripts/x-post-to-pdf.py --zip <推特链接>
python3 scripts/x-post-to-pdf.py --save-assets <推特链接>
```

**示例**：
```bash
python3 scripts/x-post-to-pdf.py https://x.com/dotey/status/2023152141129429340
```

### 步骤 3：查看输出

转换成功后，文件默认保存在：
```
~/Downloads/<文章标题或@用户名_tweet_id>.pdf
```

如需额外打包 PDF 和图片：
```bash
python3 scripts/x-post-to-pdf.py --zip <推特链接>
```

如需保留 Markdown 和下载图片：
```bash
python3 scripts/x-post-to-pdf.py --save-assets <推特链接>
```

---

## PDF 样式特点

- **苹果设计风格**：使用 PingFang SC 字体
- **响应式布局**：图片最大宽度 100%，不超出页面
- **A4 纸张**：标准尺寸，2cm 边距
- **中文优化**：支持中文排版，行高 1.7
- **分页优化**：避免孤行寡行

---

## 支持的推文类型

### 普通推文
- 包含文本和图片的普通推文
- 多图推文（最多 4 张）

### X Article 长文章
- 完整文章标题和内容
- 封面图
- 文中嵌入的插图（保持在正确位置）
- 代码块（支持 bash、json、python 等多种语言）
- 作者信息和发布时间

---

## 配置选项

### 自定义输出目录

优先推荐使用命令行参数：

```bash
python3 scripts/x-post-to-pdf.py --output-dir ./output <推特链接>
```

也可以设置环境变量 `X_POST_TO_PDF_OUTPUT_DIR`。

### 自定义浏览器

脚本会自动探测常见浏览器：

- macOS：Google Chrome、Chromium、Microsoft Edge、Brave
- Windows：Google Chrome、Microsoft Edge、Brave、Chromium
- Linux：`google-chrome`、`chromium`、`microsoft-edge`、`brave-browser` 等 PATH 中的命令

如果自动探测失败，可使用：

```bash
python3 scripts/x-post-to-pdf.py --browser /path/to/chrome <推特链接>
```

也可以设置 `X_POST_TO_PDF_BROWSER`、`CHROME_PATH` 或 `CHROME_BIN`。

### 自定义样式

编辑 `scripts/x-post-to-pdf.py` 中的 `CSS_STYLE` 变量：

```python
CSS_STYLE = """
    @page { size: A4; margin: 2cm; }  # 修改纸张大小和边距
    body { font-size: 11pt; }         # 修改字体大小
    ...
"""
```

---

## 工作原理

1. **提取推文 ID**：从 URL 中解析出推文 ID
2. **获取推文数据**：调用 fxtwitter API 获取完整数据
3. **解析文章结构**：对于 X Article，解析 blocks 和 entity_map
4. **下载图片**：下载所有图片（封面 + 插图）到本地 imgs 目录
5. **构建 Markdown**：根据文章结构构建 Markdown，图片放在正确位置
6. **转换为 HTML**：使用 Python markdown 库渲染 HTML
7. **打印 PDF**：自动寻找 Chrome/Chromium 系浏览器并用 headless 模式生成 PDF

---

## 支持的 URL 格式

- `https://x.com/<user>/status/<id>`
- `https://twitter.com/<user>/status/<id>`

---

## Troubleshooting

### 问题：Chrome 未找到

**症状**：提示 `未找到 Chrome/Chromium 系浏览器`

**解决方案**：
```bash
# 指定浏览器可执行文件
python3 scripts/x-post-to-pdf.py --browser /path/to/chrome <推特链接>

# 或设置环境变量
export X_POST_TO_PDF_BROWSER=/path/to/chrome
```

### 问题：依赖库未安装

**症状**：`ModuleNotFoundError: No module named 'requests'`

**解决方案**：
```bash
pip3 install requests markdown
```

### 问题：图片下载失败

**症状**：部分图片下载失败

**原因**：网络问题或图片 URL 过期

**解决方案**：检查网络连接，或稍后重试

---

## 更新日志

### v2.3 (2026-06-19)
- 默认只生成 PDF，不再生成 ZIP 或保留中间文件
- 新增 `--zip` 参数，用于按需额外生成 ZIP
- 新增 `--save-assets` 参数，用于按需保留 Markdown 和下载图片

### v2.2 (2026-06-19)
- **新增跨平台支持**：自动探测 macOS、Windows、Linux 上的 Chrome/Chromium 系浏览器
- 新增浏览器路径和输出目录配置参数
- 支持 `X_POST_TO_PDF_BROWSER`、`CHROME_PATH`、`CHROME_BIN`、`X_POST_TO_PDF_OUTPUT_DIR` 环境变量
- 图片文件名和本地 file URI 处理更适合 Windows/Linux

### v2.1 (2026-02-20)
- **新增代码块支持**：完整保留 X Article 中的代码块
- 支持 bash、json、python 等多种语言代码块
- 代码块在 Markdown 和 PDF 中正确显示
- 优化 ordered-list-item 类型 block 的处理

### v2.0 (2025-02-18)
- 直接使用 fxtwitter API 获取推文数据
- 正确解析 X Article 中的所有图片（封面 + 插图）
- 图片保持在文章中的正确位置
- 不再依赖 x-fetcher skill

### v1.0 (2025-02-18)
- 初始版本
- 依赖 x-fetcher skill

---

**Created**: 2025-02-18
**Updated**: 2026-06-19
**Version**: 2.3
**Category**: 内容转换
**Difficulty**: 简单
**Estimated Time**: 每篇推文约 10-30 秒
