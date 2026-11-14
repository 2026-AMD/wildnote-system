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

# Nạp thành phần cần dùng: re.
import re
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: date, datetime.
from datetime import date, datetime
# Nạp thành phần cần dùng: Decimal.
from decimal import Decimal
# Nạp thành phần cần dùng: Any, Literal.
from typing import Any, Literal

# Nạp thành phần cần dùng: BaseModel, ConfigDict.
from pydantic import BaseModel, ConfigDict

# Tên schema chứa toàn bộ bảng của microservice này.
SCHEMA = "community"

# Tên bảng đầy đủ ("community.posts") — dùng cho câu SQL động/ghi chú.
TABLE_POSTS = f"{SCHEMA}.posts"
# Gán giá trị cho TABLE_POST_MEDIA.
TABLE_POST_MEDIA = f"{SCHEMA}.post_media"
# Gán giá trị cho TABLE_COMMENTS.
TABLE_COMMENTS = f"{SCHEMA}.comments"
# Gán giá trị cho TABLE_POST_REACTIONS.
TABLE_POST_REACTIONS = f"{SCHEMA}.post_reactions"
# Gán giá trị cho TABLE_FIELD_JOURNALS.
TABLE_FIELD_JOURNALS = f"{SCHEMA}.field_journals"
# Gán giá trị cho TABLE_JOURNAL_ENTRIES.
TABLE_JOURNAL_ENTRIES = f"{SCHEMA}.journal_entries"
# Gán giá trị cho TABLE_EVENTS.
TABLE_EVENTS = f"{SCHEMA}.events"
# Gán giá trị cho TABLE_EVENT_PARTICIPANTS.
TABLE_EVENT_PARTICIPANTS = f"{SCHEMA}.event_participants"
# Gán giá trị cho TABLE_BADGES.
TABLE_BADGES = f"{SCHEMA}.badges"
# Gán giá trị cho TABLE_USER_BADGES.
TABLE_USER_BADGES = f"{SCHEMA}.user_badges"
# Gán giá trị cho TABLE_XP_TRANSACTIONS.
TABLE_XP_TRANSACTIONS = f"{SCHEMA}.xp_transactions"
# Gán giá trị cho TABLE_CONSERVATION_CHALLENGES.
TABLE_CONSERVATION_CHALLENGES = f"{SCHEMA}.conservation_challenges"
# Gán giá trị cho TABLE_CHALLENGE_PARTICIPANTS.
TABLE_CHALLENGE_PARTICIPANTS = f"{SCHEMA}.challenge_participants"
# Gán giá trị cho TABLE_USER_XP.
TABLE_USER_XP = f"{SCHEMA}.user_xp"
# Gán giá trị cho TABLE_LEVEL_THRESHOLDS.
TABLE_LEVEL_THRESHOLDS = f"{SCHEMA}.level_thresholds"
# Gán giá trị cho TABLE_CONTENT_REPORTS.
TABLE_CONTENT_REPORTS = f"{SCHEMA}.content_reports"
# Gán giá trị cho TABLE_SUPPORT_TICKETS.
TABLE_SUPPORT_TICKETS = f"{SCHEMA}.support_tickets"
# Gán giá trị cho TABLE_SUPPORT_TICKET_MESSAGES.
TABLE_SUPPORT_TICKET_MESSAGES = f"{SCHEMA}.support_ticket_messages"
# Gán giá trị cho VIEW_LEADERBOARD_TOP.
VIEW_LEADERBOARD_TOP = f"{SCHEMA}.v_leaderboard_top"


# ---------------------------------------------------------------------------
# Row -> dict helpers (dùng chung cho mọi route psycopg trong service)
# ---------------------------------------------------------------------------

# Gán giá trị cho _CAMEL_RE.
_CAMEL_RE = re.compile(r"_([a-z])")


# Định nghĩa hàm snake_to_camel và các bước xử lý của hàm.
def snake_to_camel(name: str) -> str:
    """`moderation_reason` -> `moderationReason` (đổi tên cột DB sang key API)."""
    # Trả kết quả cho nơi gọi hàm.
    return _CAMEL_RE.sub(lambda m: m.group(1).upper(), name)


