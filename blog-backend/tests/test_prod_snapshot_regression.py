"""基于生产环境去敏数据库副本的端到端回归测试（绝不修改原快照文件）。"""

from pathlib import Path
import re
import shutil
import sqlite3
from xml.etree import ElementTree as ET

from fastapi import FastAPI, Response
import httpx
import pytest
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.deps import get_current_user, get_optional_current_user
from app.api.v1.router import router as v1_router
from app.config import settings
from app.database import get_db
from app.services.rss import ATOM_NAMESPACE, CONTENT_NAMESPACE, DC_NAMESPACE, MEDIA_NAMESPACE, build_rss
from app.services.schema_migration import migrate_existing_schema
from app.services.sitemap import SITEMAP_NAMESPACE, build_sitemap
from types import SimpleNamespace


REPO_ROOT = Path(__file__).resolve().parents[2]
PROD_SNAPSHOT_DB = REPO_ROOT / "生产环境去敏数据库" / "最新生产去敏感数据" / "blog.db"

pytestmark = pytest.mark.skipif(
    not PROD_SNAPSHOT_DB.is_file(),
    reason="本地无生产去敏数据库快照，跳过快照回归测试",
)


def _snapshot_counts(db_path: Path) -> dict[str, int]:
    conn = sqlite3.connect(db_path)
    try:
        tables = ("posts", "albums", "album_photos", "backgrounds", "uploaded_images", "users", "friends")
        return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}
    finally:
        conn.close()


