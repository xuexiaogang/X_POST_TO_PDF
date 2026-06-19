# X Post to PDF

将 X (Twitter) 推文链接自动转换为精美的 PDF 文档。

## 功能特点

- 一键转换推特推文为 PDF
- 支持普通推文和 X Article 长文章
- 自动下载所有图片（封面 + 插图）
- 图片保持在正确位置（不是全部堆在开头）
- 支持 macOS、Windows、Linux
- 自动探测 Chrome / Chromium / Edge / Brave
- 苹果设计风格（PingFang SC 字体）
- A4 纸张，专业排版

## 安装

### 1. 安装依赖

```bash
pip3 install requests markdown
```

### 2. 确保浏览器已安装

本技能依赖 Chrome/Chromium 系浏览器的 headless 模式生成 PDF，支持：

- Google Chrome
- Chromium
- Microsoft Edge
- Brave

## 使用方法

### 通过 Claude Code

```
请帮我把这条推文转成 PDF：https://x.com/dotey/status/2023152141129429340
```

### 直接运行脚本

```bash
python3 scripts/x-post-to-pdf.py <推特链接>
```

### 可选参数

```bash
# 自定义输出目录
python3 scripts/x-post-to-pdf.py --output-dir ./output <推特链接>

# 手动指定浏览器路径或命令名
python3 scripts/x-post-to-pdf.py --browser google-chrome <推特链接>
python3 scripts/x-post-to-pdf.py --browser "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" <推特链接>

# 额外生成 ZIP
python3 scripts/x-post-to-pdf.py --zip <推特链接>

# 保留 Markdown 和下载图片
python3 scripts/x-post-to-pdf.py --save-assets <推特链接>
```

## 输出

默认只输出 PDF 到 `~/Downloads/`：

- PDF：`~/Downloads/<文章标题或@用户名_tweet_id>.pdf`

可选输出：

- `--zip`：额外生成 `~/Downloads/<文章标题或@用户名_tweet_id>.zip`
- `--save-assets`：保留 `~/Downloads/x-posts/<username>/<tweet-id>.md` 和 `~/Downloads/x-posts/<username>/imgs/`

## 文件结构

```
x-post-to-pdf/
├── SKILL.md              # 主技能文件
├── README.md             # 使用说明
└── scripts/
    └── x-post-to-pdf.py  # 主脚本
```

## 配置

可通过命令行参数或环境变量自定义：

- `--output-dir` 或 `X_POST_TO_PDF_OUTPUT_DIR`：输出目录
- `--browser` 或 `X_POST_TO_PDF_BROWSER`：浏览器路径或命令名
- `--zip`：额外生成包含 PDF 和图片的 ZIP
- `--save-assets`：保留 Markdown 和下载图片
- `CHROME_PATH` / `CHROME_BIN`：兼容常见 Chrome 环境变量

PDF 样式、页面大小和边距仍可在 `scripts/x-post-to-pdf.py` 的 `CSS_STYLE` 中调整。

## 许可证

MIT
