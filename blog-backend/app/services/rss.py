"""RSS 2.0 全文订阅：只读取数据库，不扫描 Markdown 或上传目录。"""

from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from html import escape as html_escape
from html.parser import HTMLParser
import mimetypes
import re
from urllib.parse import quote, urljoin
from uuid import uuid4
from xml.etree import ElementTree as ET

from sqlalchemy import select
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.post import Post
from app.models.profile import Profile
from app.services.friend_exchange import load_exchange_info


BEIJING = timezone(timedelta(hours=8))
FEED_LIMIT = 20
ATOM_NAMESPACE = "http://www.w3.org/2005/Atom"
CONTENT_NAMESPACE = "http://purl.org/rss/1.0/modules/content/"
DC_NAMESPACE = "http://purl.org/dc/elements/1.1/"
MEDIA_NAMESPACE = "http://search.yahoo.com/mrss/"

ET.register_namespace("atom", ATOM_NAMESPACE)
ET.register_namespace("content", CONTENT_NAMESPACE)
ET.register_namespace("dc", DC_NAMESPACE)
ET.register_namespace("media", MEDIA_NAMESPACE)

_STRIPPED_TAGS = frozenset({"script", "style", "iframe", "object", "embed", "template", "noscript"})
_VOID_TAGS = frozenset(
    {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
)
_URL_ATTRS = frozenset({"src", "href", "poster"})
_UNSAFE_URL_SCHEMES = ("javascript:", "vbscript:", "data:text/html")


class SummaryParser(HTMLParser):
    """提取可见正文，排除脚本、样式和隐藏模板内容。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template", "noscript"}:
            self.hidden += 1
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "pre", "blockquote"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "template", "noscript"}:
            self.hidden = max(0, self.hidden - 1)
        elif tag in {"p", "div", "li", "pre", "blockquote"}:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


class _RssHtmlSanitizer(HTMLParser):
    """清洗正文 HTML 并将站内相对链接/媒体路径补全为绝对 URL，适配 RSS 阅读器渲染。"""

    def __init__(self, site_url: str):
        super().__init__(convert_charrefs=False)
        self.base_url = site_url.rstrip("/") + "/"
        self.parts: list[str] = []
        self.skip_depth = 0

    def _serialize_attrs(self, attrs: list[tuple[str, str | None]]) -> str:
        rendered: list[str] = []
        for raw_name, raw_value in attrs:
            name = raw_name.lower()
            if name.startswith("on"):
                continue
            if raw_value is None:
                rendered.append(f" {name}")
                continue
            value = raw_value.strip()
            if name in _URL_ATTRS:
                resolved = _resolve_content_url(value, self.base_url)
                if resolved is None:
                    continue
                value = resolved
            rendered.append(f' {name}="{html_escape(value, quote=True)}"')
        return "".join(rendered)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        if lower in _STRIPPED_TAGS:
            if lower not in _VOID_TAGS:
                self.skip_depth += 1
            return
        if self.skip_depth:
            return
        attr_text = self._serialize_attrs(attrs)
        self.parts.append(f"<{lower}{attr_text}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        if lower in _STRIPPED_TAGS or self.skip_depth:
            return
        attr_text = self._serialize_attrs(attrs)
        self.parts.append(f"<{lower}{attr_text} />")

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        if lower in _STRIPPED_TAGS:
            if lower not in _VOID_TAGS:
                self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth or lower in _VOID_TAGS:
            return
        self.parts.append(f"</{lower}>")

    def handle_data(self, data: str) -> None:
        if not self.skip_depth:
            self.parts.append(data)

    def handle_entityref(self, name: str) -> None:
        if not self.skip_depth:
            self.parts.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if not self.skip_depth:
            self.parts.append(f"&#{name};")


def _resolve_content_url(raw_url: str, base_url: str) -> str | None:
    """将正文中的站内相对 URL 转为绝对 URL，拒绝不安全脚本协议。"""
    cleaned = raw_url.strip()
    if not cleaned:
        return ""
    lower = cleaned.lower()
    if lower.startswith(_UNSAFE_URL_SCHEMES):
        return None
    if cleaned.startswith("#") or lower.startswith(("mailto:", "tel:", "data:")):
        return cleaned
    return urljoin(base_url, cleaned)


def _resolve_absolute_url(raw_url: str, site_url: str) -> str:
    """将站内相对路径（封面、头像等）转为绝对 HTTP(S) URL；非法协议返回空串。"""
    cleaned = (raw_url or "").strip()
    if not cleaned:
        return ""
    resolved = _resolve_content_url(cleaned, site_url.rstrip("/") + "/")
    if not resolved or not resolved.lower().startswith(("http://", "https://")):
        return ""
    return resolved


def _sanitize_rss_html(content_html: str, site_url: str) -> str:
    """生成可直接嵌入 <content:encoded> 的安全正文 HTML。"""
    if not content_html or not content_html.strip():
        return ""
    sanitizer = _RssHtmlSanitizer(site_url)
    sanitizer.feed(content_html)
    sanitizer.close()
    return _xml_text("".join(sanitizer.parts).strip())


def _guess_image_mime(url: str) -> str:
    """根据图片 URL 猜测 MIME 类型，缺省返回 image/jpeg。"""
    path = url.split("?", 1)[0].split("#", 1)[0]
    if path.lower().endswith(".webp"):
        return "image/webp"
    if path.lower().endswith(".avif"):
        return "image/avif"
    mime_type, _ = mimetypes.guess_type(path)
    if mime_type and mime_type.startswith("image/"):
        return mime_type
    return "image/jpeg"


def _utc(value: datetime) -> datetime:
    """SQLite 返回的无时区创建时间按 UTC 解释。"""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _publication_time(post: RowMapping) -> datetime:
    """历史年月日按北京时间解释，非法或空日期回退到创建时间。"""
    value = (post["date"] or "").strip()
    if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", value):
        try:
            return datetime(*map(int, value.split("-")), tzinfo=BEIJING)
        except ValueError:
            pass
    return _utc(post["created_at"])


def _xml_text(value: str) -> str:
    """过滤 XML 1.0 不支持的控制字符，其余转义交给序列化器。"""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", value)


def _element(parent: ET.Element, name: str, text: str) -> ET.Element:
    child = ET.SubElement(parent, name)
    child.text = _xml_text(text)
    return child


def _summary(content: str) -> str:
    parser = SummaryParser()
    parser.feed(content)
    return re.sub(r"\s+", " ", "".join(parser.parts)).strip()[:200]


def _collect_categories(category: str | None, tags: object) -> list[str]:
    """合并主分类与文章标签并保持顺序去重。"""
    seen: set[str] = set()
    ordered: list[str] = []
    candidates: list[str] = []
    if isinstance(category, str) and category.strip():
        candidates.append(category.strip())
    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and tag.strip():
                candidates.append(tag.strip())
    for label in candidates:
        if label not in seen:
            seen.add(label)
            ordered.append(label)
    return ordered


def _escape_cdata(text: str) -> str:
    """安全包裹 CDATA，若正文包含 `]]>` 则按 XML 规范拆分为相邻 CDATA 段。"""
    return f"<![CDATA[{text.replace(']]>', ']]]]><![CDATA[>')}]]>"


async def build_rss(db: AsyncSession, *, self_path: str = "/api/v1/rss.xml") -> bytes:
    """生成最近 20 篇公开博文的全文 RSS 2.0 订阅源。"""
    result = await db.execute(
        select(
            Post.id,
            Post.slug,
            Post.title,
            Post.description,
            Post.date,
            Post.cover_url,
            Post.category,
            Post.tags,
            Post.created_at,
            Post.updated_at,
        ).where(Post.is_draft.is_(False))
    )
    # 先比较真实时间，兼容不补零和无效历史日期；此处不受置顶状态影响。
    posts = sorted(
        result.mappings().all(),
        key=lambda post: (_publication_time(post), _utc(post["created_at"]), post["id"]),
        reverse=True,
    )[:FEED_LIMIT]

    post_ids = [post["id"] for post in posts]
    bodies: dict[int, str] = {}
    if post_ids:
        body_result = await db.execute(select(Post.id, Post.content_html).where(Post.id.in_(post_ids)))
        bodies = {post_id: content_html or "" for post_id, content_html in body_result.all()}

    info = await load_exchange_info(db)
    profile_row = (await db.execute(select(Profile.name, Profile.avatar_url).where(Profile.id == 1))).first()

    site_url = settings.FRONTEND_URL.rstrip("/")
    site_title = (info.name.strip() if info else "") or "Starlitn'blog"
    site_description = (info.bio.strip() if info else "") or "分享技术、生活和思考的个人博客"
    author_name = ((profile_row[0] or "").strip() if profile_row else "") or site_title
    raw_avatar = (info.avatar.strip() if info and info.avatar else "") or (
        (profile_row[1] or "").strip() if profile_row else ""
    )
    site_avatar_url = _resolve_absolute_url(raw_avatar, site_url)
    normalized_self_path = "/" + self_path.lstrip("/")

    root = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(root, "channel")
    _element(channel, "title", site_title)
    _element(channel, "link", site_url + "/")
    _element(channel, "description", site_description)
    _element(channel, "language", "zh-cn")
    _element(channel, "ttl", "5")
    _element(channel, "generator", "Starlit Blog")
    ET.SubElement(
        channel,
        f"{{{ATOM_NAMESPACE}}}link",
        {
            "href": site_url + normalized_self_path,
            "rel": "self",
            "type": "application/rss+xml",
        },
    )
    if site_avatar_url:
        image_el = ET.SubElement(channel, "image")
        _element(image_el, "url", site_avatar_url)
        _element(image_el, "title", site_title)
        _element(image_el, "link", site_url + "/")
    if posts:
        _element(channel, "lastBuildDate", format_datetime(max(_utc(post["updated_at"]) for post in posts)))

    cdata_placeholders: dict[str, str] = {}
    for post in posts:
        item = ET.SubElement(channel, "item")
        raw_html = bodies.get(post["id"], "")
        _element(item, "title", post["title"])
        _element(item, "link", site_url + "/post/" + quote(post["slug"], safe=""))
        guid = _element(item, "guid", f"{site_url}/rss/posts/{post['id']}/{_utc(post['created_at']).isoformat()}")
        guid.set("isPermaLink", "false")
        _element(item, "pubDate", format_datetime(_publication_time(post)))
        _element(item, f"{{{DC_NAMESPACE}}}creator", author_name)
        _element(item, "description", (post["description"] or "").strip() or _summary(raw_html))

        sanitized_html = _sanitize_rss_html(raw_html, site_url)
        if sanitized_html:
            token = f"__RSS_CDATA_{uuid4().hex}__"
            cdata_placeholders[token] = _escape_cdata(sanitized_html)
            _element(item, f"{{{CONTENT_NAMESPACE}}}encoded", token)

        for label in _collect_categories(post["category"], post["tags"]):
            _element(item, "category", label)

        cover_url = _resolve_absolute_url(post["cover_url"], site_url)
        if cover_url:
            ET.SubElement(
                item,
                f"{{{MEDIA_NAMESPACE}}}content",
                {
                    "url": cover_url,
                    "medium": "image",
                    "type": _guess_image_mime(cover_url),
                },
            )

    ET.indent(root, space="  ")
    xml_text = ET.tostring(root, encoding="unicode", xml_declaration=True)
    # 避免 ElementTree 同时输出重复的 xmlns 声明（已在根属性显式提供标准前缀）。
    for token, cdata in cdata_placeholders.items():
        xml_text = xml_text.replace(token, cdata, 1)
    return xml_text.encode("utf-8")
