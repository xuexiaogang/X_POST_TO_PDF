#!/usr/bin/env python3
"""
X Post to PDF - 抓取推特推文并转换为 PDF

支持普通推文和 X Article 长文章，自动下载所有图片并保持正确位置

使用方法：
    python3 x-post-to-pdf.py <推特链接>

示例：
    python3 x-post-to-pdf.py https://x.com/dotey/status/2023818648918376914
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import json
import re
import zipfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

# 配置
DEFAULT_OUTPUT_DIR = Path(os.environ.get("X_POST_TO_PDF_OUTPUT_DIR", str(Path.home() / "Downloads"))).expanduser()
FXTWITTER_API = "https://api.fxtwitter.com/status/"
BROWSER_ENV_VARS = (
    "X_POST_TO_PDF_BROWSER",
    "CHROME_PATH",
    "CHROME_BIN",
    "PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH",
)
BROWSER_COMMANDS = (
    "google-chrome",
    "google-chrome-stable",
    "chrome",
    "chromium",
    "chromium-browser",
    "msedge",
    "microsoft-edge",
    "microsoft-edge-stable",
    "brave-browser",
    "brave",
    "vivaldi",
)
MACOS_BROWSER_PATHS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
)
WINDOWS_BROWSER_PATHS = (
    r"Google\Chrome\Application\chrome.exe",
    r"Microsoft\Edge\Application\msedge.exe",
    r"BraveSoftware\Brave-Browser\Application\brave.exe",
    r"Chromium\Application\chrome.exe",
)
WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}

# HTML 样式 - 苹果设计风格
CSS_STYLE = """
    @page { size: A4; margin: 2cm; }
    body {
        font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", Arial, sans-serif;
        font-size: 11pt;
        line-height: 1.7;
        color: #1d1d1f;
        max-width: 100%;
        margin: 0;
        padding: 0;
    }
    h1 {
        font-size: 24pt;
        font-weight: 600;
        margin-bottom: 0.5em;
        color: #1d1d1f;
        page-break-after: avoid;
    }
    h2 {
        font-size: 18pt;
        font-weight: 600;
        margin-top: 1.5em;
        margin-bottom: 0.8em;
        color: #1d1d1f;
        page-break-after: avoid;
    }
    h3 {
        font-size: 14pt;
        font-weight: 600;
        margin-top: 1.2em;
        margin-bottom: 0.6em;
        color: #1d1d1f;
        page-break-after: avoid;
    }
    p {
        margin-bottom: 1em;
        text-align: justify;
    }
    blockquote {
        margin: 1em 0;
        padding: 0.5em 1em;
        border-left: 3px solid #06c;
        background-color: #f5f5f7;
        color: #86868b;
        page-break-inside: avoid;
    }
    blockquote p {
        margin-bottom: 0;
    }
    code {
        font-family: "SF Mono", Monaco, "Cascadia Code", monospace;
        background-color: #f5f5f7;
        padding: 0.2em 0.4em;
        border-radius: 4px;
        font-size: 0.9em;
    }
    pre {
        background-color: #f5f5f7;
        border: 1px solid #e5e5e7;
        border-radius: 8px;
        padding: 1em;
        overflow-x: auto;
        page-break-inside: avoid;
        margin: 1em 0;
    }
    pre code {
        background-color: transparent;
        padding: 0;
        border-radius: 0;
        font-size: 0.9em;
    }
    ul, ol {
        margin: 1em 0;
        padding-left: 2em;
    }
    li {
        margin-bottom: 0.5em;
    }
    table {
        width: 100%;
        border-collapse: collapse;
        margin: 1em 0;
        page-break-inside: avoid;
    }
    th, td {
        border: 1px solid #e5e5e7;
        padding: 0.5em 1em;
        text-align: left;
    }
    th {
        background-color: #f5f5f7;
        font-weight: 600;
    }
    img {
        max-width: 100%;
        height: auto;
        display: block;
        margin: 1em auto;
        page-break-inside: avoid;
    }
    hr {
        border: none;
        border-top: 1px solid #e5e5e7;
        margin: 2em 0;
    }
    a {
        color: #06c;
        text-decoration: none;
    }
    a:hover {
        text-decoration: underline;
    }
    @media print {
        body {
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
        }
    }