# Định nghĩa hàm serialize_value và các bước xử lý của hàm.
def serialize_value(value: Any) -> Any:
    """UUID -> str, datetime/date -> ISO-8601, Decimal -> float.

    FastAPI không json được UUID/Decimal nên bắt buộc serialize trước khi trả response.
    """
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if isinstance(value, uuid.UUID):
        # Trả kết quả cho nơi gọi hàm.
        return str(value)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if isinstance(value, datetime):  # datetime là subclass của date -> kiểm tra trước
        # Trả kết quả cho nơi gọi hàm.
        return value.isoformat()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if isinstance(value, date):
        # Trả kết quả cho nơi gọi hàm.
        return value.isoformat()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if isinstance(value, Decimal):
        # Trả kết quả cho nơi gọi hàm.
        return float(value)
    # Trả kết quả cho nơi gọi hàm.
    return value


# Định nghĩa hàm row_to_dict và các bước xử lý của hàm.
def row_to_dict(cursor: Any, row: tuple | list, *, camel: bool = True) -> dict[str, Any]:
    """Chuyển 1 dòng kết quả thành dict đã serialize.

    cursor phải vừa execute xong (cursor.description còn giá trị).
    camel=True  -> key camelCase (style API của posts/admin/support).
    camel=False -> giữ nguyên snake_case (style của journals).
    """
    # Gán giá trị cho data.
    data: dict[str, Any] = {}
    # Duyệt lần lượt các phần tử qua (column, value).
    for column, value in zip(cursor.description or (), row):
        # Gán giá trị cho name.
        name = getattr(column, "name", None) or column[0]
        # Gán giá trị cho data[snake_to_camel(name) if camel else name].
        data[snake_to_camel(name) if camel else name] = serialize_value(value)
    # Trả kết quả cho nơi gọi hàm.
    return data


# Định nghĩa hàm rows_to_list và các bước xử lý của hàm.
def rows_to_list(cursor: Any, *, camel: bool = True) -> list[dict[str, Any]]:
    """Chuyển toàn bộ cur.fetchall() thành list[dict] đã serialize."""
    # Trả kết quả cho nơi gọi hàm.
    return [row_to_dict(cursor, row, camel=camel) for row in cursor.fetchall()]


# Định nghĩa hàm row_to_dict_snake và các bước xử lý của hàm.
def row_to_dict_snake(cursor: Any, row: tuple | list) -> dict[str, Any]:
    """row_to_dict với key snake_case (giữ nguyên tên cột DB)."""
    # Trả kết quả cho nơi gọi hàm.
    return row_to_dict(cursor, row, camel=False)


# Định nghĩa hàm rows_to_list_snake và các bước xử lý của hàm.
def rows_to_list_snake(cursor: Any) -> list[dict[str, Any]]:
    """rows_to_list với key snake_case (giữ nguyên tên cột DB)."""
    # Trả kết quả cho nơi gọi hàm.
    return rows_to_list(cursor, camel=False)


# ---------------------------------------------------------------------------
# Pydantic models — shape của từng bảng community.*
# Mọi field đều optional vì route thường SELECT một phần cột
# (RETURNING cụ thể, hoặc JOIN thêm cột bảng khác).
# ---------------------------------------------------------------------------

# Định nghĩa lớp RowModel để nhóm dữ liệu và hành vi liên quan.
class RowModel(BaseModel):
    """Mẫu dòng cơ sở: chấp nhận cả key snake_case lẫn camelCase và field lạ từ SQL alias."""

    # Gán giá trị cho model_config.
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    @classmethod
    def from_cursor(cls, cursor: Any, row: tuple | list) -> "RowModel":
        """Đóng gói 1 dòng (snake_case) thành model tương ứng."""
        # Trả kết quả cho nơi gọi hàm.
        return cls.model_validate(row_to_dict(cursor, row, camel=False))

    @classmethod
    def from_cursor_many(cls, cursor: Any) -> list["RowModel"]:
        # Trả kết quả cho nơi gọi hàm.
        return [cls.from_cursor(cursor, r) for r in cursor.fetchall()]


