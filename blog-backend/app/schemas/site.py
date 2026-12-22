"""站点全局配置相关 Pydantic schemas。"""

from datetime import datetime
import re
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


_DATE_RE = re.compile(r"^\d{4}[-.]\d{2}[-.]\d{2}$")


def _validate_optional_http_url(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        return ""
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("链接必须是有效的 http:// 或 https:// 地址")
    return cleaned


class SiteFooterConfig(BaseModel):
    """首页页脚文案、备案号与建站存活计时配置。"""

    launch_date: str = Field(default="2026-07-20", max_length=20)
    copyright_text: str = Field(default="Starlitn'blog", max_length=120)
    footer_note: str = Field(default="在星夜里记录技术与生活", max_length=160)
    icp_number: str = Field(default="", max_length=80)
    icp_url: str = Field(default="https://beian.miit.gov.cn/", max_length=300)
    police_record: str = Field(default="", max_length=80)
    police_url: str = Field(default="", max_length=300)

    @field_validator("launch_date")
    @classmethod
    def validate_launch_date(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            return "2026-07-20"
        if not _DATE_RE.fullmatch(cleaned):
            raise ValueError("建站日期格式无效，请使用 YYYY-MM-DD")
        normalized = cleaned.replace(".", "-")
        try:
            datetime.strptime(normalized, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("建站日期无效，请检查年月日") from exc
        return normalized

    @field_validator("copyright_text", "footer_note", "icp_number", "police_record")
    @classmethod
    def trim_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("icp_url", "police_url")
    @classmethod
    def validate_urls(cls, value: str) -> str:
        return _validate_optional_http_url(value)
