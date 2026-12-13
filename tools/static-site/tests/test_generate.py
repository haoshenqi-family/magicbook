import json
import re

import pytest

from generate import Post, StaticSiteBuilder, catalog_order


@pytest.fixture
def raw_posts():
    return [
        {
            "metadata": {"name": "category-course-2"},
            "categories": [{"metadata": {"name": "category-course"}}],
        },
        {
            "metadata": {"name": "category-course-10"},
            "categories": [{"metadata": {"name": "category-course"}}],
        },
        {
            "metadata": {"name": "other-1"},
            "categories": [{"metadata": {"name": "other"}}],
        },
    ]


@pytest.fixture
def categories():
    return [
        {"metadata": {"name": "dedao"}, "spec": {"slug": "de-dao", "displayName": "得到"}},
        {"metadata": {"name": "category-course"}, "spec": {"parent": "dedao", "slug": "course", "displayName": "课程"}},
        {"metadata": {"name": "orphan"}, "spec": {"parent": "other", "slug": "orphan", "displayName": "孤儿"}},
    ]


def test_audio_url_preserves_unicode_and_spaces():
    assert StaticSiteBuilder.audio_url("https://audio.example/", "佛学 50讲", "第 1 课/上") == (
        "https://audio.example/%E4%BD%9B%E5%AD%A6%2050%E8%AE%B2/"
        "%E7%AC%AC%201%20%E8%AF%BE%2F%E4%B8%8A.mp3"
    )


def test_series_sorts_numeric_names(raw_posts, categories):
    builder = StaticSiteBuilder.__new__(StaticSiteBuilder)
    builder.category_slug = "de-dao"
    builder.client = type("Client", (), {"categories": lambda self: categories})()
    builder.raw_posts = raw_posts
    _, series = builder.discover()
    assert [item["metadata"]["name"] for item in series[0]["posts"]] == [
        "category-course-2", "category-course-10"
    ]


def test_post_fields_are_stable():
    post = Post(
        name="category-course-1", title="第一课", slug="lesson-1", permalink="/?p=x",
        publish_time="2026-01-02T03:04:05Z", modify_time="2026-01-03T00:00:00Z",
        series_name="category-course", series_title="课程", audio_url="https://audio/x.mp3",
        content="# 第一课",
    )
    assert post.filename.startswith("posts/lesson-1-")
    assert post.to_card() == {
        "title": "第一课", "url": post.filename, "series": "课程",
        "date": "2026-01-02", "audio": "https://audio/x.mp3",
    }


def test_series_page_links_are_relative_to_posts_directory():
    post = Post(
        name="category-course-1", title="第一课", slug="lesson-1", permalink="/?p=x",
        publish_time="2026-01-02T03:04:05Z", modify_time="2026-01-03T00:00:00Z",
        series_name="category-course", series_title="课程", audio_url="https://audio/x.mp3",
        content="# 第一课",
    )
    page = StaticSiteBuilder.render_series("课程", [post])
    assert 'href="lesson-1-' in page
    assert "1 讲 · 每讲保留原文与音频入口" in page
    assert '<link rel="stylesheet" href="../assets/site.css">' in page
    assert '<body class="series">' in page


def test_post_page_assets_resolve_from_posts_directory():
    post = Post(
        name="category-course-1", title="第一课", slug="lesson-1", permalink="/?p=x",
        publish_time="2026-01-02T03:04:05Z", modify_time="2026-01-03T00:00:00Z",
        series_name="category-course", series_title="课程", audio_url="https://audio/x.mp3",
        content="# 第一课",
    )
    builder = StaticSiteBuilder.__new__(StaticSiteBuilder)
    builder.site_url = "https://dedao.example"
    builder.client = type("Client", (), {"base_url": "https://halo.example"})()
    page = builder.render_post(post, [post])
    assert '<link rel="stylesheet" href="../assets/site.css">' in page
    assert '<a class="brand" href="../">得到课程</a>' in page
    assert 'src="../assets/audio.js"' in page
    assert '<body class="post">' in page


def test_catalog_order_keeps_numbers_and_sections_ordered():
    def make_post(title: str) -> Post:
        return Post(
            name=title, title=title, slug=title, permalink="", publish_time="",
            modify_time="", series_name="category-course", series_title="课程",
            audio_url="", content=title,
        )

    titles = ["10 数字", "2 数字", "3.10 节", "3.2 节", "发刊词"]
    extras = ["【视频课】01", "【视频课】02", "【视频课】10"]
    ordered = sorted(
        [make_post(title) for title in titles + extras],
        key=lambda post: catalog_order(post),
    )
    assert [post.title for post in ordered[3:8]] == [
        "发刊词", "2 数字", "3.2 节", "3.10 节", "10 数字"
    ]
    assert [post.title for post in ordered if post.title.startswith("【")] == extras