# Định nghĩa lớp Post để nhóm dữ liệu và hành vi liên quan.
class Post(RowModel):
    """community.posts — bài đăng chia sẻ của người dùng (kèm cột moderation của admin)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho author_user_id.
    author_user_id: uuid.UUID | None = None
    # Gán giá trị cho body.
    body: str = ""
    # Gán giá trị cho visibility.
    visibility: Literal["public", "private", "followers"] = "public"
    # Gán giá trị cho status.
    status: Literal["active", "hidden", "deleted"] = "active"
    # Gán giá trị cho created_at.
    created_at: datetime | None = None
    # Gán giá trị cho updated_at.
    updated_at: datetime | None = None
    # Gán giá trị cho moderation_reason.
    moderation_reason: str | None = None
    # Gán giá trị cho moderated_by.
    moderated_by: str | None = None
    # Gán giá trị cho moderated_at.
    moderated_at: datetime | None = None


# Định nghĩa lớp PostMedia để nhóm dữ liệu và hành vi liên quan.
class PostMedia(RowModel):
    """community.post_media — ảnh/video đính kèm bài đăng (lưu object_key)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho post_id.
    post_id: uuid.UUID | None = None
    # Gán giá trị cho object_key.
    object_key: str = ""
    # Gán giá trị cho media_type.
    media_type: str = "image"
    # Gán giá trị cho sort_order.
    sort_order: int = 0
    # Gán giá trị cho created_at.
    created_at: datetime | None = None


# Định nghĩa lớp Comment để nhóm dữ liệu và hành vi liên quan.
class Comment(RowModel):
    """community.comments — bình luận (hỗ trợ trả lời qua parent_comment_id)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho post_id.
    post_id: uuid.UUID | None = None
    # Gán giá trị cho author_user_id.
    author_user_id: uuid.UUID | None = None
    # Gán giá trị cho parent_comment_id.
    parent_comment_id: uuid.UUID | None = None
    # Gán giá trị cho body.
    body: str = ""
    # Gán giá trị cho created_at.
    created_at: datetime | None = None
    # Gán giá trị cho updated_at.
    updated_at: datetime | None = None
    # Gán giá trị cho status.
    status: Literal["active", "hidden", "deleted"] = "active"
    # Gán giá trị cho moderation_reason.
    moderation_reason: str | None = None
    # Gán giá trị cho moderated_by.
    moderated_by: str | None = None
    # Gán giá trị cho moderated_at.
    moderated_at: datetime | None = None


# Định nghĩa lớp PostReaction để nhóm dữ liệu và hành vi liên quan.
class PostReaction(RowModel):
    """community.post_reactions — lượt thích/cảm xúc trên bài đăng."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho post_id.
    post_id: uuid.UUID | None = None
    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho reaction_type.
    reaction_type: str = "like"
    # Gán giá trị cho created_at.
    created_at: datetime | None = None


# Định nghĩa lớp FieldJournal để nhóm dữ liệu và hành vi liên quan.
class FieldJournal(RowModel):
    """community.field_journals — cuốn nhật ký thực địa của một người dùng."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho owner_user_id.
    owner_user_id: uuid.UUID | None = None
    # Gán giá trị cho title.
    title: str = ""
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho created_at.
    created_at: datetime | None = None
    # Gán giá trị cho updated_at.
    updated_at: datetime | None = None


# Định nghĩa lớp JournalEntry để nhóm dữ liệu và hành vi liên quan.
class JournalEntry(RowModel):
    """community.journal_entries — 1 dòng ghi chép (liên kết observation/scan/loài)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho journal_id.
    journal_id: uuid.UUID | None = None
    # Gán giá trị cho observation_id.
    observation_id: uuid.UUID | None = None
    # Gán giá trị cho scan_id.
    scan_id: uuid.UUID | None = None
    # Gán giá trị cho species_key.
    species_key: str | None = None
    # Gán giá trị cho entry_text.
    entry_text: str | None = None
    # Gán giá trị cho observed_at.
    observed_at: datetime | None = None
    # Gán giá trị cho created_at.
    created_at: datetime | None = None


