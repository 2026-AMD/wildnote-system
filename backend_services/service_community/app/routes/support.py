"""Support tickets APIs for the admin dashboard (mindmap: GET /support/tickets)."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations

# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: Any, Literal.
from typing import Any, Literal

# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, HTTPException.
from fastapi import APIRouter, Depends, HTTPException, Query, status
# Nạp thành phần cần dùng: BaseModel, ConfigDict, Field.
from pydantic import BaseModel, ConfigDict, Field

# Nạp thành phần cần dùng: current_principal, require_roles.
from app.core.authentication import current_principal, require_roles
# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn
# Nạp thành phần cần dùng: row_to_dict.
from app.db.models_social import row_to_dict as _record

# Gán giá trị cho router.
router = APIRouter(prefix="/support", tags=["Support tickets"])

# Định nghĩa lớp TicketCreate để nhóm dữ liệu và hành vi liên quan.
class TicketCreate(BaseModel):
    # Gán giá trị cho model_config.
    model_config = ConfigDict(populate_by_name=True)
    # Gán giá trị cho subject.
    subject: str = Field(min_length=1, max_length=255)
    # Gán giá trị cho message.
    message: str = Field(min_length=1, max_length=5000)
    # Gán giá trị cho category.
    category: Literal["bug", "account", "feature", "other"] = "other"


# Định nghĩa lớp TicketReply để nhóm dữ liệu và hành vi liên quan.
class TicketReply(BaseModel):
    # Gán giá trị cho body.
    body: str = Field(min_length=1, max_length=5000)
    # Gán giá trị cho status.
    status: Literal["open", "in_progress", "resolved", "closed"] | None = None


# Định nghĩa lớp TicketStatusPatch để nhóm dữ liệu và hành vi liên quan.
class TicketStatusPatch(BaseModel):
    # Gán giá trị cho status.
    status: Literal["open", "in_progress", "resolved", "closed"]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_ticket(body: TicketCreate, principal: dict[str, Any] = Depends(current_principal)):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO community.support_tickets (user_id,subject,message,category)
               VALUES (%s,%s,%s,%s)
               RETURNING id,user_id,subject,message,category,status,assigned_to,created_at,updated_at""",
            (principal["id"], body.subject.strip(), body.message.strip(), body.category),
        )
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur, cur.fetchone())


@router.get("")
def list_tickets(
    ticket_status: str | None = Query(default=None, alias="status", pattern="^(open|in_progress|resolved|closed)$"),
    q: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_roles("community_manager")),
):
    # Gán giá trị cho clauses.
    clauses: list[str] = []
    # Gán giá trị cho params.
    params: list[Any] = []
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if ticket_status:
        # Gọi clauses.append để thực hiện bước xử lý.
        clauses.append("t.status=%s")
        # Gọi params.append để thực hiện bước xử lý.
        params.append(ticket_status)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if q:
        # Gọi clauses.append để thực hiện bước xử lý.
        clauses.append("(t.subject ILIKE %s OR t.message ILIKE %s)")
        # Gọi params.extend để thực hiện bước xử lý.
        params.extend([f"%{q.strip()}%", f"%{q.strip()}%"])
    # Gán giá trị cho where.
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            f"""SELECT t.id,t.user_id,t.subject,t.category,t.status,t.assigned_to,
                       t.created_at,t.updated_at,u.display_name,
                       (SELECT count(*) FROM community.support_ticket_messages m WHERE m.ticket_id=t.id) AS message_count
                FROM community.support_tickets t
                LEFT JOIN auth.users u ON u.id=t.user_id
                {where}
                ORDER BY t.created_at DESC LIMIT %s OFFSET %s""",
            (*params, limit, offset),
        )
        # Gán giá trị cho items.
        items = [_record(cur, row) for row in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(f"SELECT count(*) FROM community.support_tickets t {where}", tuple(params))
        # Gán giá trị cho total.
        total = cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{ticket_id}")
def ticket_detail(
    ticket_id: uuid.UUID,
    principal: dict[str, Any] = Depends(current_principal),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT t.id,t.user_id,t.subject,t.message,t.category,t.status,t.assigned_to,
                      t.created_at,t.updated_at,u.display_name
               FROM community.support_tickets t
               LEFT JOIN auth.users u ON u.id=t.user_id
               WHERE t.id=%s""",
            (ticket_id,),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Ticket not found")
        # Gán giá trị cho ticket.
        ticket = _record(cur, row)
        # Gán giá trị cho is_staff.
        is_staff = "community_manager" in principal.get("roles", []) or "super_admin" in principal.get("roles", [])
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not is_staff and ticket.get("userId") != principal["id"]:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=403, detail="Insufficient role")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """SELECT m.id,m.author_user_id,m.is_staff,m.body,m.created_at,u.display_name
               FROM community.support_ticket_messages m
               LEFT JOIN auth.users u ON u.id=m.author_user_id
               WHERE m.ticket_id=%s ORDER BY m.created_at""",
            (ticket_id,),
        )
        # Gán giá trị cho ticket['messages'].
        ticket["messages"] = [_record(cur, msg) for msg in cur.fetchall()]
    # Trả kết quả cho nơi gọi hàm.
    return ticket


@router.post("/{ticket_id}/reply", status_code=status.HTTP_201_CREATED)
def reply_ticket(
    ticket_id: uuid.UUID,
    body: TicketReply,
    principal: dict[str, Any] = Depends(require_roles("community_manager")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT status FROM community.support_tickets WHERE id=%s", (ticket_id,))
        # Gán giá trị cho ticket.
        ticket = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if ticket is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Ticket not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """INSERT INTO community.support_ticket_messages (ticket_id,author_user_id,is_staff,body)
               VALUES (%s,%s,TRUE,%s) RETURNING id,ticket_id,author_user_id,is_staff,body,created_at""",
            (ticket_id, principal["id"], body.body.strip()),
        )
        # Gán giá trị cho message.
        message = _record(cur, cur.fetchone())
        # Gán giá trị cho new_status.
        new_status = body.status or ("in_progress" if ticket[0] == "open" else ticket[0])
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            """UPDATE community.support_tickets
               SET status=%s, assigned_to=COALESCE(assigned_to,%s), updated_at=now()
               WHERE id=%s RETURNING id,status,assigned_to,updated_at""",
            (new_status, principal["id"], ticket_id),
        )
        # Gán giá trị cho ticket_row.
        ticket_row = _record(cur, cur.fetchone())
    # Trả kết quả cho nơi gọi hàm.
    return {"message": message, "ticket": ticket_row}


@router.patch("/{ticket_id}")
def update_ticket_status(
    ticket_id: uuid.UUID,
    body: TicketStatusPatch,
    _: dict[str, Any] = Depends(require_roles("community_manager")),
):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            "UPDATE community.support_tickets SET status=%s, updated_at=now() WHERE id=%s RETURNING id,status,updated_at",
            (body.status, ticket_id),
        )
        # Gán giá trị cho row.
        row = cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:
            # Báo lỗi để nơi gọi xử lý.
            raise HTTPException(status_code=404, detail="Ticket not found")
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur, row)
