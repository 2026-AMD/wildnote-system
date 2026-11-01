"""Support tickets APIs for the admin dashboard (mindmap: GET /support/tickets)."""
from __future__ import annotations

import uuid
from typing import Any, Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.authentication import current_principal, require_roles
from app.core.config import get_dsn
from app.db.models_social import row_to_dict as _record

router = APIRouter(prefix="/support", tags=["Support tickets"])

class TicketCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    subject: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1, max_length=5000)
    category: Literal["bug", "account", "feature", "other"] = "other"


class TicketReply(BaseModel):
    body: str = Field(min_length=1, max_length=5000)
    status: Literal["open", "in_progress", "resolved", "closed"] | None = None


class TicketStatusPatch(BaseModel):
    status: Literal["open", "in_progress", "resolved", "closed"]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_ticket(body: TicketCreate, principal: dict[str, Any] = Depends(current_principal)):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO community.support_tickets (user_id,subject,message,category)
               VALUES (%s,%s,%s,%s)
               RETURNING id,user_id,subject,message,category,status,assigned_to,created_at,updated_at""",
            (principal["id"], body.subject.strip(), body.message.strip(), body.category),
        )
        return _record(cur, cur.fetchone())


@router.get("")
def list_tickets(
    ticket_status: str | None = Query(default=None, alias="status", pattern="^(open|in_progress|resolved|closed)$"),
    q: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: dict[str, Any] = Depends(require_roles("community_manager")),
):
    clauses: list[str] = []
    params: list[Any] = []
    if ticket_status:
        clauses.append("t.status=%s")
        params.append(ticket_status)
    if q:
        clauses.append("(t.subject ILIKE %s OR t.message ILIKE %s)")
        params.extend([f"%{q.strip()}%", f"%{q.strip()}%"])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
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
        items = [_record(cur, row) for row in cur.fetchall()]
        cur.execute(f"SELECT count(*) FROM community.support_tickets t {where}", tuple(params))
        total = cur.fetchone()[0]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{ticket_id}")
def ticket_detail(
    ticket_id: uuid.UUID,
    principal: dict[str, Any] = Depends(current_principal),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT t.id,t.user_id,t.subject,t.message,t.category,t.status,t.assigned_to,
                      t.created_at,t.updated_at,u.display_name
               FROM community.support_tickets t
               LEFT JOIN auth.users u ON u.id=t.user_id
               WHERE t.id=%s""",
            (ticket_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        ticket = _record(cur, row)
        is_staff = "community_manager" in principal.get("roles", []) or "super_admin" in principal.get("roles", [])
        if not is_staff and ticket.get("userId") != principal["id"]:
            raise HTTPException(status_code=403, detail="Insufficient role")
        cur.execute(
            """SELECT m.id,m.author_user_id,m.is_staff,m.body,m.created_at,u.display_name
               FROM community.support_ticket_messages m
               LEFT JOIN auth.users u ON u.id=m.author_user_id
               WHERE m.ticket_id=%s ORDER BY m.created_at""",
            (ticket_id,),
        )
        ticket["messages"] = [_record(cur, msg) for msg in cur.fetchall()]
    return ticket


@router.post("/{ticket_id}/reply", status_code=status.HTTP_201_CREATED)
def reply_ticket(
    ticket_id: uuid.UUID,
    body: TicketReply,
    principal: dict[str, Any] = Depends(require_roles("community_manager")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute("SELECT status FROM community.support_tickets WHERE id=%s", (ticket_id,))
        ticket = cur.fetchone()
        if ticket is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        cur.execute(
            """INSERT INTO community.support_ticket_messages (ticket_id,author_user_id,is_staff,body)
               VALUES (%s,%s,TRUE,%s) RETURNING id,ticket_id,author_user_id,is_staff,body,created_at""",
            (ticket_id, principal["id"], body.body.strip()),
        )
        message = _record(cur, cur.fetchone())
        new_status = body.status or ("in_progress" if ticket[0] == "open" else ticket[0])
        cur.execute(
            """UPDATE community.support_tickets
               SET status=%s, assigned_to=COALESCE(assigned_to,%s), updated_at=now()
               WHERE id=%s RETURNING id,status,assigned_to,updated_at""",
            (new_status, principal["id"], ticket_id),
        )
        ticket_row = _record(cur, cur.fetchone())
    return {"message": message, "ticket": ticket_row}


@router.patch("/{ticket_id}")
def update_ticket_status(
    ticket_id: uuid.UUID,
    body: TicketStatusPatch,
    _: dict[str, Any] = Depends(require_roles("community_manager")),
):
    with psycopg.connect(get_dsn(), connect_timeout=10) as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE community.support_tickets SET status=%s, updated_at=now() WHERE id=%s RETURNING id,status,updated_at",
            (body.status, ticket_id),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return _record(cur, row)