# Định nghĩa lớp Event để nhóm dữ liệu và hành vi liên quan.
class Event(RowModel):
    """community.events — sự kiện cộng đồng (admin tạo, người dùng tham gia)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho created_by_user_id.
    created_by_user_id: uuid.UUID | None = None
    # Gán giá trị cho title.
    title: str = ""
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho starts_at.
    starts_at: datetime | None = None
    # Gán giá trị cho ends_at.
    ends_at: datetime | None = None
    # Gán giá trị cho location_label.
    location_label: str | None = None
    # Gán giá trị cho status.
    status: Literal["draft", "active", "cancelled"] = "active"
    # Gán giá trị cho created_at.
    created_at: datetime | None = None


# Định nghĩa lớp EventParticipant để nhóm dữ liệu và hành vi liên quan.
class EventParticipant(RowModel):
    """community.event_participants — người tham gia sự kiện."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho event_id.
    event_id: uuid.UUID | None = None
    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho participation_status.
    participation_status: str = "registered"
    # Gán giá trị cho joined_at.
    joined_at: datetime | None = None


# Định nghĩa lớp Badge để nhóm dữ liệu và hành vi liên quan.
class Badge(RowModel):
    """community.badges — danh mục huy hiệu (code unique)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho code.
    code: str = ""
    # Gán giá trị cho name.
    name: str = ""
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho icon_object_key.
    icon_object_key: str | None = None
    # Gán giá trị cho created_at.
    created_at: datetime | None = None


# Định nghĩa lớp UserBadge để nhóm dữ liệu và hành vi liên quan.
class UserBadge(RowModel):
    """community.user_badges — huy hiệu đã trao cho người dùng (1 user 1 badge 1 loại)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho badge_id.
    badge_id: uuid.UUID | None = None
    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho awarded_at.
    awarded_at: datetime | None = None


# Định nghĩa lớp XpTransaction để nhóm dữ liệu và hành vi liên quan.
class XpTransaction(RowModel):
    """community.xp_transactions — sổ cái XP (idempotent theo source_type + source_id)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho points.
    points: int = 0
    # Gán giá trị cho reason_code.
    reason_code: str = ""
    # Gán giá trị cho source_type.
    source_type: str | None = None
    # Gán giá trị cho source_id.
    source_id: uuid.UUID | None = None
    # Gán giá trị cho created_at.
    created_at: datetime | None = None


# Định nghĩa lớp ConservationChallenge để nhóm dữ liệu và hành vi liên quan.
class ConservationChallenge(RowModel):
    """community.conservation_challenges — thử thách bảo tồn (có reward_xp + badge)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho title.
    title: str = ""
    # Gán giá trị cho description.
    description: str | None = None
    # Gán giá trị cho starts_at.
    starts_at: datetime | None = None
    # Gán giá trị cho ends_at.
    ends_at: datetime | None = None
    # Gán giá trị cho reward_xp.
    reward_xp: int = 0
    # Gán giá trị cho status.
    status: Literal["draft", "active", "cancelled"] = "active"
    # Gán giá trị cho created_at.
    created_at: datetime | None = None
    # Gán giá trị cho badge_code.
    badge_code: str | None = None


