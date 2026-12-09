"""动态 Sitemap 0.9 生成：只读取数据库公开内容，支持中文 slug 百分号编码。"""

from datetime import datetime, timezone
import re
from urllib.parse import quote
from xml.etree import ElementTree as ET

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.gallery import GalleryProject
from app.models.post import Post


SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", SITEMAP_NAMESPACE)

_STATIC_PAGES: tuple[tuple[str, str, str], ...] = (
    ("/", "daily", "1.0"),
    ("/blog", "daily", "0.9"),
    ("/archive", "weekly", "0.7"),
    ("/archive/tree", "weekly", "0.6"),
    ("/gallery", "weekly", "0.8"),
    ("/images", "weekly", "0.7"),
    ("/moments", "daily", "0.7"),
    ("/books", "weekly", "0.7"),
    ("/friends", "monthly", "0.6"),
    ("/treasure", "monthly", "0.6"),
    ("/about", "monthly", "0.6"),
)


def _format_lastmod(dt: datetime | None, fallback_date: str = "") -> str:
    """将数据库时间或文章日期格式化为 Sitemap 标准 YYYY-MM-DD。"""
    if dt is not None:
        utc_dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        return utc_dt.strftime("%Y-%m-%d")
    cleaned = (fallback_date or "").strip()
    match = re.fullmatch(r"(\d{4})[-.](\d{1,2})[-.](\d{1,2})", cleaned)
    if match:
        year, month, day = match.groups()
        return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
    return ""


def _add_url(
    urlset: ET.Element,
    loc: str,
    *,
    lastmod: str = "",
    changefreq: str = "",
    priority: str = "",
) -> None:
    url_el = ET.SubElement(urlset, f"{{{SITEMAP_NAMESPACE}}}url")
    loc_el = ET.SubElement(url_el, f"{{{SITEMAP_NAMESPACE}}}loc")
    loc_el.text = loc
    if lastmod:
        mod_el = ET.SubElement(url_el, f"{{{SITEMAP_NAMESPACE}}}lastmod")
        mod_el.text = lastmod
    if changefreq:
        freq_el = ET.SubElement(url_el, f"{{{SITEMAP_NAMESPACE}}}changefreq")
        freq_el.text = changefreq
    if priority:
        prio_el = ET.SubElement(url_el, f"{{{SITEMAP_NAMESPACE}}}priority")
        prio_el.text = priority


async def build_sitemap(db: AsyncSession) -> bytes:
    """生成全站公开页面、已发布博文和展览项目的标准 sitemap.xml。"""
    base_url = (settings.SITEMAP_BASE_URL or settings.FRONTEND_URL).strip().rstrip("/")

    post_rows = (
        await db.execute(
            select(Post.slug, Post.date, Post.updated_at, Post.created_at)
            .where(Post.is_draft.is_(False))
            .order_by(Post.updated_at.desc(), Post.id.desc())
        )
    ).all()

    project_rows = (
        await db.execute(
            select(GalleryProject.slug, GalleryProject.updated_at, GalleryProject.created_at).order_by(
                GalleryProject.updated_at.desc(), GalleryProject.id.desc()
            )
        )
    ).all()

    all_times = [row.updated_at or row.created_at for row in post_rows if (row.updated_at or row.created_at)] + [
        row.updated_at or row.created_at for row in project_rows if (row.updated_at or row.created_at)
    ]
    latest_site_mod = _format_lastmod(max(all_times)) if all_times else ""

    urlset = ET.Element(f"{{{SITEMAP_NAMESPACE}}}urlset")

    for path, changefreq, priority in _STATIC_PAGES:
        _add_url(
            urlset,
            f"{base_url}{path}",
            lastmod=latest_site_mod if path in {"/", "/blog", "/archive", "/gallery"} else "",
            changefreq=changefreq,
            priority=priority,
        )

    for row in post_rows:
        slug = (row.slug or "").strip()
        if not slug:
            continue
        _add_url(
            urlset,
            f"{base_url}/post/{quote(slug, safe='')}",
            lastmod=_format_lastmod(row.updated_at or row.created_at, row.date or ""),
            changefreq="monthly",
            priority="0.8",
        )

    for row in project_rows:
        slug = (row.slug or "").strip()
        if not slug:
            continue
        _add_url(
            urlset,
            f"{base_url}/gallery/project/{quote(slug, safe='')}",
            lastmod=_format_lastmod(row.updated_at or row.created_at),
            changefreq="monthly",
            priority="0.7",
        )

    ET.indent(urlset, space="  ")
    return ET.tostring(urlset, encoding="utf-8", xml_declaration=True)
