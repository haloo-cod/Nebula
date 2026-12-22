"""站点全局配置路由 — 公开读取页脚配置 + 管理员更新。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.database import get_db
from app.models.user import User
from app.schemas.site import SiteFooterConfig
from app.services.site_config import load_site_footer_config, save_site_footer_config


router = APIRouter(prefix="/site", tags=["站点配置"])


@router.get("/footer", response_model=SiteFooterConfig)
async def get_site_footer(db: AsyncSession = Depends(get_db)):
    """获取首页页脚与建站运行时间配置（公开接口）。"""
    return await load_site_footer_config(db)


@router.put("/footer", response_model=SiteFooterConfig)
async def update_site_footer(
    payload: SiteFooterConfig,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """更新首页页脚与建站运行时间配置（管理员）。"""
    return await save_site_footer_config(db, payload)
