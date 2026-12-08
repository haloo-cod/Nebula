"""站点全局配置 service（基于已有 site_config 键值表，无需新增数据表）。"""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.site_config import SiteConfig
from app.schemas.site import SiteFooterConfig


SITE_FOOTER_CONFIG_KEY = "site_footer"


async def load_site_footer_config(db: AsyncSession) -> SiteFooterConfig:
    """读取首页页脚与建站日期配置；缺失或损坏时回退默认值。"""
    result = await db.execute(select(SiteConfig).where(SiteConfig.key == SITE_FOOTER_CONFIG_KEY))
    record = result.scalar_one_or_none()
    if not record or not record.value:
        return SiteFooterConfig()
    try:
        return SiteFooterConfig.model_validate(json.loads(record.value))
    except (ValueError, TypeError):
        return SiteFooterConfig()


async def save_site_footer_config(db: AsyncSession, payload: SiteFooterConfig) -> SiteFooterConfig:
    """保存首页页脚与建站日期配置到 site_config 表。"""
    serialized = json.dumps(payload.model_dump(), ensure_ascii=False)
    result = await db.execute(select(SiteConfig).where(SiteConfig.key == SITE_FOOTER_CONFIG_KEY))
    record = result.scalar_one_or_none()
    if record:
        record.value = serialized
        if not record.description:
            record.description = "首页页脚文案、备案信息与建站存活时间配置"
    else:
        db.add(
            SiteConfig(
                key=SITE_FOOTER_CONFIG_KEY,
                value=serialized,
                description="首页页脚文案、备案信息与建站存活时间配置",
            )
        )
    await db.commit()
    return payload
