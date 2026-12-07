# 幻作库

非官方的第三方中文目录，收录社区用 Claude Fable 5.2 做出的浏览器游戏、3D 场景、网页工具与演示。作品与预览均归原作者所有；本项目与 Anthropic、Claude、Fable 及任何官方产品均无关联。

当前工作名：**幻作库**（可随时更换）。界面默认中文。

## 本地预览

本仓库**未启用** GitHub Pages，也未绑定域名。在本地查看静态站：

```bash
python3 scripts/build_site.py
cd site && python3 -m http.server 8765
```

浏览器打开 `http://127.0.0.1:8765/`。

## 目录里有什么

- `data/works.json`：作品条目（标题、中英文简介、作者、链接、点赞、预览路径等）
- `assets/gifs/`：低分辨率 GIF 预览
- `scripts/build_site.py`：生成中文静态站到 `site/`
- `site/`：生成结果（首页、分类、作品详情、关于）

简介字段在站点中会去除 Markdown / HTML 链接与裸 URL，只保留纯文本。作品**标题**仍可跳转到原作页面。

## 明确不做的事

- 不冒充官方，不使用「Fable List」等原站产品名作为本站品牌
- 不出售或转售提示词包，不接入第三方支付导流
- 不托管作品本体，只做索引与预览

## 数据与许可

条目列表数据结构来自社区公开的 CC0 索引（上游仓库：`fengyiqicoder/awesome-fable-5.2`）。列表本身可自由使用；各作品、视频与预览版权仍归原作者。作者若希望下架预览或条目，请开 Issue 说明。

本仓库许可证见 [LICENSE](LICENSE)（CC0 1.0）。

## 投稿

见 [CONTRIBUTING.md](CONTRIBUTING.md)。
