# Microservice Module: models_social.py
# Chứa định nghĩa cấu trúc cơ sở dữ liệu (Database Models) dành cho phần cộng đồng. File này quản lý các bảng lưu trữ bài đăng chia sẻ của người dùng, điểm kinh nghiệm (XP), huy hiệu (Badges), bảng xếp hạng, hoặc lịch sử nhật ký thám hiểm thực địa (Field Journal).
#
# Service này chạy bằng psycopg3 (SQL thuần), không dùng ORM, nên "model" tại đây gồm 2 phần:
#   1) Pydantic models mô tả shape của từng bảng trong schema community.* — dùng để typing,
#      validate dữ liệu và tài liệu hóa schema.
#   2) Helper row -> dict dùng chung: gọi sau cur.execute(...) để có dict đã serialize
#      (UUID -> str, datetime -> ISO-8601, key camelCase theo style API).
#      Các route posts/admin/journal/support import helper này thay vì khai báo lại.
#
# Nguồn schema: infrastructure/postgres/sql/01_create_schema_v1_2.sql,
#               03_xp_levels.sql, 06_admin_workflows.sql, 07_support_tickets.sql.
from __future__ import annotations

import re
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

# Tên schema chứa toàn bộ bảng của microservice này.
SCHEMA = "community"

# Tên bảng đầy đủ ("community.posts") — dùng cho câu SQL động/ghi chú.
TABLE_POSTS = f"{SCHEMA}.posts"
TABLE_POST_MEDIA = f"{SCHEMA}.post_media"
TABLE_COMMENTS = f"{SCHEMA}.comments"
TABLE_POST_REACTIONS = f"{SCHEMA}.post_reactions"
TABLE_FIELD_JOURNALS = f"{SCHEMA}.field_journals"
TABLE_JOURNAL_ENTRIES = f"{SCHEMA}.journal_entries"
TABLE_EVENTS = f"{SCHEMA}.events"
TABLE_EVENT_PARTICIPANTS = f"{SCHEMA}.event_participants"
TABLE_BADGES = f"{SCHEMA}.badges"
TABLE_USER_BADGES = f"{SCHEMA}.user_badges"
TABLE_XP_TRANSACTIONS = f"{SCHEMA}.xp_transactions"
TABLE_CONSERVATION_CHALLENGES = f"{SCHEMA}.conservation_challenges"
TABLE_CHALLENGE_PARTICIPANTS = f"{SCHEMA}.challenge_participants"
TABLE_USER_XP = f"{SCHEMA}.user_xp"
TABLE_LEVEL_THRESHOLDS = f"{SCHEMA}.level_thresholds"
TABLE_CONTENT_REPORTS = f"{SCHEMA}.content_reports"
TABLE_SUPPORT_TICKETS = f"{SCHEMA}.support_tickets"
TABLE_SUPPORT_TICKET_MESSAGES = f"{SCHEMA}.support_ticket_messages"
VIEW_LEADERBOARD_TOP = f"{SCHEMA}.v_leaderboard_top"


# ---------------------------------------------------------------------------
# Row -> dict helpers (dùng chung cho mọi route psycopg trong service)
# ---------------------------------------------------------------------------

_CAMEL_RE = re.compile(r"_([a-z])")


def snake_to_camel(name: str) -> str:
    """`moderation_reason` -> `moderationReason` (đổi tên cột DB sang key API)."""
    return _CAMEL_RE.sub(lambda m: m.group(1).upper(), name)


def serialize_value(value: Any) -> Any:
    """UUID -> str, datetime/date -> ISO-8601, Decimal -> float.

    FastAPI không json được UUID/Decimal nên bắt buộc serialize trước khi trả response.
    """
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):  # datetime là subclass của date -> kiểm tra trước
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def row_to_dict(cursor: Any, row: tuple | list, *, camel: bool = True) -> dict[str, Any]:
    """Chuyển 1 dòng kết quả thành dict đã serialize.

    cursor phải vừa execute xong (cursor.description còn giá trị).
    camel=True  -> key camelCase (style API của posts/admin/support).
    camel=False -> giữ nguyên snake_case (style của journals).
    """
    data: dict[str, Any] = {}
    for column, value in zip(cursor.description or (), row):
        name = getattr(column, "name", None) or column[0]
        data[snake_to_camel(name) if camel else name] = serialize_value(value)
    return data


