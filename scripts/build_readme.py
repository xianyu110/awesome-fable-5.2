#!/usr/bin/env python3
"""Generate the Chinese-first README.md for 幻作库 from data/works.json."""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "works.json"
README = ROOT / "README.md"

SECTIONS = [
    ("游戏", "游戏", "🎮"),
    ("3D 场景", "3D 场景", "🌍"),
    ("网页与工具", "网页与工具", "🧰"),
    ("视频与动画（附源码）", "动画与短片（附源码）", "🎬"),
    ("video-only", "仅视频", "📺"),
]

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
HTML_A_RE = re.compile(r"<a\b[^>]*>.*?</a>", re.I | re.S)
HTML_TAG_RE = re.compile(r"<[^>]+>")
BLOCKED = re.compile(
    r"fablelist\.000ooo|fablepay|onetagai|superheavy|stripe\.com", re.I
)


def strip_links(text: str) -> str:
    if not text:
        return ""
    t = MD_LINK_RE.sub(r"\1", text)
    t = HTML_A_RE.sub("", t)
    t = HTML_TAG_RE.sub("", t)
    t = URL_RE.sub("", t)
    return re.sub(r"\s{2,}", " ", t).strip(" \t\n\r,-–—:")


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def fmt_likes(n: int | None) -> str:
    n = int(n or 0)
    if n >= 1000:
        return f"{n/1000:.1f}k".replace(".0k", "k")
    return str(n)


def parse_extra(item) -> tuple[str, str] | None:
    if isinstance(item, dict):
        label = (item.get("label") or item.get("title") or "相关链接").strip()
        url = (item.get("url") or "").strip()
    elif isinstance(item, str):
        item = item.strip()
        parts = item.rsplit(" ", 1)
        if len(parts) == 2 and parts[1].startswith("http"):
            label, url = parts[0].strip(), parts[1].strip()
        elif item.startswith("http"):
            label, url = "相关链接", item
        else:
            return None
    else:
        return None
    if not url or BLOCKED.search(url) or BLOCKED.search(label):
        return None
    return label, url


def load_works() -> list[dict]:
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    out = []
    for w in raw:
        title = (w.get("title_zh") or w.get("title") or "").strip()
        desc = strip_links((w.get("description_zh") or "").strip())
        if not desc:
            desc = strip_links((w.get("description") or "").strip())
        preview = w.get("preview") or ""
        if not preview.startswith("assets/"):
            preview = ""
        elif not (ROOT / preview).exists():
            preview = ""
        extras = []
        for item in w.get("extra_links") or []:
            parsed = parse_extra(item)
            if parsed:
                extras.append(parsed)
        out.append(
            {
                "id": w["id"],
                "section": w.get("section") or "video-only",
                "title": title or (w.get("title") or f"作品 {w['id']}"),
                "description": desc,
                "author": (w.get("author") or "unknown").lstrip("@"),
                "url": w.get("url") or "",
                "post": w.get("post") or "",
                "likes": int(w.get("likes") or 0),
                "added": w.get("added") or "",
                "preview": preview,
                "extras": extras,
                "live": (w.get("section") != "video-only") and bool(w.get("url")),
            }
        )
    return out


def card(w: dict) -> str:
    href = w["url"] or w["post"]
    title = esc(w["title"])
    if href:
        title_html = f'<b><a href="{esc(href)}">{title}</a></b>'
        img = (
            f'<a href="{esc(href)}"><img src="{esc(w["preview"])}" width="100%" alt="{title}"></a><br>\n'
            if w["preview"]
            else ""
        )
    else:
        title_html = f"<b>{title}</b>"
        img = (
            f'<img src="{esc(w["preview"])}" width="100%" alt="{title}"><br>\n'
            if w["preview"]
            else ""
        )
    meta_bits = [f'<a href="https://x.com/{esc(w["author"])}">@{esc(w["author"])}</a>', f'♥ {fmt_likes(w["likes"])}']
    if w["post"]:
        meta_bits.append(f'<a href="{esc(w["post"])}">▶ 视频</a>')
    desc = f"<br>\n<sub>{esc(w['description'])}</sub>" if w["description"] else ""
    extra_html = ""
    if w["extras"]:
        links = " · ".join(
            f'<a href="{esc(url)}">{esc(label)}</a>' for label, url in w["extras"][:3]
        )
        extra_html = f"<br>\n<sub>{links}</sub>"
    return (
        f'<td width="33%" valign="top">\n'
        f"{img}{title_html}<br>\n"
        f"<sub>{' · '.join(meta_bits)}</sub>"
        f"{desc}{extra_html}\n"
        f"</td>"
    )


def table(works: list[dict]) -> str:
    if not works:
        return "_暂无条目。_\n"
    rows = []
    for i in range(0, len(works), 3):
        cells = [card(w) for w in works[i : i + 3]]
        while len(cells) < 3:
            cells.append('<td width="33%" valign="top"></td>')
        rows.append("<tr>\n" + "\n".join(cells) + "\n</tr>")
    return "<table>\n" + "\n".join(rows) + "\n</table>\n"