# Định nghĩa lớp ChallengeParticipant để nhóm dữ liệu và hành vi liên quan.
class ChallengeParticipant(RowModel):
    """community.challenge_participants — người tham gia/hoàn thành thử thách."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho challenge_id.
    challenge_id: uuid.UUID | None = None
    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho status.
    status: str = "active"
    # Gán giá trị cho joined_at.
    joined_at: datetime | None = None
    # Gán giá trị cho completed_at.
    completed_at: datetime | None = None


# Định nghĩa lớp UserXp để nhóm dữ liệu và hành vi liên quan.
class UserXp(RowModel):
    """community.user_xp — tổng XP/level hiện tại của một người dùng."""

    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho total_xp.
    total_xp: int = 0
    # Gán giá trị cho level.
    level: int = 1
    # Gán giá trị cho updated_at.
    updated_at: datetime | None = None


# Định nghĩa lớp LevelThreshold để nhóm dữ liệu và hành vi liên quan.
class LevelThreshold(RowModel):
    """community.level_thresholds — ngưỡng XP tích lũy cho từng level (dữ liệu hóa)."""

    # Gán giá trị cho level.
    level: int = 1
    # Gán giá trị cho xp_required.
    xp_required: int = 0
    # Gán giá trị cho badge_code.
    badge_code: str | None = None


# Định nghĩa lớp ContentReport để nhóm dữ liệu và hành vi liên quan.
class ContentReport(RowModel):
    """community.content_reports — đơn báo cáo bài viết/bình luận của người dùng."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho reporter_user_id.
    reporter_user_id: str | None = None
    # Gán giá trị cho subject_type.
    subject_type: Literal["post", "comment"] = "post"
    # Gán giá trị cho subject_id.
    subject_id: uuid.UUID | None = None
    # Gán giá trị cho reason_code.
    reason_code: str = ""
    # Gán giá trị cho details.
    details: str | None = None
    # Gán giá trị cho status.
    status: Literal["open", "in_review", "resolved", "dismissed"] = "open"
    # Gán giá trị cho assigned_to.
    assigned_to: str | None = None
    # Gán giá trị cho resolution.
    resolution: str | None = None
    # Gán giá trị cho resolved_at.
    resolved_at: datetime | None = None
    # Gán giá trị cho created_at.
    created_at: datetime | None = None
    # Gán giá trị cho updated_at.
    updated_at: datetime | None = None


# Định nghĩa lớp SupportTicket để nhóm dữ liệu và hành vi liên quan.
class SupportTicket(RowModel):
    """community.support_tickets — phiếu hỗ trợ từ người dùng (admin xử lý)."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho user_id.
    user_id: str | None = None
    # Gán giá trị cho subject.
    subject: str = ""
    # Gán giá trị cho message.
    message: str = ""
    # Gán giá trị cho category.
    category: Literal["bug", "account", "feature", "other"] = "other"
    # Gán giá trị cho status.
    status: Literal["open", "in_progress", "resolved", "closed"] = "open"
    # Gán giá trị cho assigned_to.
    assigned_to: str | None = None
    # Gán giá trị cho created_at.
    created_at: datetime | None = None
    # Gán giá trị cho updated_at.
    updated_at: datetime | None = None


# Định nghĩa lớp SupportTicketMessage để nhóm dữ liệu và hành vi liên quan.
class SupportTicketMessage(RowModel):
    """community.support_ticket_messages — hội thoại trong phiếu hỗ trợ."""

    # Gán giá trị cho id.
    id: uuid.UUID | None = None
    # Gán giá trị cho ticket_id.
    ticket_id: uuid.UUID | None = None
    # Gán giá trị cho author_user_id.
    author_user_id: str | None = None
    # Gán giá trị cho is_staff.
    is_staff: bool = False
    # Gán giá trị cho body.
    body: str = ""
    # Gán giá trị cho created_at.
    created_at: datetime | None = None


# Định nghĩa lớp LeaderboardEntry để nhóm dữ liệu và hành vi liên quan.
class LeaderboardEntry(RowModel):
    """community.v_leaderboard_top — dòng bảng xếp hạng XP (user + display_name + rank)."""

    # Gán giá trị cho user_id.
    user_id: uuid.UUID | None = None
    # Gán giá trị cho display_name.
    display_name: str | None = None
    # Gán giá trị cho total_xp.
    total_xp: int = 0
    # Gán giá trị cho rank.
    rank: int = 1
