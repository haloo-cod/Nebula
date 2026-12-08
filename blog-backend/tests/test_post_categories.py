"""博文分类汇总接口与分类空白规范化测试。"""

import pytest

from app.models.post import Post
from tests.test_friend_snapshot import friend_env  # noqa: F401


@pytest.mark.asyncio
async def test_post_categories_sorted_deduplicated_and_respects_drafts(friend_env):
    env = friend_env
    async with env.sessions() as db:
        db.add_all([
            Post(slug="p1", title="技术1", date="2026-10-01", category="技术", is_draft=False),
            Post(slug="p2", title="技术2", date="2026-10-02", category=" 技术 ", is_draft=False),
            Post(slug="p3", title="生活1", date="2026-10-03", category="生活", is_draft=False),
            Post(slug="p4", title="动漫1", date="2026-10-04", category="动漫", is_draft=False),
            Post(slug="p5", title="空分类", date="2026-10-05", category="   ", is_draft=False),
            Post(slug="p6", title="草稿专属", date="2026-10-06", category="草稿分类", is_draft=True),
        ])
        await db.commit()

    # 匿名访问仅返回已发布文章的分类：按篇数降序、同篇数按名称升序
    public_resp = await env.client.get("/api/v1/posts/categories")
    assert public_resp.status_code == 200
    assert public_resp.json() == ["技术", "动漫", "生活"]

    # 匿名或普通用户请求 include_drafts=true 返回 403
    anon_drafts = await env.client.get("/api/v1/posts/categories?include_drafts=true")
    assert anon_drafts.status_code == 403
    user_drafts = await env.client.get(
        "/api/v1/posts/categories?include_drafts=true",
        headers=env.headers["a"],
    )
    assert user_drafts.status_code == 403

    # 管理员带 include_drafts=true 可看到草稿中的分类
    admin_drafts = await env.client.get(
        "/api/v1/posts/categories?include_drafts=true",
        headers=env.headers["admin"],
    )
    assert admin_drafts.status_code == 200
    assert admin_drafts.json() == ["技术", "动漫", "生活", "草稿分类"]


@pytest.mark.asyncio
async def test_create_and_update_post_trims_category(friend_env):
    env = friend_env
    created = await env.client.post(
        "/api/v1/posts",
        headers=env.headers["admin"],
        json={
            "slug": "cat-trim-post",
            "title": "分类去空格测试",
            "date": "2026-11-01",
            "category": "  随笔  ",
            "content_md": "正文",
        },
    )
    assert created.status_code == 201
    assert created.json()["category"] == "随笔"

    updated = await env.client.put(
        "/api/v1/posts/cat-trim-post",
        headers=env.headers["admin"],
        json={"category": "  技术笔记  "},
    )
    assert updated.status_code == 200
    assert updated.json()["category"] == "技术笔记"

    cats = (await env.client.get("/api/v1/posts/categories")).json()
    assert "技术笔记" in cats
    assert "随笔" not in cats