def rows_to_list(cursor: Any, *, camel: bool = True) -> list[dict[str, Any]]:
    """Chuyển toàn bộ cur.fetchall() thành list[dict] đã serialize."""
    return [row_to_dict(cursor, row, camel=camel) for row in cursor.fetchall()]


def row_to_dict_snake(cursor: Any, row: tuple | list) -> dict[str, Any]:
    """row_to_dict với key snake_case (giữ nguyên tên cột DB)."""
    return row_to_dict(cursor, row, camel=False)


def rows_to_list_snake(cursor: Any) -> list[dict[str, Any]]:
    """rows_to_list với key snake_case (giữ nguyên tên cột DB)."""
    return rows_to_list(cursor, camel=False)


# ---------------------------------------------------------------------------
# Pydantic models — shape của từng bảng community.*
# Mọi field đều optional vì route thường SELECT một phần cột
# (RETURNING cụ thể, hoặc JOIN thêm cột bảng khác).
# ---------------------------------------------------------------------------

class RowModel(BaseModel):
    """Mẫu dòng cơ sở: chấp nhận cả key snake_case lẫn camelCase và field lạ từ SQL alias."""

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    @classmethod
    def from_cursor(cls, cursor: Any, row: tuple | list) -> "RowModel":
        """Đóng gói 1 dòng (snake_case) thành model tương ứng."""
        return cls.model_validate(row_to_dict(cursor, row, camel=False))

    @classmethod
    def from_cursor_many(cls, cursor: Any) -> list["RowModel"]:
        return [cls.from_cursor(cursor, r) for r in cursor.fetchall()]


class Post(RowModel):
    """community.posts — bài đăng chia sẻ của người dùng (kèm cột moderation của admin)."""

    id: uuid.UUID | None = None
    author_user_id: uuid.UUID | None = None
    body: str = ""
    visibility: Literal["public", "private", "followers"] = "public"
    status: Literal["active", "hidden", "deleted"] = "active"
    created_at: datetime | None = None
    updated_at: datetime | None = None
    moderation_reason: str | None = None
    moderated_by: str | None = None
    moderated_at: datetime | None = None


class PostMedia(RowModel):
    """community.post_media — ảnh/video đính kèm bài đăng (lưu object_key)."""

    id: uuid.UUID | None = None
    post_id: uuid.UUID | None = None
    object_key: str = ""
    media_type: str = "image"
    sort_order: int = 0
    created_at: datetime | None = None


class Comment(RowModel):
    """community.comments — bình luận (hỗ trợ trả lời qua parent_comment_id)."""

    id: uuid.UUID | None = None
    post_id: uuid.UUID | None = None
    author_user_id: uuid.UUID | None = None
    parent_comment_id: uuid.UUID | None = None
    body: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None
    status: Literal["active", "hidden", "deleted"] = "active"
    moderation_reason: str | None = None
    moderated_by: str | None = None
    moderated_at: datetime | None = None


class PostReaction(RowModel):
    """community.post_reactions — lượt thích/cảm xúc trên bài đăng."""

    id: uuid.UUID | None = None
    post_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    reaction_type: str = "like"
    created_at: datetime | None = None


class FieldJournal(RowModel):
    """community.field_journals — cuốn nhật ký thực địa của một người dùng."""

    id: uuid.UUID | None = None
    owner_user_id: uuid.UUID | None = None
    title: str = ""
    description: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class JournalEntry(RowModel):
    """community.journal_entries — 1 dòng ghi chép (liên kết observation/scan/loài)."""

    id: uuid.UUID | None = None
    journal_id: uuid.UUID | None = None
    observation_id: uuid.UUID | None = None
    scan_id: uuid.UUID | None = None
    species_key: str | None = None
    entry_text: str | None = None
    observed_at: datetime | None = None
    created_at: datetime | None = None


