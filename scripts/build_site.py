#!/usr/bin/env python3
"""Build 幻作库 static site from data/works.json. Chinese-first, no pay/promo CTAs."""

from __future__ import annotations

import html
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "works.json"
SITE = ROOT / "site"
ASSETS_SRC = ROOT / "assets"

# GitHub project Pages lives under /awesome-fable-5.2/; local preview uses relative paths.
SITE_BASE = os.environ.get("SITE_BASE", "").rstrip("/")
PAGES_URL = "https://xianyu110.github.io/awesome-fable-5.2/"


def site_href(path: str, depth: int = 0) -> str:
    """Internal path. `path` has no leading slash, e.g. style.css or w/slug/index.html."""
    path = path.lstrip("/")
    if SITE_BASE:
        return f"{SITE_BASE}/{path}"
    return f"{'../' * depth}{path}"


SITE_NAME = "幻作库"
SITE_TAGLINE = "用 Claude Fable 5.2 做出来、能直接打开玩的作品合集"
# Intro: plain text only — no hyperlinks, no raw URLs (user request t332u)
SITE_INTRO = (
    "幻作库是一份非官方的第三方中文目录，收录社区用 Claude Fable 5.2 做出的浏览器游戏、"
    "3D 场景、网页工具与演示。作品与预览均归原作者所有；本站与 Anthropic、Claude、"
    "Fable 及任何官方产品均无关联。"
)

SECTIONS = [
    ("游戏", "games", "游戏", "🎮"),
    ("3D 场景", "3d", "3D 场景", "🌍"),
    ("网页与工具", "tools", "网页与工具", "🧰"),
    ("视频与动画（附源码）", "animation", "动画与短片", "🎬"),
    ("video-only", "video", "仅视频", "📺"),
]
SECTION_BY_KEY = {k: (slug, label, icon) for k, slug, label, icon in SECTIONS}

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
HTML_A_RE = re.compile(r"<a\b[^>]*>.*?</a>", re.I | re.S)
HTML_TAG_RE = re.compile(r"<[^>]+>")


def strip_links(text: str) -> str:
    """Remove markdown/HTML links and bare URLs from 简介 text; keep plain wording."""
    if not text:
        return ""
    t = MD_LINK_RE.sub(r"\1", text)
    t = HTML_A_RE.sub("", t)
    t = HTML_TAG_RE.sub("", t)
    t = URL_RE.sub("", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" \t\n\r,-–—:")
    return t


def slugify(title: str, wid: int) -> str:
    s = title.lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"[-\s]+", "-", s).strip("-")
    s = s[:60].strip("-") or f"work-{wid}"
    return f"{wid}-{s}" if not s.startswith(str(wid)) else s


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def fmt_likes(n: int | None) -> str:
    if not n:
        return "—"
    if n >= 1000:
        return f"{n/1000:.1f}k".replace(".0k", "k")
    return str(n)


def load_works() -> list[dict]:
    works = json.loads(DATA.read_text(encoding="utf-8"))
    used_slugs: set[str] = set()
    out = []
    for w in works:
        title = (w.get("title_zh") or w.get("title") or "").strip()
        title_en = (w.get("title") or "").strip()
        desc = strip_links((w.get("description_zh") or "").strip())
        if not desc:
            desc = strip_links((w.get("description") or "").strip())
        section = w.get("section") or "video-only"
        slug_base = slugify(w.get("title") or title, w["id"])
        slug = slug_base
        i = 2
        while slug in used_slugs:
            slug = f"{slug_base}-{i}"
            i += 1
        used_slugs.add(slug)

        preview = w.get("preview") or ""
        if preview.startswith("assets/"):
            preview_web = preview  # site/assets -> ../assets via symlink
        elif preview.startswith("http"):
            preview_web = "assets/no-preview.svg"
        else:
            preview_web = preview or "assets/no-preview.svg"

        slug_info = SECTION_BY_KEY.get(section, ("video", "其他", "📁"))
        out.append(
            {
                "id": w["id"],
                "slug": slug,
                "section": section,
                "section_slug": slug_info[0],
                "section_label": slug_info[1],
                "section_icon": slug_info[2],
                "title": title or title_en or f"作品 {w['id']}",
                "title_en": title_en,
                "description": desc,
                "author": (w.get("author") or "unknown").lstrip("@"),
                "url": w.get("url") or "",
                "post": w.get("post") or "",
                "likes": int(w.get("likes") or 0),
                "added": w.get("added") or "",
                "preview": preview_web,
                "extra_links": w.get("extra_links") or [],
                "videos": w.get("videos") or [],
                "live": section != "video-only" and bool(w.get("url")),
            }
        )
    return out