@pytest.mark.asyncio
async def test_prod_snapshot_migration_rss_albums_categories_and_backgrounds(tmp_path, monkeypatch):
    # 1. 复制去敏库到独立临时目录，避免污染原始快照
    copied_db = tmp_path / "prod_copy.db"
    shutil.copy2(PROD_SNAPSHOT_DB, copied_db)
    before_counts = _snapshot_counts(copied_db)

    monkeypatch.setattr(settings, "FRONTEND_URL", "https://blog.starlitn.top")
    engine = create_async_engine(f"sqlite+aiosqlite:///{copied_db}")
    try:
        # 2. 连续两次执行启动迁移，验证幂等且存量行数零丢失
        await migrate_existing_schema(engine)
        await migrate_existing_schema(engine)
        assert _snapshot_counts(copied_db) == before_counts

        async with engine.connect() as conn:
            album_cols = await conn.run_sync(
                lambda sync_conn: {col["name"] for col in inspect(sync_conn).get_columns("albums")}
            )
            assert "album_date" in album_cols

        sessions = async_sessionmaker(engine, expire_on_commit=False)
        app = FastAPI()
        app.include_router(v1_router)

        @app.get("/rss.xml", response_class=Response)
        async def root_rss():
            async with sessions() as db:
                return Response(
                    await build_rss(db, self_path="/rss.xml"),
                    media_type="application/rss+xml; charset=utf-8",
                    headers={"Cache-Control": "public, max-age=300"},
                )

        @app.get("/sitemap.xml", response_class=Response)
        async def root_sitemap():
            async with sessions() as db:
                return Response(
                    await build_sitemap(db),
                    media_type="application/xml; charset=utf-8",
                    headers={"Cache-Control": "public, max-age=300"},
                )

        async def override_db():
            async with sessions() as db:
                yield db

        app.dependency_overrides[get_db] = override_db

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            # 3. 全文 RSS 验证（/api/v1/rss.xml 与 /rss.xml 均有效）
            for path in ("/api/v1/rss.xml", "/rss.xml"):
                rss_resp = await client.get(path)
                assert rss_resp.status_code == 200
                assert rss_resp.headers["content-type"] == "application/rss+xml; charset=utf-8"
                root = ET.fromstring(rss_resp.content)
                assert root.tag == "rss" and root.attrib["version"] == "2.0"
                assert 'xmlns:content="http://purl.org/rss/1.0/modules/content/"' in rss_resp.text
                channel = root.find("channel")
                assert channel is not None
                assert channel.find(f"{{{ATOM_NAMESPACE}}}link").attrib["href"] == f"https://blog.starlitn.top{path}"
                assert channel.findtext("image/url")
                items = channel.findall("item")
                assert len(items) == 10
                for item in items:
                    assert item.findtext("title")
                    assert item.findtext(f"{{{DC_NAMESPACE}}}creator") == "Starlitn"
                    encoded = item.findtext(f"{{{CONTENT_NAMESPACE}}}encoded") or ""
                    # 确认全文图片已全部绝对化，没有裸站内相对路径 src="/uploads/..."
                    assert 'src="/uploads/' not in encoded
                    assert "<script" not in encoded.lower()
                # 验证带插图的真实生产文章（花生与葱花）图片 URL 已被补全为 https://blog.starlitn.top/uploads/...
                hanser_item = next(i for i in items if i.findtext("title") == "花生与葱花")
                hanser_html = hanser_item.findtext(f"{{{CONTENT_NAMESPACE}}}encoded") or ""
                assert "https://blog.starlitn.top/uploads/images/" in hanser_html
                # 验证带封面的文章输出了 media:content
                media_items = [i for i in items if i.find(f"{{{MEDIA_NAMESPACE}}}content") is not None]
                assert len(media_items) >= 2
                for mi in media_items:
                    media_url = mi.find(f"{{{MEDIA_NAMESPACE}}}content").attrib["url"]
                    assert media_url.startswith("https://")

            # 4. 相册真实照片计数、YYYY.MM.DD 日期回退与按日期重排验证
            albums_resp = await client.get("/api/v1/albums")
            assert albums_resp.status_code == 200
            albums = albums_resp.json()["items"]
            assert len(albums) == 5
            for album in albums:
                assert re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", album["date"])
            # 列表按展示日期倒序
            assert [a["date"] for a in albums] == sorted([a["date"] for a in albums], reverse=True)
            # 生产快照中超过 3 张照片的相册必须返回真实总数，而 preview_photos 保持 <= 3
            by_title = {a["title"]: a for a in albums}
            assert by_title["花生与葱花"]["photo_count"] == 7
            assert len(by_title["花生与葱花"]["preview_photos"]) == 3
            assert by_title["江门"]["photo_count"] == 5
            assert by_title["江门"]["date"] == "2026.10.31"

            # 管理员修改最早相册「杂图」日期为最新后，立刻排到第一位
            fake_admin = SimpleNamespace(id=1, username="admin", is_admin=True)
            app.dependency_overrides[get_current_user] = lambda: fake_admin
            app.dependency_overrides[get_optional_current_user] = lambda: fake_admin
            zatu_id = by_title["杂图"]["id"]
            put_album = await client.put(f"/api/v1/albums/{zatu_id}", json={"date": "2026.12.01"})
            assert put_album.status_code == 200
            assert put_album.json()["date"] == "2026.12.01"
            relisted = (await client.get("/api/v1/albums")).json()["items"]
            assert relisted[0]["title"] == "杂图"
            assert relisted[0]["date"] == "2026.12.01"

            # 5. 文章已有分类汇总验证（公开与含草稿）
            cat_resp = await client.get("/api/v1/posts/categories")
            assert cat_resp.status_code == 200
            categories = cat_resp.json()
            assert "技术" in categories
            assert "生活" in categories
            assert len(categories) == len(set(categories))

            cat_admin_resp = await client.get("/api/v1/posts/categories?include_drafts=true")
            assert cat_admin_resp.status_code == 200
            assert set(categories).issubset(set(cat_admin_resp.json()))

            # 6. 背景列表接口在生产数据下 4 组全正常且无空 URL
            for theme in ("dark", "light"):
                for device in ("desktop", "mobile"):
                    bg_resp = await client.get(f"/api/v1/backgrounds?theme={theme}&device={device}")
                    assert bg_resp.status_code == 200
                    bg_items = bg_resp.json()["items"]
                    assert len(bg_items) > 0
                    assert all((item["url"] or "").strip() for item in bg_items)

            # 7. 动态 sitemap.xml 在生产快照下包含全部公开文章（含中文 slug 编码）且 XML 严格合法
            sm_resp = await client.get("/sitemap.xml")
            assert sm_resp.status_code == 200
            sm_root = ET.fromstring(sm_resp.content)
            sm_locs = [
                el.text for el in sm_root.findall(f"{{{SITEMAP_NAMESPACE}}}url/{{{SITEMAP_NAMESPACE}}}loc")
            ]
            assert "https://starlitn.top/" in sm_locs
            assert all((loc or "").startswith("https://starlitn.top/") for loc in sm_locs)
            assert len([loc for loc in sm_locs if "/post/" in (loc or "")]) == 10
    finally:
        await engine.dispose()
