"""公开 Sitemap 接口。"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.sitemap import build_sitemap


router = APIRouter(tags=["站点地图"])


@router.get("/sitemap.xml", response_class=Response, responses={200: {"content": {"application/xml": {}}}})
async def get_sitemap(db: AsyncSession = Depends(get_db)) -> Response:
    """动态生成全站公开页面与文章的 sitemap.xml，缓存五分钟。"""
    return Response(
        await build_sitemap(db),
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=300"},
    )
