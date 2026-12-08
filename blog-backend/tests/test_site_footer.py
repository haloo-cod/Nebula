"""站点页脚与建站运行时间配置 API 测试。"""

import pytest

from tests.test_friend_snapshot import friend_env  # noqa: F401


@pytest.mark.asyncio
async def test_site_footer_defaults_update_and_permissions(friend_env):
    env = friend_env

    # 1. 未配置时返回默认值
    initial = await env.client.get("/api/v1/site/footer")
    assert initial.status_code == 200
    assert initial.json() == {
        "launch_date": "2026-07-20",
        "copyright_text": "Starlitn'blog",
        "footer_note": "在星夜里记录技术与生活",
        "icp_number": "",
        "icp_url": "https://beian.miit.gov.cn/",
        "police_record": "",
        "police_url": "",
    }

    # 2. 匿名或普通用户不可修改
    payload = {
        "launch_date": "2026.07.20",
        "copyright_text": "  Starlitn'blog  ",
        "footer_note": "  慢慢写，慢慢走  ",
        "icp_number": "粤ICP备2026000001号",
        "icp_url": "https://beian.miit.gov.cn/",
        "police_record": "粤公网安备44000000000001号",
        "police_url": "https://beian.mps.gov.cn/",
    }
    assert (await env.client.put("/api/v1/site/footer", json=payload)).status_code == 401
    assert (
        await env.client.put("/api/v1/site/footer", headers=env.headers["a"], json=payload)
    ).status_code == 403

    # 3. 管理员更新并持久化，YYYY.MM.DD 自动归一化为 YYYY-MM-DD
    updated = await env.client.put("/api/v1/site/footer", headers=env.headers["admin"], json=payload)
    assert updated.status_code == 200
    expected = {
        "launch_date": "2026-07-20",
        "copyright_text": "Starlitn'blog",
        "footer_note": "慢慢写，慢慢走",
        "icp_number": "粤ICP备2026000001号",
        "icp_url": "https://beian.miit.gov.cn/",
        "police_record": "粤公网安备44000000000001号",
        "police_url": "https://beian.mps.gov.cn/",
    }
    assert updated.json() == expected
    assert (await env.client.get("/api/v1/site/footer")).json() == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad_fields",
    [
        {"launch_date": "2026-02-30"},
        {"launch_date": "not-a-date"},
        {"icp_url": "javascript:alert(1)"},
        {"police_url": "ftp://example.com"},
    ],
)
async def test_site_footer_rejects_invalid_date_and_urls(friend_env, bad_fields):
    env = friend_env
    resp = await env.client.put(
        "/api/v1/site/footer",
        headers=env.headers["admin"],
        json=bad_fields,
    )
    assert resp.status_code == 422