class Event(RowModel):
    """community.events — sự kiện cộng đồng (admin tạo, người dùng tham gia)."""

    id: uuid.UUID | None = None
    created_by_user_id: uuid.UUID | None = None
    title: str = ""
    description: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location_label: str | None = None
    status: Literal["draft", "active", "cancelled"] = "active"
    created_at: datetime | None = None


class EventParticipant(RowModel):
    """community.event_participants — người tham gia sự kiện."""

    id: uuid.UUID | None = None
    event_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    participation_status: str = "registered"
    joined_at: datetime | None = None


class Badge(RowModel):
    """community.badges — danh mục huy hiệu (code unique)."""

    id: uuid.UUID | None = None
    code: str = ""
    name: str = ""
    description: str | None = None
    icon_object_key: str | None = None
    created_at: datetime | None = None


class UserBadge(RowModel):
    """community.user_badges — huy hiệu đã trao cho người dùng (1 user 1 badge 1 loại)."""

    id: uuid.UUID | None = None
    badge_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    awarded_at: datetime | None = None


class XpTransaction(RowModel):
    """community.xp_transactions — sổ cái XP (idempotent theo source_type + source_id)."""

    id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    points: int = 0
    reason_code: str = ""
    source_type: str | None = None
    source_id: uuid.UUID | None = None
    created_at: datetime | None = None


class ConservationChallenge(RowModel):
    """community.conservation_challenges — thử thách bảo tồn (có reward_xp + badge)."""

    id: uuid.UUID | None = None
    title: str = ""
    description: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    reward_xp: int = 0
    status: Literal["draft", "active", "cancelled"] = "active"
    created_at: datetime | None = None
    badge_code: str | None = None


class ChallengeParticipant(RowModel):
    """community.challenge_participants — người tham gia/hoàn thành thử thách."""

    id: uuid.UUID | None = None
    challenge_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    status: str = "active"
    joined_at: datetime | None = None
    completed_at: datetime | None = None


class UserXp(RowModel):
    """community.user_xp — tổng XP/level hiện tại của một người dùng."""

    user_id: uuid.UUID | None = None
    total_xp: int = 0
    level: int = 1
    updated_at: datetime | None = None


class LevelThreshold(RowModel):
    """community.level_thresholds — ngưỡng XP tích lũy cho từng level (dữ liệu hóa)."""

    level: int = 1
    xp_required: int = 0
    badge_code: str | None = None


class ContentReport(RowModel):
    """community.content_reports — đơn báo cáo bài viết/bình luận của người dùng."""

    id: uuid.UUID | None = None
    reporter_user_id: str | None = None
    subject_type: Literal["post", "comment"] = "post"
    subject_id: uuid.UUID | None = None
    reason_code: str = ""
    details: str | None = None
    status: Literal["open", "in_review", "resolved", "dismissed"] = "open"
    assigned_to: str | None = None
    resolution: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SupportTicket(RowModel):
    """community.support_tickets — phiếu hỗ trợ từ người dùng (admin xử lý)."""

    id: uuid.UUID | None = None
    user_id: str | None = None
    subject: str = ""
    message: str = ""
    category: Literal["bug", "account", "feature", "other"] = "other"
    status: Literal["open", "in_progress", "resolved", "closed"] = "open"
    assigned_to: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class SupportTicketMessage(RowModel):
    """community.support_ticket_messages — hội thoại trong phiếu hỗ trợ."""

    id: uuid.UUID | None = None
    ticket_id: uuid.UUID | None = None
    author_user_id: str | None = None
    is_staff: bool = False
    body: str = ""
    created_at: datetime | None = None


class LeaderboardEntry(RowModel):
    """community.v_leaderboard_top — dòng bảng xếp hạng XP (user + display_name + rank)."""

    user_id: uuid.UUID | None = None
    display_name: str | None = None
    total_xp: int = 0
    rank: int = 1