def base_page(
    title: str,
    body: str,
    *,
    active: str = "",
    description: str = "",
    depth: int = 0,
    extra_head: str = "",
) -> str:
    desc = strip_links(description) or SITE_INTRO
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <link rel="stylesheet" href="{esc(site_href('style.css', depth))}">
  {extra_head}
</head>
<body>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="{esc(site_href('index.html', depth))}">
        <span class="brand-mark">幻</span>
        <span class="brand-text">
          <strong>{SITE_NAME}</strong>
          <small>非官方 · 第三方目录</small>
        </span>
      </a>
      <nav class="nav" aria-label="主导航">
      {nav_html(active, depth)}
      </nav>
    </div>
  </header>
  <main class="wrap">
{body}
  </main>
  <footer class="site-footer">
    <div class="wrap">
      <p>{esc(SITE_NAME)}是非官方第三方中文目录，与 Anthropic、Claude、Fable 无关联。作品与预览版权归原作者。</p>
      <p>数据来源于社区公开索引（CC0）。静态站通过 GitHub Pages 发布，未绑定自定义域名。</p>
      <p>更多 Fable 5.2 作品与同款 Skill：<a href="https://skilloop.dev/zh/ai-video/fable-5-2" rel="noopener noreferrer">Skilloop</a></p>
    </div>
  </footer>
  <script src="{esc(site_href('app.js', depth))}"></script>
</body>
</html>
"""


def nav_html(active: str = "", depth: int = 0) -> str:
    items = [("index", "首页", "index.html")]
    for _k, slug, label, icon in SECTIONS:
        items.append((slug, f"{icon} {label}", f"{slug}/index.html"))
    items.append(("about", "关于", "about.html"))
    parts = []
    for key, label, href in items:
        cls = ' class="active"' if key == active else ""
        parts.append(f'<a href="{esc(site_href(href, depth))}"{cls}>{esc(label)}</a>')
    return "\n      ".join(parts)


def card_html(w: dict, depth: int = 0) -> str:
    img = site_href(w["preview"], depth)
    href = site_href(f"w/{w['slug']}/index.html", depth)
    work_link = w["url"] or w["post"] or href
    title_html = (
        f'<a class="card-title" href="{esc(work_link)}" rel="noopener noreferrer" target="_blank">{esc(w["title"])}</a>'
        if (w["url"] or w["post"])
        else f'<a class="card-title" href="{esc(href)}">{esc(w["title"])}</a>'
    )
    desc = esc(w["description"]) if w["description"] else ""
    return f"""
<article class="card" data-q="{esc((w['title'] + ' ' + w['title_en'] + ' ' + w['author'] + ' ' + w['description'] + ' ' + w['section_label']).lower())}">
  <a class="card-media" href="{esc(href)}">
    <img src="{esc(img)}" alt="" loading="lazy" width="480" height="270">
  </a>
  <div class="card-body">
    <div class="meta">
      <span class="pill">{esc(w["section_label"])}</span>
      <span>@{esc(w["author"])}</span>
      <span>♥ {esc(fmt_likes(w["likes"]))}</span>
    </div>
    <h3>{title_html}</h3>
    {f'<p class="desc">{desc}</p>' if desc else ''}
    <a class="more" href="{esc(href)}">详情</a>
  </div>
