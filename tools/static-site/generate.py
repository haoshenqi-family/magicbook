#!/usr/bin/env python3
"""Build a static browser for the Halo “得到” category."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import unicodedata
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import markdown
import requests


DEFAULT_BASE_URL = "https://note.haoshenqi.top"
DEFAULT_CATEGORY = "de-dao"
DEFAULT_AUDIO_BASE = "https://minio.haoshenqi.top/dedao-mp3"
DEFAULT_SITE_URL = "https://dedao.haoshenqi.top"


@dataclass(frozen=True)
class Post:
    name: str
    title: str
    slug: str
    permalink: str
    publish_time: str
    modify_time: str
    series_name: str
    series_title: str
    audio_url: str
    content: str

    @property
    def filename(self) -> str:
        digest = hashlib.sha256(self.name.encode("utf-8")).hexdigest()[:12]
        return f"posts/{urllib.parse.quote(self.slug, safe='')}-{digest}.html"

    def to_card(self) -> dict[str, str]:
        return {
            "title": self.title,
            "url": self.filename,
            "series": self.series_title,
            "date": self.publish_time[:10],
            "audio": self.audio_url,
        }


class HaloStaticClient:
    def __init__(self, base_url: str, timeout: float = 30.0, cache_dir: Path | None = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.cache_dir = cache_dir
        self.session = requests.Session()

    def _get(self, path: str, params: dict[str, int | str] | None = None) -> dict:
        response = self.session.get(
            self.base_url + path, params=params, timeout=self.timeout
        )
        response.raise_for_status()
        return response.json()

    def _cache_path(self, key: str) -> Path:
        return self.cache_dir / "posts" / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def categories(self) -> list[dict]:
        return self._get(
            "/apis/api.content.halo.run/v1alpha1/categories",
            {"page": 1, "size": 1000},
        ).get("items", [])

    def posts(self) -> list[dict]:
        page = 1
        items: list[dict] = []
        while True:
            payload = self._get(
                "/apis/api.content.halo.run/v1alpha1/posts",
                {"page": page, "size": 1000},
            )
            page_items = payload.get("items", [])
            items.extend(page_items)
            if page * 1000 >= int(payload.get("total") or 0) or not page_items:
                return items
            page += 1

    def detail(self, name: str, refresh: bool = False) -> dict:
        cache_path = self._cache_path(name)
        if cache_path.exists() and not refresh:
            return json.loads(cache_path.read_text(encoding="utf-8"))
        payload = self._get(f"/apis/api.content.halo.run/v1alpha1/posts/{name}")
        if self.cache_dir is not None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(
                json.dumps(payload, ensure_ascii=False), encoding="utf-8"
            )
        return payload


class StaticSiteBuilder:
    def __init__(
        self,
        output_dir: Path,
        base_url: str = DEFAULT_BASE_URL,
        category_slug: str = DEFAULT_CATEGORY,
        audio_base: str = DEFAULT_AUDIO_BASE,
        site_url: str = DEFAULT_SITE_URL,
        cache_dir: Path | None = None,
    ):
        self.output_dir = output_dir
        self.client = HaloStaticClient(base_url, cache_dir=cache_dir)
        self.category_slug = category_slug
        self.audio_base = audio_base.rstrip("/")
        self.site_url = site_url.rstrip("/")
        self.assets = self._load_assets()

    @staticmethod
    def _load_assets() -> dict[str, str]:
        assets_dir = Path(__file__).parent / "assets"
        return {
            path.name: path.read_text(encoding="utf-8")
            for path in assets_dir.glob("*")
            if path.is_file()
        }

    @staticmethod
    def _series_sort_key(name: str) -> tuple[int, str]:
        match = re.search(r"-(\d+)$", name)
        return (int(match.group(1)) if match else 0, name)

    def discover(self) -> tuple[dict, list[dict]]:
        categories = self.client.categories()
        root = next(
            (item for item in categories if item["spec"]["slug"] == self.category_slug),
            None,
        )
        if root is None:
            raise ValueError(f"Halo category not found: {self.category_slug}")
        root_name = root["metadata"]["name"]
        children = {
            item["metadata"]["name"]: item
            for item in categories
            if item.get("spec", {}).get("parent") == root_name
        }
        series: list[dict] = []
        for name, item in children.items():
            posts = [
                post
                for post in self.raw_posts
                if any(category.get("metadata", {}).get("name") == name
                       for category in post.get("categories", []))
            ]
            if not posts:
                continue
            series.append({
                "name": name,
                "slug": item["spec"]["slug"],
                "title": item["spec"]["displayName"],
                "posts": sorted(
                    posts,
                    key=lambda post: self._series_sort_key(post["metadata"]["name"]),
                ),
            })
        series.sort(key=lambda item: item["title"])
        return root, series

    @staticmethod
    def audio_url(audio_base: str, series_title: str, title: str) -> str:
        encoded_series = urllib.parse.quote(series_title, safe="")
        encoded_title = urllib.parse.quote(title, safe="")
        return f"{audio_base.rstrip('/')}/{encoded_series}/{encoded_title}.mp3"

    @staticmethod
    def render_markdown(content: str) -> str:
        rendered = markdown.markdown(
            content,
            extensions=["extra", "sane_lists", "fenced_code", "tables", "toc"],
            output_format="html5",
        )
        return rendered

    def build(self, limit: int | None = None, refresh: bool = False) -> dict:
        self.raw_posts = self.client.posts()
        _, series = self.discover()
        all_posts = [post for item in series for post in item["posts"]]
        if limit is not None:
            selected_series = [item for item in series if item["posts"]]
            selected_series[0]["posts"] = selected_series[0]["posts"][:limit]
            series = selected_series[:1]
            all_posts = [post for item in series for post in item["posts"]]

        posts = []
        for raw in all_posts:
            detail = self.client.detail(raw["metadata"]["name"], refresh=refresh)
            category_titles = [
                category["spec"]["displayName"]
                for category in detail.get("categories", [])
                if category["spec"]["displayName"] != "得到"
            ]
            series_title = category_titles[0] if category_titles else "得到"
            spec = detail["spec"]
            posts.append(Post(
                name=detail["metadata"]["name"],
                title=spec["title"],
                slug=spec["slug"],
                permalink=detail.get("status", {}).get("permalink", ""),
                publish_time=spec.get("publishTime") or "",
                modify_time=detail.get("status", {}).get("lastModifyTime") or "",
                series_name=next(
                    (category["metadata"]["name"] for category in detail.get("categories", [])
                     if category["metadata"]["name"] != self.category_slug),
                    "",
                ),
                series_title=series_title,
                audio_url=self.audio_url(self.audio_base, series_title, spec["title"]),
                content=detail["content"]["raw"],
            ))

        if self.output_dir.exists():
            shutil.rmtree(self.output_dir)
        (self.output_dir / "posts").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "assets").mkdir(parents=True, exist_ok=True)
        for name, content in self.assets.items():
            (self.output_dir / "assets" / name).write_text(content, encoding="utf-8")

        series_order = {
            item["title"]: order for order, item in enumerate(series)
        }
        ordered_posts = sorted(
            posts,
            key=lambda item: (
                series_order.get(item.series_title, len(series_order)),
                item.series_name,
                catalog_order(item),
                item.name,
            ),
        )
        section_break_names = {
            "category-xiong-yi-shu-yuan-40": "2600",
            "category-xiong-yi-shu-yuan-59": "2601",
            "category-xiong-yi-shu-yuan-332": "6001",
        }
        render_posts = sorted(
            posts,
            key=lambda post: (
                series_order.get(post.series_title, len(series_order)),
                post.series_name,
                (
                    (0, f"{float(section_break_names[post.name]):08.3f}")
                    if post.name in section_break_names
                    else catalog_order(post)
                ),
                post.name,
            ),
        )
        ordered_posts = render_posts
        for post in ordered_posts:
            path = self.output_dir / post.filename
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                self.render_post(post, posts), encoding="utf-8"
            )
        for series_item in series:
            series_posts = posts_in_series(ordered_posts, series_item["title"])
            filename = f"posts/series-{series_item['name']}.html"
            (self.output_dir / filename).write_text(
                self.render_series(series_item["title"], series_posts),
                encoding="utf-8",
            )

        cards = [post.to_card() for post in ordered_posts]
        manifest = {
            "siteUrl": self.site_url,
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "category": self.category_slug,
            "series": [
                {
                    "name": item["name"],
                    "title": item["title"],
                    "count": sum(
                        1 for post in posts
                        if post.series_title == item["title"]
                    ),
                }
                for item in series
            ],
            "posts": cards,
        }
        (self.output_dir / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (self.output_dir / "index.html").write_text(
            self.render_index(posts, manifest["series"]), encoding="utf-8"
        )
        (self.output_dir / "search.html").write_text(
            self.render_search(posts), encoding="utf-8"
        )
        (self.output_dir / "404.html").write_text(
            self.render_page("页面不存在", "返回首页", "./index.html"),
            encoding="utf-8",
        )
        return manifest

    @staticmethod
    def _head(title: str, description: str = "", body_class: str = "") -> str:
        return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}">
  <link rel="stylesheet" href="{'..' if body_class == 'post' else '.'}/assets/site.css">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='90'%3E%F0%9F%8E%A7%3C/text%3E%3C/svg%3E">
</head>
<body class="{body_class}">
<header class="site-header"><a class="brand" href="{'..' if body_class == 'post' else '.'}/">得到课程</a>
<nav><a href="{'..' if body_class == 'post' else '.'}/search.html">搜索</a></nav></header>
<main class="{body_class}-main">"""

    @staticmethod
    def _foot() -> str:
        return "</main><footer class=\"site-footer\">由 Halo 公开内容静态生成</footer></body></html>"

    def render_index(self, posts: list[Post], series: list[dict]) -> str:
        cards = "".join(
            f'<article class="card"><div><span class="series">{html.escape(post.series_title)}</span>'
            f'<h2><a href="{post.filename}">{html.escape(post.title)}</a></h2></div>'
            f'<time>{html.escape(post.publish_time[:10])}</time></article>'
            for post in posts[:8]
        )
        series_html = "".join(
            f'<a class="series-card" href="posts/{urllib.parse.quote("series-" + item["name"] + ".html", safe="")}">'
            f'<span>{html.escape(item["title"])}</span><small>{item["count"]} 讲</small></a>'
            for item in series
        )
        return f"""{self._head("得到课程", "Halo 得到分类的静态阅读与音频站")}
<section class="hero"><p class="eyebrow">静态阅读室</p><h1>得到课程</h1><p>保留原文与课程音频，可离线浏览。</p></section>
<section class="series-grid">{series_html}</section>
<section><div class="section-head"><h2>最新更新</h2><a href="./search.html">搜索全部课程</a></div><div class="cards">{''.join(cards)}</div></section>
{self._foot()}"""

    def render_search(self, posts: list[Post]) -> str:
        index = json.dumps([post.to_card() for post in posts], ensure_ascii=False)
        return f"""{self._head("搜索课程")}
<section class="hero"><h1>搜索课程</h1><p>按标题、系列或日期查找课程内容。</p></section>
<section><label class="search-label"><input id="q" type="search" placeholder="输入标题或系列" autocomplete="off"></label><div id="results" class="cards"></div></section>
<script id="search-index" type="application/json">{index}</script>
<script src="./assets/site.js"></script>
{self._foot()}"""

    @staticmethod
    def render_series(title: str, posts: list[Post]) -> str:
        rows = "".join(
            f'<article class="lesson-row"><a class="lesson-title" href="{post.filename.rsplit("/", 1)[-1]}">{html.escape(post.title)}</a>'
            f'<time>{html.escape(post.publish_time[:10])}</time></article>'
            for post in posts
        )
        return f"""{StaticSiteBuilder._head(title, title + "课程目录")}
<section class="hero"><a class="back-link" href="../index.html">返回课程库</a><h1>{html.escape(title)}</h1><p>{len(posts)} 讲 · 每讲保留原文与音频入口</p></section>
<section><div class="lesson-list">{rows}</div></section>
{StaticSiteBuilder._foot()}"""

    def render_post(self, post: Post, posts: list[Post]) -> str:
        position = posts.index(post)
        previous = posts[position - 1] if position else None
        following = posts[position + 1] if position + 1 < len(posts) else None
        body = self.render_markdown(post.content)
        source_url = self.site_url + "/" + post.filename
        audio = (
            f'<div class="audio-shell" data-title="{html.escape(post.title, quote=True)}" '
            f'data-series="{html.escape(post.series_title, quote=True)}" '
            f'data-src="{html.escape(post.audio_url, quote=True)}">'
            '<div class="audio-status">正在加载课程音频…</div></div>'
        )
        nav = []
        if previous:
            nav.append(f'<a href="../{previous.filename}">上一篇</a>')
        nav.append('<a href="../index.html">目录</a>')
        if following:
            nav.append(f'<a href="../{following.filename}">下一篇</a>')
        return f"""{self._head(post.title, post.series_title, "post")}
<article><div class="post-meta"><span>{html.escape(post.series_title)}</span><time>{html.escape(post.publish_time[:10])}</time></div>
<h1>{html.escape(post.title)}</h1>{audio}
<div class="article-body">{body}</div>
<p class="source">原文：<a href="{html.escape(self.client.base_url + post.permalink, quote=True)}">Halo</a></p>
</article><nav class="pager">{''.join(nav)}</nav>
<script data-audio="1" src="../assets/audio.js"></script>
<script id="page-data" type="application/json">{json.dumps({"url": source_url, "title": post.title}, ensure_ascii=False)}</script>
{self._foot()}"""

    def render_page(self, title: str, cta: str, href: str) -> str:
        return f"""{self._head(title)}<section class="empty"><h1>{html.escape(title)}</h1><a href="{href}">{html.escape(cta)}</a></section>{self._foot()}"""


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKC", text).strip().lower()


def posts_in_series(posts: list[Post], series_title: str) -> list[Post]:
    return [post for post in posts if post.series_title == series_title]


def catalog_order(post: Post) -> tuple[int, str]:
    match = re.search(r"(?<![\d.])\d+(?:\.\d+)?", post.title)
    if not match or post.title.startswith("【"):
        return (-1, post.title)
    major, dot, minor = match.group(0).partition(".")
    return (0, f"{int(major):08d}.{int(minor):08d}" if dot else f"{int(major):08d}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("dist/dedao"))
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--category", default=DEFAULT_CATEGORY)
    parser.add_argument("--audio-base", default=DEFAULT_AUDIO_BASE)
    parser.add_argument("--site-url", default=DEFAULT_SITE_URL)
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache/dedao"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--refresh", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    builder = StaticSiteBuilder(
        args.output, args.base_url, args.category, args.audio_base,
        args.site_url, args.cache_dir,
    )
    manifest = builder.build(limit=args.limit, refresh=args.refresh)
    print(f"generated {len(manifest['posts'])} posts -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