"""


def parse_args(argv):
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="抓取 X/Twitter 推文或 X Article 并转换为 PDF。"
    )
    parser.add_argument("url", help="X/Twitter 推文链接")
    parser.add_argument(
        "-o",
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help=f"输出目录，默认: {DEFAULT_OUTPUT_DIR}",
    )
    parser.add_argument(
        "--browser",
        help="Chrome/Chromium 系浏览器路径或命令名；默认自动探测",
    )
    zip_group = parser.add_mutually_exclusive_group()
    zip_group.add_argument(
        "--zip",
        dest="zip",
        action="store_true",
        help="额外生成包含 PDF 和图片的 ZIP；默认不生成",
    )
    zip_group.add_argument(
        "--no-zip",
        dest="zip",
        action="store_false",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--save-assets",
        action="store_true",
        help="保留 Markdown 和下载图片；默认只保留 PDF",
    )
    parser.set_defaults(zip=False)
    return parser.parse_args(argv)


def normalize_candidate(value):
    """清理浏览器候选路径或命令名。"""
    if not value:
        return None
    value = os.path.expandvars(str(value).strip())
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        value = value[1:-1]
    return value.strip() or None


def iter_browser_candidates(explicit_browser=None):
    """按优先级列出可能的 Chrome/Chromium 浏览器。"""
    candidates = []
    if explicit_browser:
        candidates.append(explicit_browser)

    for env_name in BROWSER_ENV_VARS:
        candidates.append(os.environ.get(env_name))

    system = platform.system()
    if system == "Darwin":
        candidates.extend(MACOS_BROWSER_PATHS)
    elif system == "Windows":
        roots = [
            os.environ.get("PROGRAMFILES"),
            os.environ.get("PROGRAMFILES(X86)"),
            os.environ.get("LOCALAPPDATA"),
        ]
        for root in roots:
            if root:
                candidates.extend(str(Path(root) / relative_path) for relative_path in WINDOWS_BROWSER_PATHS)

    candidates.extend(BROWSER_COMMANDS)

    seen = set()
    for candidate in candidates:
        candidate = normalize_candidate(candidate)
        if candidate and candidate not in seen:
            seen.add(candidate)
            yield candidate


def resolve_browser_candidate(candidate):
    """将浏览器候选值解析为可执行文件路径。"""
    path_from_shell = shutil.which(candidate)
    if path_from_shell:
        return path_from_shell

    path = Path(candidate).expanduser()
    if path.exists():
        return str(path)

    return None


def find_browser_executable(explicit_browser=None):
    """自动寻找可用于 headless PDF 的 Chrome/Chromium 系浏览器。"""
    for candidate in iter_browser_candidates(explicit_browser):
        resolved = resolve_browser_candidate(candidate)
        if resolved:
            return resolved

    raise RuntimeError(
        "未找到 Chrome/Chromium 系浏览器。请安装 Google Chrome、Chromium、Microsoft Edge "
        "或 Brave，或使用 --browser / X_POST_TO_PDF_BROWSER 指定可执行文件。"
    )


def get_requests():
    """按需导入 requests，让 --help 在未安装依赖时也可使用。"""
    try:
        import requests
        import urllib3
    except ImportError:
        print("错误: requests 库未安装")
        print("请运行: pip3 install requests markdown")
        sys.exit(1)

    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    return requests


def sanitize_filename(filename):
    """清理文件名，移除不安全的字符"""
    # 移除或替换不安全的字符
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Windows 不允许文件名以空格或点结尾
    filename = re.sub(r'\s+', ' ', filename).strip(" .")
    # 限制长度（避免文件名过长）
    if len(filename) > 200:
        filename = filename[:200]
    # 如果为空，使用默认名称
    if not filename:
        filename = "untitled"
    if filename.split(".")[0].upper() in WINDOWS_RESERVED_NAMES:
        filename = f"_{filename}"
    return filename


def filename_from_url(url, index, prefix="image"):
    """从图片 URL 中生成跨平台安全文件名。"""
    parsed = urlparse(url)
    filename = sanitize_filename(unquote(Path(parsed.path).name))

    if filename == "untitled":
        filename = f"{prefix}-{index}"

    if not Path(filename).suffix:
        image_format = parse_qs(parsed.query).get("format", ["jpg"])[0]
        image_format = sanitize_filename(image_format.lower())
        if image_format in {"jpg", "jpeg", "png", "webp", "gif"}:
            filename = f"{filename}.{image_format}"

    return filename


def unique_path(directory, filename):
    """避免同名图片互相覆盖。"""
    path = directory / filename
    if not path.exists():
        return path

    original = Path(filename)
    for counter in range(2, 1000):
        candidate = directory / f"{original.stem}-{counter}{original.suffix}"
        if not candidate.exists():
            return candidate

    raise RuntimeError(f"无法为 {filename} 生成唯一文件名")


def extract_tweet_id(url):
    """从 URL 中提取推文 ID"""
    pattern = r'(?:x\.com|twitter\.com)/(?:[^/]+/status|i/web/status)/(\d+)'
    match = re.search(pattern, url)
    return match.group(1) if match else None


def create_zip_archive(pdf_file, imgs_dir, zip_file):
    """创建包含 PDF 和图片的 zip 文件"""
    print(f"📦 正在打包 ZIP...")

    with zipfile.ZipFile(zip_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # 添加 PDF
        zipf.write(pdf_file, pdf_file.name)

        # 添加图片
        if imgs_dir.exists():
            for img_file in imgs_dir.iterdir():
                if img_file.is_file():
                    # 使用 imgs/ 前缀保持目录结构
                    arcname = f"imgs/{img_file.name}"
                    zipf.write(img_file, arcname)

    return zip_file


def fetch_tweet_data(tweet_id):
    """从 fxtwitter API 获取推文数据"""
    print(f"🔍 正在抓取推文 {tweet_id}...")

    url = f"{FXTWITTER_API}{tweet_id}"

    # 优先使用 curl（避免 Python requests SSL 问题）
    try:
        result = subprocess.run(
            ['curl', '-sL', '--max-time', '30', url],
            capture_output=True, text=True, timeout=35
        )
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout)
            if data.get('code') != 200:
                print(f"错误: {data.get('message', 'Unknown error')}")
                sys.exit(1)
            return data.get('tweet', {})
    except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception):
        pass

    # fallback: 使用 requests
    requests = get_requests()
    response = requests.get(url, timeout=30, verify=False)

    if response.status_code != 200:
        print(f"错误: API 请求失败 ({response.status_code})")
        sys.exit(1)

    data = response.json()
    if data.get('code') != 200:
        print(f"错误: {data.get('message', 'Unknown error')}")
        sys.exit(1)

    return data.get('tweet', {})


def download_image(url, dest_path):
    """下载单张图片"""
    requests = get_requests()
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            with open(dest_path, 'wb') as f:
                f.write(response.content)
            return True
    except Exception as e:
        print(f"  ✗ 下载失败 {url}: {e}")
    return False


def build_markdown(tweet_data, output_dir):
    """构建 Markdown 文件，图片放在正确位置"""
    article = tweet_data.get('article', {})
    author = tweet_data.get('author', {})
    tweet_id = tweet_data.get('id', '')

    # 检查是否是 X Article
    is_article = bool(article)

    if is_article:
        return build_article_markdown(article, author, tweet_id, output_dir)
    else:
        return build_tweet_markdown(tweet_data, author, tweet_id, output_dir)


def build_article_markdown(article, author, tweet_id, output_dir):
    """构建 X Article 的 Markdown，图片放在正确位置"""
    title = article.get('title', '无标题')
    created_at = article.get('created_at', '')
    cover_media = article.get('cover_media', {})
    content = article.get('content', {})
    blocks = content.get('blocks', [])
    entity_map = content.get('entityMap', [])
    media_entities = article.get('media_entities', [])

    # 创建图片目录
    imgs_dir = output_dir / "imgs"
    imgs_dir.mkdir(parents=True, exist_ok=True)

    # 创建 media_id 到 URL 的映射
    media_url_map = {}
    for m in media_entities:
        media_id = m.get('media_id')
        url = m.get('media_info', {}).get('original_img_url')
        if media_id and url:
            media_url_map[media_id] = url

    # 创建 entity key 到 URL 的映射
    entity_key_to_url = {}
    # 创建 entity key 到代码块的映射
    entity_key_to_code = {}
    for item in entity_map:
        entity_type = item.get('value', {}).get('type')
        key = item.get('key')

        if entity_type == 'MEDIA':
            media_items = item.get('value', {}).get('data', {}).get('mediaItems', [])
            if media_items:
                media_id = media_items[0].get('mediaId')
                if media_id in media_url_map:
                    entity_key_to_url[key] = media_url_map[media_id]
        elif entity_type == 'MARKDOWN':
            # 处理代码块
            markdown_content = item.get('value', {}).get('data', {}).get('markdown', '')
            if markdown_content:
                entity_key_to_code[key] = markdown_content

    # 下载所有图片
    all_urls = list(media_url_map.values())
    if cover_media:
        cover_url = cover_media.get('media_info', {}).get('original_img_url')
        if cover_url and cover_url not in all_urls:
            all_urls.insert(0, cover_url)

    print(f"📷 下载 {len(all_urls)} 张图片...")
    downloaded = {}
    for i, url in enumerate(all_urls, start=1):
        filename = filename_from_url(url, i)
        local_path = unique_path(imgs_dir, filename)
        if download_image(url, local_path):
            downloaded[url] = f"imgs/{local_path.name}"
            print(f"  ✓ {local_path.name}")
        else:
            downloaded[url] = url  # 保留原始链接

    # 构建 Markdown
    md_lines = []
    md_lines.append(f"# {title}")
    md_lines.append("")
    md_lines.append(f"> 作者: **{author.get('name', '')}** (@{author.get('screen_name', '')})")
    md_lines.append(f"> 发布时间: {created_at}")
    md_lines.append(f"> 原文链接: https://x.com/{author.get('screen_name', '')}/status/{tweet_id}")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 封面图
    if cover_media:
        cover_url = cover_media.get('media_info', {}).get('original_img_url')
        if cover_url in downloaded:
            md_lines.append(f"![封面]({downloaded[cover_url]})")
            md_lines.append("")

    # 处理 blocks，将图片和代码块放在正确位置
    for block in blocks:
        block_type = block.get('type')
        text = block.get('text', '')

        if block_type == 'atomic':
            # 图片 block 或代码块
            entity_ranges = block.get('entityRanges', [])
            if entity_ranges:
                key = str(entity_ranges[0].get('key'))
                # 优先处理代码块
                if key in entity_key_to_code:
                    md_lines.append(entity_key_to_code[key])
                    md_lines.append("")
                # 处理图片
                elif key in entity_key_to_url:
                    url = entity_key_to_url[key]
                    if url in downloaded:
                        md_lines.append(f"![插图]({downloaded[url]})")
                        md_lines.append("")
        elif block_type == 'header-two':
            md_lines.append(f"## {text}")
            md_lines.append("")
        elif block_type == 'unstyled':
            if text.strip():
                md_lines.append(text)
                md_lines.append("")
        elif block_type == 'unordered-list-item':
            md_lines.append(f"- {text}")
        elif block_type == 'ordered-list-item':
            md_lines.append(f"1. {text}")
        elif text.strip():
            md_lines.append(text)
            md_lines.append("")

    return "\n".join(md_lines)


def build_tweet_markdown(tweet_data, author, tweet_id, output_dir):
    """构建普通推文的 Markdown"""
    text = tweet_data.get('text', '')
    created_at = tweet_data.get('created_at', '')
    media = tweet_data.get('media', {})
    all_media = media.get('all', [])

    # 创建图片目录
    imgs_dir = output_dir / "imgs"
    imgs_dir.mkdir(parents=True, exist_ok=True)

    md_lines = []
    md_lines.append(f"# @{author.get('screen_name', '')} 的推文")
    md_lines.append("")
    md_lines.append(f"> 作者: **{author.get('name', '')}** (@{author.get('screen_name', '')})")
    md_lines.append(f"> 发布时间: {created_at}")
    md_lines.append(f"> 原文链接: https://x.com/{author.get('screen_name', '')}/status/{tweet_id}")
    md_lines.append("")
    md_lines.append("---")
    md_lines.append("")

    # 下载并添加图片
    if all_media:
        print(f"📷 下载 {len(all_media)} 张图片...")
        for i, m in enumerate(all_media, start=1):
            url = m.get('url')
            if url:
                filename = filename_from_url(url, i)
                local_path = unique_path(imgs_dir, filename)
                if download_image(url, local_path):
                    md_lines.append(f"![图片](imgs/{local_path.name})")
                    md_lines.append("")
                    print(f"  ✓ {local_path.name}")

    # 推文内容
    if text:
        md_lines.append(text)
        md_lines.append("")

    return "\n".join(md_lines)


def markdown_to_html(md_content, md_dir):
    """将 Markdown 转换为 HTML"""
    try:
        import markdown
    except ImportError:
        print("错误: markdown 库未安装")
        print("请运行: pip3 install markdown")
        sys.exit(1)

    html_content = markdown.markdown(
        md_content,
        extensions=['extra', 'codehilite', 'tables', 'fenced_code']
    )

    # 将本地图片路径转换为绝对路径
    def replace_local_path(match):
        src = match.group(1)
        if src.startswith('http') or src.startswith('data:'):
            return match.group(0)
        abs_path = md_dir / src
        return f'src="{abs_path.resolve().as_uri()}"'

    html_content = re.sub(r'src="([^"]+)"', replace_local_path, html_content)
    base_href = md_dir.resolve().as_uri() + "/"

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>{CSS_STYLE}</style>
    <base href="{base_href}">
</head>
<body>
{html_content}
</body>
</html>"""