</article>"""


def build() -> None:
    works = load_works()
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    (SITE / "w").mkdir()
    for _k, slug, _label, _icon in SECTIONS:
        (SITE / slug).mkdir()

    # Local preview: symlink assets (the Pages workflow copies them into the artifact).
    assets_link = SITE / "assets"
    if assets_link.exists() or assets_link.is_symlink():
        if assets_link.is_dir() and not assets_link.is_symlink():
            shutil.rmtree(assets_link)
        else:
            assets_link.unlink()
    assets_link.symlink_to(Path("..") / "assets")
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    counts = Counter(w["section"] for w in works)
    live = sum(1 for w in works if w["live"])
    video_only = sum(1 for w in works if w["section"] == "video-only")
    authors = len({w["author"] for w in works})

    # CSS
    (SITE / "style.css").write_text(CSS, encoding="utf-8")
    (SITE / "app.js").write_text(JS, encoding="utf-8")

    # Homepage
    top = sorted(works, key=lambda x: x["likes"], reverse=True)[:12]
    recent = sorted(works, key=lambda x: (x["added"], x["id"]), reverse=True)[:12]
    cat_blocks = []
    for key, slug, label, icon in SECTIONS:
        n = counts.get(key, 0)
        cat_blocks.append(
            f'<a class="cat" href="{esc(site_href(slug + "/index.html"))}"><span>{icon}</span><b>{esc(label)}</b><em>{n}</em></a>'
        )

    home_body = f"""
    <section class="hero">
      <p class="eyebrow">非官方 · 第三方 · 中文优先</p>
      <h1>{SITE_NAME}</h1>
      <p class="tagline">{esc(SITE_TAGLINE)}</p>
      <p class="intro">{esc(SITE_INTRO)}</p>
      <div class="stats">
        <div><b>{len(works)}</b><span>条目</span></div>
        <div><b>{live}</b><span>可打开作品</span></div>
        <div><b>{video_only}</b><span>仅视频</span></div>
        <div><b>{authors}</b><span>创作者</span></div>
      </div>
      <label class="search-wrap">
        <span class="sr-only">搜索</span>
        <input type="search" id="q" class="search" placeholder="搜索标题、作者或简介…" autocomplete="off">
      </label>
    </section>
    <section class="cats">{"".join(cat_blocks)}</section>
    <section>
      <div class="section-head"><h2>最受欢迎</h2></div>
      <div class="grid" id="top-grid">{"".join(card_html(w) for w in top)}</div>
    </section>
    <section>
      <div class="section-head"><h2>最近收录</h2></div>
      <div class="grid">{"".join(card_html(w) for w in recent)}</div>
    </section>
    <section>
      <div class="section-head"><h2>全部作品</h2><span class="muted">共 {len(works)} 条，可搜索</span></div>
      <div class="grid" id="all-grid">{"".join(card_html(w) for w in sorted(works, key=lambda x: x["likes"], reverse=True))}</div>
      <p class="empty" id="empty" hidden>没有匹配的作品。</p>
    </section>
"""
    (SITE / "index.html").write_text(
        base_page(f"{SITE_NAME} — {SITE_TAGLINE}", home_body, active="index", description=SITE_INTRO),
        encoding="utf-8",
    )

    # Category pages
    for key, slug, label, icon in SECTIONS:
        subset = [w for w in works if w["section"] == key]
        subset.sort(key=lambda x: x["likes"], reverse=True)
        body = f"""
    <section class="page-head">
      <p class="eyebrow"><a href="{esc(site_href("index.html", 1))}">首页</a> / {esc(label)}</p>
      <h1>{icon} {esc(label)}</h1>
      <p class="intro">共 {len(subset)} 条。标题可跳转到原作；下方简介为纯文本，不含链接。</p>
      <label class="search-wrap">
        <span class="sr-only">搜索</span>
        <input type="search" class="search" placeholder="在本分类中搜索…" autocomplete="off">
      </label>
    </section>
    <div class="grid" id="all-grid">{"".join(card_html(w, depth=1) for w in subset)}</div>
    <p class="empty" id="empty" hidden>没有匹配的作品。</p>