def build() -> None:
    works = load_works()
    counts = Counter(w["section"] for w in works)
    live = sum(1 for w in works if w["live"])
    video_only = sum(1 for w in works if w["section"] == "video-only")
    authors = len({w["author"] for w in works})

    dates = sorted(d for d in (w["added"] for w in works) if d)
    latest_day = date.fromisoformat(dates[-1]) if dates else None
    window_start = (latest_day - timedelta(days=13)).isoformat() if latest_day else ""
    recent = [w for w in works if w["added"] and w["added"] >= window_start]
    recent.sort(key=lambda w: (-w["likes"], w["id"]))

    loved = sorted(works, key=lambda w: (-w["likes"], w["id"]))[:9]

    def heading_id(label: str) -> str:
        # GitHub-ish anchors for TOC
        s = label.lower()
        s = re.sub(r"[^\w\u4e00-\u9fff\- ]+", "", s)
        s = s.replace(" ", "-")
        return s

    toc_parts = [
        f"[⭐ 最受欢迎](#-最受欢迎)",
        f"[🆕 最新](#-最新)",
    ]
    for key, label, icon in SECTIONS:
        n = counts.get(key, 0)
        toc_parts.append(f"[{icon} {label}](#{heading_id(f'{icon} {label}')}) {n}")
    toc_parts.append("[关于本仓库](#关于本仓库)")

    category_blocks = []
    for key, label, icon in SECTIONS:
        subset = [w for w in works if w["section"] == key]
        subset.sort(key=lambda w: (-w["likes"], w["id"]))
        category_blocks.append(
            f"## {icon} {label}\n\n"
            f"共 {len(subset)} 条，按点赞排序。标题可打开原作；简介为纯文本，不含链接。\n\n"
            + table(subset)
        )

    # Intro: plain text, no hyperlinks, no raw URLs
    text = f"""# 幻作库

幻作库是一份非官方的第三方中文目录，收录社区用 Claude Fable 5.2 做出的浏览器游戏、3D 场景、网页工具与演示。作品与预览均归原作者所有；本项目与 Anthropic、Claude、Fable 及任何官方产品均无关联。

目前收录 **{len(works)}** 条：其中 **{live}** 个可在浏览器打开，**{video_only}** 个为视频演示，来自 **{authors}** 位作者。分类包括游戏 {counts.get('游戏', 0)}、3D 场景 {counts.get('3D 场景', 0)}、网页与工具 {counts.get('网页与工具', 0)}、动画与短片 {counts.get('视频与动画（附源码）', 0)}、仅视频 {video_only}。工作名「幻作库」可随时更换，界面与本说明默认中文。

本仓库只做索引和低清预览，不托管作品本体，也不出售或转售提示词。线上预览使用 GitHub Pages 默认地址，没有绑定自定义域名。本地预览方法见下方「关于本仓库」。

## 📑 目录

{' · '.join(toc_parts)}

## ⭐ 最受欢迎

按原帖点赞大致排序，取前 9 条。

{table(loved)}
## 🆕 最新

按数据里的收录日期，列出最近约两周（自 {window_start} 起）新加入的作品，同窗口内按点赞排序，共 {len(recent)} 条。

{table(recent)}
{''.join(category_blocks)}
## 关于本仓库

### 线上预览

站点发布在 GitHub Pages 默认地址，未绑定自定义域名：

https://xianyu110.github.io/awesome-fable-5.2/

更多 Fable 5.2 作品与同款 Skill：[Skilloop](https://skilloop.dev/zh/ai-video/fable-5-2)

### 本地预览

在仓库根目录执行：

```bash
python3 scripts/build_site.py
cd site && python3 -m http.server 8765
```

然后在浏览器打开 `http://127.0.0.1:8765/`。静态站包含中文首页、分类、搜索和每个作品的详情页。重新生成本 README 可执行 `python3 scripts/build_readme.py`。发布到 GitHub Pages 时，构建会带上项目子路径前缀。

### 仓库里有什么

- `data/works.json`：作品条目（中英文标题与简介、作者、作品链接、原帖、点赞、预览路径等）
- `assets/gifs/`：低分辨率 GIF 预览，仅作索引，不是完整作品
- `scripts/build_site.py`：根据数据生成中文静态站到 `site/`
- `scripts/build_readme.py`：根据数据生成本文件
- `site/`：本地预览用的生成结果

简介在网站和本说明中都会去掉 Markdown、HTML 链接和裸网址，只保留纯文本。作品标题仍可跳转到原作。部分条目没有中文简介时，会暂时显示英文原文。

### 明确不做的事

- 不冒充 Anthropic、Claude 或 Fable 官方，也不使用「Fable List」等原站产品名作为本站品牌
- 不出售、转售或导流任何提示词包，不接入第三方支付
- 不托管游戏、视频或源码本体，只保留低清预览并链回作者发布页

### 数据与许可

条目列表来自社区公开的 CC0 索引，上游仓库是 [fengyiqicoder/awesome-fable-5.2](https://github.com/fengyiqicoder/awesome-fable-5.2)。列表结构本身可自由使用；各作品、视频与预览的权利仍归原作者。作者如果希望撤下预览或条目，请开 Issue，我们会尽快处理。

本仓库许可证见 [LICENSE](LICENSE)（CC0 1.0）。

### 投稿

欢迎补上遗漏的 Fable 5.2 作品：开一个 [Issue](../../issues/new) 或提交 PR，附上作品链接、原帖和一句话简介即可。简介请写纯文本，不要把网址写进简介里。要求作品确实用 Fable 5.2 做成，并且能核验。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 免责声明

幻作库是非官方的第三方中文目录，与 Anthropic、Claude、Fable 以及原上游展示站均无关联。所有作品版权归原作者所有。本仓库只做索引，不代表作品质量或官方立场。
"""
    README.write_text(text, encoding="utf-8")
    print(f"Wrote {README} ({len(text)} chars, {text.count(chr(10))+1} lines, {len(works)} works)")


if __name__ == "__main__":
    build()