def html_to_pdf(html_content, pdf_file, browser=None):
    """使用 Chrome 将 HTML 转换为 PDF"""
    try:
        browser_path = find_browser_executable(browser)
    except RuntimeError as e:
        print(f"错误: {e}")
        sys.exit(1)

    # 保存临时 HTML 文件
    pdf_file = Path(pdf_file).expanduser()
    pdf_file.parent.mkdir(parents=True, exist_ok=True)
    html_file = pdf_file.with_suffix('.html')
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

    print(f"📄 正在生成 PDF...")
    print(f"🌐 使用浏览器: {browser_path}")

    cmd = [
        browser_path,
        "--headless",
        "--disable-gpu",
        "--print-to-pdf=" + str(pdf_file),
        html_file.resolve().as_uri()
    ]

    if platform.system() == "Linux" and hasattr(os, "geteuid") and os.geteuid() == 0:
        cmd.insert(1, "--no-sandbox")

    result = subprocess.run(cmd, capture_output=True, text=True)

    # 删除临时 HTML 文件
    try:
        html_file.unlink()
    except:
        pass

    if result.returncode != 0:
        print(f"PDF 生成失败: {result.stderr}")
        sys.exit(1)

    return pdf_file


def main():
    args = parse_args(sys.argv[1:])
    url = args.url
    base_output_dir = Path(args.output_dir).expanduser()
    base_output_dir.mkdir(parents=True, exist_ok=True)

    # 提取推文 ID
    tweet_id = extract_tweet_id(url)
    if not tweet_id:
        print(f"错误: 无法从 URL 中提取推文 ID")
        print(f"请输入有效的推特链接，例如: https://x.com/username/status/1234567890")
        sys.exit(1)

    print(f"📍 推文 ID: {tweet_id}")

    # 获取推文数据
    tweet_data = fetch_tweet_data(tweet_id)

    username = tweet_data.get('author', {}).get('screen_name', 'unknown')
    temp_work_dir = None

    try:
        # 默认只保留 PDF；Markdown 和图片作为临时工作文件。
        if args.save_assets:
            output_dir = base_output_dir / "x-posts" / username
            output_dir.mkdir(parents=True, exist_ok=True)
        else:
            temp_work_dir = tempfile.TemporaryDirectory(prefix="x-post-to-pdf-")
            output_dir = Path(temp_work_dir.name)

        # 构建 Markdown
        md_content = build_markdown(tweet_data, output_dir)

        if args.save_assets:
            md_file = output_dir / f"{tweet_id}.md"
            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(md_content)
            print(f"✅ Markdown 已保存: {md_file}")

        # 转换为 HTML
        html_content = markdown_to_html(md_content, output_dir)

        # 确定文件名（使用文章标题）
        article = tweet_data.get('article', {})
        if article:
            title = article.get('title', 'untitled')
        else:
            title = f"@{username}_tweet_{tweet_id}"

        # 清理文件名
        safe_title = sanitize_filename(title)

        # 生成 PDF
        pdf_file = base_output_dir / f"{safe_title}.pdf"
        html_to_pdf(html_content, pdf_file, args.browser)

        # 获取文件大小
        file_size = pdf_file.stat().st_size
        size_mb = file_size / (1024 * 1024)

        print(f"✅ PDF 已保存: {pdf_file}")
        print(f"📊 文件大小: {size_mb:.2f} MB")

        if args.zip:
            # 创建 ZIP 文件
            imgs_dir = output_dir / "imgs"
            zip_file = base_output_dir / f"{safe_title}.zip"
            create_zip_archive(pdf_file, imgs_dir, zip_file)

            zip_size = zip_file.stat().st_size
            zip_size_mb = zip_size / (1024 * 1024)

            print(f"📦 ZIP 已保存: {zip_file}")
            print(f"📊 ZIP 大小: {zip_size_mb:.2f} MB")
    finally:
        if temp_work_dir:
            temp_work_dir.cleanup()


if __name__ == "__main__":
    main()