"""
        (SITE / slug / "index.html").write_text(
            base_page(
                f"{label} — {SITE_NAME}",
                body,
                active=slug,
                description=f"{SITE_NAME}的{label}分类，共 {len(subset)} 条。",
                depth=1,
            ),
            encoding="utf-8",
        )

    # Work pages
    by_author: dict[str, list] = {}
    for w in works:
        by_author.setdefault(w["author"], []).append(w)

    for w in works:
        others = [x for x in by_author[w["author"]] if x["id"] != w["id"]][:6]
        same = [
            x
            for x in works
            if x["section"] == w["section"] and x["id"] != w["id"]
        ]
        same = sorted(same, key=lambda x: x["likes"], reverse=True)[:6]

        actions = []
        if w["url"]:
            actions.append(
                f'<a class="btn primary" href="{esc(w["url"])}" rel="noopener noreferrer" target="_blank">打开作品</a>'
            )
        if w["post"]:
            actions.append(
                f'<a class="btn" href="{esc(w["post"])}" rel="noopener noreferrer" target="_blank">原帖</a>'
            )
        # extra_links may be list of strings like "label url" or dicts
        for item in w["extra_links"] or []:
            if isinstance(item, dict):
                label = item.get("label") or item.get("title") or "相关链接"
                url = item.get("url") or ""
            elif isinstance(item, str):
                parts = item.rsplit(" ", 1)
                if len(parts) == 2 and parts[1].startswith("http"):
                    label, url = parts[0], parts[1]
                elif item.startswith("http"):
                    label, url = "相关链接", item
                else:
                    continue
            else:
                continue
            if url:
                actions.append(
                    f'<a class="btn ghost" href="{esc(url)}" rel="noopener noreferrer" target="_blank">{esc(label)}</a>'
                )

        desc_block = (
            f'<section class="panel"><h2>简介</h2><p class="desc-lg">{esc(w["description"])}</p></section>'
            if w["description"]
            else '<section class="panel"><h2>简介</h2><p class="muted">暂无中文简介，也没有可用的纯文本说明。</p></section>'
        )

        more_author = (
            f'<section><div class="section-head"><h2>同一作者</h2></div><div class="grid">{"".join(card_html(x, 2) for x in others)}</div></section>'
            if others
            else ""
        )
        more_sec = (
            f'<section><div class="section-head"><h2>同分类</h2></div><div class="grid">{"".join(card_html(x, 2) for x in same)}</div></section>'
            if same
            else ""
        )

        title_line = (
            f'<h1><a href="{esc(w["url"])}" rel="noopener noreferrer" target="_blank">{esc(w["title"])}</a></h1>'
            if w["url"]
            else f"<h1>{esc(w['title'])}</h1>"
        )
        en_line = (
            f'<p class="muted">{esc(w["title_en"])}</p>'
            if w["title_en"] and w["title_en"] != w["title"]
            else ""
        )

        body = f"""
    <section class="page-head work-head">
      <p class="eyebrow"><a href="{esc(site_href("index.html", 2))}">首页</a> / <a href="{esc(site_href(w["section_slug"] + "/index.html", 2))}">{esc(w["section_label"])}</a></p>
      {title_line}
      {en_line}
      <div class="meta large">
        <span class="pill">{esc(w["section_label"])}</span>
        <span>@{esc(w["author"])}</span>
        <span>♥ {esc(fmt_likes(w["likes"]))}</span>
        {f'<span>收录 {esc(w["added"])}</span>' if w["added"] else ""}
      </div>
      <div class="actions">{"".join(actions)}</div>
    </section>
    <div class="work-layout">
      <figure class="preview">
        <img src="{esc(site_href(w["preview"], 2))}" alt="{esc(w["title"])} 预览">
      </figure>
      {desc_block}
      <section class="panel notice">
        <h2>说明</h2>
        <p>本页仅作索引与预览。作品、视频与 GIF 预览归原作者所有。{SITE_NAME}是非官方第三方目录，与 Anthropic、Claude、Fable 无关联，也不提供付费提示词或下载。</p>
      </section>
    </div>
    {more_author}
    {more_sec}
"""
        page_dir = SITE / "w" / w["slug"]
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(
            base_page(
                f"{w['title']} — {SITE_NAME}",
                body,
                active=w["section_slug"],
                description=w["description"] or f"{w['title']}，作者 @{w['author']}",
                depth=2,
            ),
            encoding="utf-8",
        )

    # About
    about_body = f"""
    <section class="page-head">
      <p class="eyebrow"><a href="{esc(site_href("index.html"))}">首页</a> / 关于</p>
      <h1>关于 {SITE_NAME}</h1>
      <p class="intro">{esc(SITE_INTRO)}</p>
    </section>
    <section class="panel prose">
      <h2>我们做什么</h2>
      <p>整理并展示社区已经公开发布、可在浏览器打开或观看的 Fable 5.2 作品，提供中文分类、搜索与详情页，方便中文用户浏览。</p>
      <h2>我们不做什么</h2>
      <ul>
        <li>不冒充 Anthropic、Claude 或 Fable 官方</li>
        <li>不出售或转售提示词包</li>
        <li>不托管原作本体，只保留低分辨率预览并链回作者发布页</li>
      </ul>
      <h2>数据与许可</h2>
      <p>条目数据来自社区公开的 CC0 索引。列表结构本身可自由使用；各作品版权仍归原作者。作者若希望下架预览或条目，可通过本仓库 Issue 说明。</p>
      <h2>线上预览</h2>
      <p>站点发布在 GitHub Pages 默认地址，未绑定自定义域名：</p>
      <p><a href="{esc(PAGES_URL)}">{esc(PAGES_URL)}</a></p>
      <h2>本地预览</h2>
      <p>在仓库根目录执行下方命令后，用浏览器打开提示的地址即可。</p>
      <pre>python3 scripts/build_site.py
