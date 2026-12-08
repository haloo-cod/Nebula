"""相册自定义日期、按日期倒序排序、照片总数与旧表迁移测试。"""

from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.models.album import Album, AlbumPhoto
from app.models.image import UploadedImage
from app.services.schema_migration import migrate_existing_schema
from tests.test_friend_snapshot import friend_env  # noqa: F401


@pytest.mark.asyncio
async def test_album_date_create_update_clear_and_validation(friend_env):
    env = friend_env

    # 1. 创建时支持 YYYY-MM-DD 并规范化为 YYYY.MM.DD
    created = await env.client.post(
        "/api/v1/albums",
        headers=env.headers["admin"],
        json={"title": "夏日胶片", "date": "2026-07-15"},
    )
    assert created.status_code == 201
    album_data = created.json()
    album_id = album_data["id"]
    assert album_data["date"] == "2026.07.15"

    # 2. 省略 date 时保留原自定义日期
    patched_title = await env.client.put(
        f"/api/v1/albums/{album_id}",
        headers=env.headers["admin"],
        json={"title": "夏日胶片·改"},
    )
    assert patched_title.status_code == 200
    assert patched_title.json()["title"] == "夏日胶片·改"
    assert patched_title.json()["date"] == "2026.07.15"

    # 3. 修改为新的 YYYY.MM.DD 日期
    updated = await env.client.put(
        f"/api/v1/albums/{album_id}",
        headers=env.headers["admin"],
        json={"date": "2025.12.09"},
    )
    assert updated.status_code == 200
    assert updated.json()["date"] == "2025.12.09"

    # 4. 非法日期格式 / 非法日历日期返回 400 且不破坏已有日期
    for bad_date in ("2026.02.30", "2026.10", "invalid-date"):
        bad = await env.client.put(
            f"/api/v1/albums/{album_id}",
            headers=env.headers["admin"],
            json={"date": bad_date},
        )
        assert bad.status_code == 400

    detail = (await env.client.get(f"/api/v1/albums/{album_id}")).json()
    assert detail["date"] == "2025.12.09"

    # 5. 清空自定义日期后回退到 created_at（YYYY.MM.DD）
    cleared = await env.client.put(
        f"/api/v1/albums/{album_id}",
        headers=env.headers["admin"],
        json={"date": ""},
    )
    assert cleared.status_code == 200
    expected_fallback = datetime.fromisoformat(cleared.json()["created_at"]).strftime("%Y.%m.%d")
    assert cleared.json()["date"] == expected_fallback


@pytest.mark.asyncio
async def test_album_list_sorts_by_display_date_desc_and_reports_full_photo_count(friend_env):
    env = friend_env
    async with env.sessions() as db:
        images = [
            UploadedImage(id=100 + i, filename=f"p{i}.jpg", original_name=f"p{i}.jpg", url=f"/uploads/p{i}.jpg")
            for i in range(1, 7)
        ]
        db.add_all(images)
        await db.flush()

        # 旧创建时间但新自定义日期
        album_a = Album(
            title="最早创建但日期最新",
            album_date="2026.11.02",
            created_at=datetime(2026, 1, 10, 10, 0, tzinfo=timezone.utc),
        )
        # 同日期、较早创建
        album_b = Album(
            title="同日早创建",
            album_date="2026.10.20",
            created_at=datetime(2026, 2, 1, 8, 0, tzinfo=timezone.utc),
        )
        # 同日期、较晚创建（未设自定义日期，回退 created_at 为 2026.10.20）
        album_c = Album(
            title="同日晚创建",
            album_date="",
            created_at=datetime(2026, 10, 20, 18, 30, tzinfo=timezone.utc),
        )
        # 日期最早但有 5 张照片
        album_d = Album(
            title="五张照片相册",
            album_date="2025.05.01",
            created_at=datetime(2026, 10, 25, 12, 0, tzinfo=timezone.utc),
        )
        db.add_all([album_a, album_b, album_c, album_d])
        await db.flush()
        db.add_all(
            [AlbumPhoto(album_id=album_d.id, image_id=100 + i, sort_order=i) for i in range(1, 6)]
        )
        await db.commit()
        album_d_id = album_d.id

    listing = await env.client.get("/api/v1/albums")
    assert listing.status_code == 200
    items = listing.json()["items"]
    assert [item["title"] for item in items] == [
        "最早创建但日期最新",
        "同日晚创建",
        "同日早创建",
        "五张照片相册",
    ]
    assert [item["date"] for item in items] == [
        "2026.11.02",
        "2026.10.20",
        "2026.10.20",
        "2025.05.01",
    ]
    # 超过 3 张照片时：photo_count 为 5，preview_photos 为 3
    five_photo_album = items[-1]
    assert five_photo_album["photo_count"] == 5
    assert len(five_photo_album["preview_photos"]) == 3

    # 修改日期后列表顺序立即变化
    moved = await env.client.put(
        f"/api/v1/albums/{album_d_id}",
        headers=env.headers["admin"],
        json={"date": "2026.12.01"},
    )
    assert moved.status_code == 200
    relisted = (await env.client.get("/api/v1/albums")).json()["items"]
    assert relisted[0]["title"] == "五张照片相册"
    assert relisted[0]["date"] == "2026.12.01"


@pytest.mark.asyncio
async def test_migrate_existing_schema_adds_album_date_column(tmp_path):
    db_file = tmp_path / "legacy_albums.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}")
    try:
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    """
                    CREATE TABLE albums (
                        id INTEGER NOT NULL PRIMARY KEY,
                        title VARCHAR(200) NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        orientation VARCHAR(20) NOT NULL DEFAULT 'portrait',
                        cover_image_id INTEGER,
                        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            )
            await conn.execute(
                text("INSERT INTO albums (id, title) VALUES (1, '旧相册')")
            )

        await migrate_existing_schema(engine)

        async with engine.connect() as conn:
            columns = await conn.run_sync(
                lambda sync_conn: {col["name"] for col in inspect(sync_conn).get_columns("albums")}
            )
            assert "album_date" in columns
            value = await conn.scalar(text("SELECT album_date FROM albums WHERE id = 1"))
            assert value == ""
    finally:
        await engine.dispose()
