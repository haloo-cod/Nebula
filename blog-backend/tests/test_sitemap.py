"""动态 sitemap.xml 生成、中文 slug 编码、草稿隔离与根路径挂载测试。"""

from datetime import datetime, timezone
from urllib.parse import quote
from xml.etree import ElementTree as ET

import pytest

from app.config import settings
from app.models.gallery import GalleryProject
from app.models.post import Post
from app.services.sitemap import SITEMAP_NAMESPACE
from tests.test_friend_snapshot import friend_env  # noqa: F401


@pytest.mark.asyncio
async def test_sitemap_includes_public_pages_encoded_chinese_slugs_and_excludes_drafts(friend_env, monkeypatch):
    env = friend_env
    monkeypatch.setattr(settings, "SITEMAP_BASE_URL", "https://starlitn.top/")

    async with env.sessions() as db:
        db.add_all([
            Post(
                slug="第一篇博文",
                title="第一篇博文",
                date="2026-07-20",
                is_draft=False,
                updated_at=datetime(2026, 10, 29, 8, 0, tzinfo=timezone.utc),
            ),
            Post(
                slug="secret-draft",
                title="未发布草稿",
                date="2026-12-09",
                is_draft=True,
            ),
            GalleryProject(
                slug="液态玻璃-demo",
                title="液态玻璃",
                updated_at=datetime(2026, 11, 5, 12, 0, tzinfo=timezone.utc),
            ),
        ])
        await db.commit()

    resp = await env.client.get("/api/v1/sitemap.xml")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/xml; charset=utf-8"
    assert resp.headers["cache-control"] == "public, max-age=300"

    root = ET.fromstring(resp.content)
    assert root.tag == f"{{{SITEMAP_NAMESPACE}}}urlset"
    locs = [el.text for el in root.findall(f"{{{SITEMAP_NAMESPACE}}}url/{{{SITEMAP_NAMESPACE}}}loc")]

    assert "https://starlitn.top/" in locs
    assert "https://starlitn.top/blog" in locs
    assert "https://starlitn.top/about" in locs
    assert f"https://starlitn.top/post/{quote('第一篇博文', safe='')}" in locs
    assert f"https://starlitn.top/gallery/project/{quote('液态玻璃-demo', safe='')}" in locs
    assert not any("secret-draft" in (loc or "") for loc in locs)
    assert not any("/admin" in (loc or "") for loc in locs)

    # 验证 app.main 已直接挂载根路径 /sitemap.xml
    from app.main import app as main_app

    assert any(getattr(route, "path", None) == "/sitemap.xml" for route in main_app.routes)