cd site &amp;&amp; python3 -m http.server 8765</pre>
    </section>
"""
    (SITE / "about.html").write_text(
        base_page(f"关于 — {SITE_NAME}", about_body, active="about", description=SITE_INTRO),
        encoding="utf-8",
    )

    # search data helper already via data-q attributes
    print(f"Built {len(works)} works → {SITE}")


CSS = r"""
:root {
  --bg: #0b1020;
  --panel: #121a2f;
  --panel-2: #18233d;
  --text: #eef2ff;
  --muted: #9aa6c3;
  --line: rgba(255,255,255,.08);
  --brand: #7c6cff;
  --brand-2: #46d6c7;
  --warn: #ffb454;
  --radius: 18px;
  --shadow: 0 18px 50px rgba(0,0,0,.35);
  --font: "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: var(--font);
  color: var(--text);
  background:
    radial-gradient(1200px 600px at 10% -10%, rgba(124,108,255,.25), transparent 55%),
    radial-gradient(900px 500px at 90% 0%, rgba(70,214,199,.18), transparent 50%),
    var(--bg);
  min-height: 100vh;
  line-height: 1.6;
}
a { color: #c8c2ff; text-decoration: none; }
a:hover { color: #fff; }
.wrap { width: min(1120px, calc(100% - 2rem)); margin: 0 auto; }
.site-header {
  position: sticky; top: 0; z-index: 20;
  backdrop-filter: blur(14px);
  background: rgba(11,16,32,.78);
  border-bottom: 1px solid var(--line);
}
.header-inner {
  display: flex; align-items: center; justify-content: space-between;
  gap: 1rem; padding: .9rem 0; flex-wrap: wrap;
}
.brand { display: flex; align-items: center; gap: .75rem; color: var(--text); }
.brand-mark {
  width: 2.4rem; height: 2.4rem; border-radius: 12px;
  display: grid; place-items: center; font-weight: 800;
  background: linear-gradient(135deg, var(--brand), var(--brand-2));
  color: #0b1020;
}
.brand-text { display: flex; flex-direction: column; line-height: 1.15; }
.brand-text strong { font-size: 1.05rem; }
.brand-text small { color: var(--muted); font-size: .75rem; }
.nav { display: flex; flex-wrap: wrap; gap: .35rem .7rem; }
.nav a {
  color: var(--muted); font-size: .92rem; padding: .35rem .55rem;
  border-radius: 999px;
}
.nav a:hover, .nav a.active { color: var(--text); background: rgba(255,255,255,.06); }
.hero, .page-head { padding: 2.2rem 0 1rem; }
.eyebrow { color: var(--muted); text-transform: none; letter-spacing: .02em; margin: 0 0 .6rem; }
h1 { font-size: clamp(1.8rem, 4vw, 2.6rem); line-height: 1.2; margin: 0 0 .6rem; }
h2 { font-size: 1.25rem; margin: 0; }
.tagline { font-size: 1.1rem; color: #d7ddf5; margin: 0 0 .8rem; }
.intro { color: var(--muted); max-width: 46rem; margin: 0 0 1.2rem; }
.stats {
  display: grid; grid-template-columns: repeat(4, minmax(0,1fr));
  gap: .75rem; margin: 1.2rem 0 1.4rem;
}
.stats div, .cat, .panel, .card {
  background: linear-gradient(180deg, rgba(255,255,255,.03), transparent 40%), var(--panel);
  border: 1px solid var(--line); border-radius: var(--radius);
}
.stats div { padding: 1rem; text-align: center; }
.stats b { display: block; font-size: 1.4rem; }
.stats span { color: var(--muted); font-size: .85rem; }
.search-wrap { display: block; margin: 1rem 0 0; }
.search {
  width: 100%; border-radius: 999px; border: 1px solid var(--line);
  background: var(--panel-2); color: var(--text);
  padding: .95rem 1.2rem; font-size: 1rem; outline: none;
}
.search:focus { border-color: rgba(124,108,255,.7); box-shadow: 0 0 0 3px rgba(124,108,255,.18); }
.cats {
  display: grid; grid-template-columns: repeat(5, minmax(0,1fr));
  gap: .75rem; margin: 1.5rem 0 2rem;
}
.cat {
  padding: 1rem; display: flex; flex-direction: column; gap: .35rem;
  color: var(--text); transition: transform .15s ease, border-color .15s;
}
.cat:hover { transform: translateY(-2px); border-color: rgba(124,108,255,.45); color: #fff; }
.cat span { font-size: 1.2rem; }
.cat em { color: var(--muted); font-style: normal; }
.section-head {
  display: flex; align-items: baseline; justify-content: space-between;
  gap: 1rem; margin: 1.5rem 0 .9rem;
}
.muted { color: var(--muted); }
.grid {
  display: grid; grid-template-columns: repeat(3, minmax(0,1fr));
  gap: 1rem; margin-bottom: 2rem;
}
.card { overflow: hidden; box-shadow: var(--shadow); display: flex; flex-direction: column; }
.card-media { display: block; aspect-ratio: 16/10; background: #000; }
.card-media img { width: 100%; height: 100%; object-fit: cover; display: block; }
.card-body { padding: 1rem 1rem 1.1rem; display: flex; flex-direction: column; gap: .45rem; flex: 1; }
.card h3 { margin: 0; font-size: 1rem; line-height: 1.35; }
.card-title { color: var(--text); }
.desc { color: var(--muted); font-size: .9rem; margin: 0; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.desc-lg { color: #d5dcf3; margin: 0; white-space: pre-wrap; }
.meta { display: flex; flex-wrap: wrap; gap: .45rem .7rem; color: var(--muted); font-size: .82rem; }
.meta.large { margin: .8rem 0 1rem; font-size: .92rem; }
.pill {
  background: rgba(124,108,255,.16); color: #d9d4ff;
  border: 1px solid rgba(124,108,255,.28);
  border-radius: 999px; padding: .1rem .55rem;
}
.more { color: var(--brand-2); font-size: .9rem; margin-top: auto; }
.actions { display: flex; flex-wrap: wrap; gap: .6rem; margin: .4rem 0 1rem; }
.btn {
  display: inline-flex; align-items: center; justify-content: center;
  padding: .7rem 1rem; border-radius: 999px; border: 1px solid var(--line);
  background: var(--panel-2); color: var(--text); font-weight: 600;
}
.btn.primary { background: linear-gradient(135deg, var(--brand), #5a8cff); border: none; color: white; }
.btn.ghost { background: transparent; }
.work-layout { display: grid; gap: 1rem; margin-bottom: 2rem; }
.preview {
  margin: 0; border-radius: var(--radius); overflow: hidden;
  border: 1px solid var(--line); background: #000;
}
.preview img { width: 100%; display: block; max-height: 520px; object-fit: contain; background: #000; }
.panel { padding: 1.1rem 1.2rem; }
.panel.notice { border-color: rgba(255,180,84,.28); }
.prose ul { padding-left: 1.2rem; color: var(--muted); }
.prose pre {
  background: #0a0f1c; border: 1px solid var(--line); border-radius: 12px;
  padding: 1rem; overflow: auto; color: #d7ddf5;
}
.site-footer {
  margin-top: 2rem; border-top: 1px solid var(--line);
  padding: 1.5rem 0 2.5rem; color: var(--muted); font-size: .9rem;
}
.empty { text-align: center; color: var(--muted); padding: 2rem 0 3rem; }
.sr-only {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0;
}
.card.is-hidden { display: none; }
@media (max-width: 960px) {
  .grid, .cats { grid-template-columns: repeat(2, minmax(0,1fr)); }
  .stats { grid-template-columns: repeat(2, minmax(0,1fr)); }
}
@media (max-width: 640px) {
  .grid, .cats { grid-template-columns: 1fr; }
  .nav { width: 100%; }
}
"""

JS = r"""
(function () {
  function bindSearch(input, grid) {
    if (!input || !grid) return;
    var empty = document.getElementById("empty");
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".card"));
    input.addEventListener("input", function () {
      var q = (input.value || "").trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (card) {
        var hay = card.getAttribute("data-q") || "";
        var ok = !q || hay.indexOf(q) !== -1;
        card.classList.toggle("is-hidden", !ok);
        if (ok) shown += 1;
      });
      if (empty) empty.hidden = shown !== 0;
    });
  }
  var inputs = document.querySelectorAll("input.search");
  inputs.forEach(function (input) {
    var section = input.closest("section") || document;
    var grid = document.getElementById("all-grid") || section.parentElement.querySelector(".grid");
    // Prefer the all-grid when present on homepage / category
    grid = document.getElementById("all-grid") || grid;
    bindSearch(input, grid);
  });
})();
"""


if __name__ == "__main__":
    build()
