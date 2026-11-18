"""Community manager APIs: moderation queue, reports, events and challenges."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime.
from datetime import datetime
# Nạp thành phần cần dùng: Any, Literal.
from typing import Any, Literal
# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, HTTPException.
from fastapi import APIRouter, Depends, HTTPException, Query, status
# Nạp thành phần cần dùng: BaseModel, Field.
from pydantic import BaseModel, Field
# Nạp thành phần cần dùng: require_permissions, require_roles.
from app.core.authentication import require_permissions, require_roles
# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn
# Nạp thành phần cần dùng: row_to_dict.
from app.db.models_social import row_to_dict as _record

# Gán giá trị cho router.
router=APIRouter(prefix="/admin",tags=["Admin - Community"])
# Định nghĩa lớp ContentModeration để nhóm dữ liệu và hành vi liên quan.
class ContentModeration(BaseModel):
    # Gán giá trị cho status.
    status: Literal["pending","active","hidden","deleted"]
    # Gán giá trị cho reason.
    reason: str|None=Field(default=None,max_length=2000)
# Định nghĩa lớp ReportReview để nhóm dữ liệu và hành vi liên quan.
class ReportReview(BaseModel):
    # Gán giá trị cho status.
    status: Literal["in_review","resolved","dismissed"]
    # Gán giá trị cho resolution.
    resolution: str|None=Field(default=None,max_length=2000)
# Định nghĩa lớp EventBody để nhóm dữ liệu và hành vi liên quan.
class EventBody(BaseModel):
    # Gán giá trị cho title.
    title:str=Field(min_length=1,max_length=200)
    # Gán giá trị cho description.
    description:str|None=None
    # Gán giá trị cho startsAt.
    startsAt:datetime
    # Gán giá trị cho endsAt.
    endsAt:datetime|None=None
    # Gán giá trị cho locationLabel.
    locationLabel:str|None=Field(default=None,max_length=255)
    # Gán giá trị cho status.
    status:Literal["draft","active","cancelled"]="active"
# Định nghĩa lớp EventPatch để nhóm dữ liệu và hành vi liên quan.
class EventPatch(BaseModel):
    # Gán giá trị cho title.
    title:str|None=Field(default=None,min_length=1,max_length=200)
    # Gán giá trị cho description.
    description:str|None=None
    # Gán giá trị cho startsAt.
    startsAt:datetime|None=None
    # Gán giá trị cho endsAt.
    endsAt:datetime|None=None
    # Gán giá trị cho locationLabel.
    locationLabel:str|None=Field(default=None,max_length=255)
    # Gán giá trị cho status.
    status:Literal["draft","active","cancelled"]|None=None
# Định nghĩa lớp ChallengeBody để nhóm dữ liệu và hành vi liên quan.
class ChallengeBody(BaseModel):
    # Gán giá trị cho title.
    title:str=Field(min_length=1,max_length=200)
    # Gán giá trị cho description.
    description:str|None=None
    # Gán giá trị cho startsAt.
    startsAt:datetime
    # Gán giá trị cho endsAt.
    endsAt:datetime
    # Gán giá trị cho rewardXp.
    rewardXp:int=Field(default=0,ge=0,le=100000)
    # Gán giá trị cho status.
    status:Literal["draft","active","cancelled"]="active"
    # Gán giá trị cho targetSpeciesKey.
    targetSpeciesKey:str|None=None
# Định nghĩa lớp ChallengePatch để nhóm dữ liệu và hành vi liên quan.
class ChallengePatch(BaseModel):
    # Gán giá trị cho title.
    title:str|None=Field(default=None,min_length=1,max_length=200)
    # Gán giá trị cho description.
    description:str|None=None
    # Gán giá trị cho startsAt.
    startsAt:datetime|None=None
    # Gán giá trị cho endsAt.
    endsAt:datetime|None=None
    # Gán giá trị cho rewardXp.
    rewardXp:int|None=Field(default=None,ge=0,le=100000)
    # Gán giá trị cho status.
    status:Literal["draft","active","cancelled"]|None=None
    # Gán giá trị cho targetSpeciesKey.
    targetSpeciesKey:str|None=None

# Định nghĩa hàm _ensure_range và các bước xử lý của hàm.
def _ensure_range(starts:datetime, ends:datetime|None):
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if ends is not None and ends < starts: raise HTTPException(status_code=422,detail="endsAt must not precede startsAt")

@router.get("/dashboard")
def dashboard(_:dict[str,Any]=Depends(require_roles("community_manager"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gán giá trị cho result.
        result={}
        # Duyệt lần lượt các phần tử qua (key, sql).
        for key,sql in (("activePosts","SELECT count(*) FROM community.posts WHERE status='active'"),("hiddenPosts","SELECT count(*) FROM community.posts WHERE status='hidden'"),("totalPosts","SELECT count(*) FROM community.posts"),("pendingReports","SELECT count(*) FROM community.content_reports WHERE status IN ('open','in_review')"),("activeEvents","SELECT count(*) FROM community.events WHERE status='active'"),("activeChallenges","SELECT count(*) FROM community.conservation_challenges WHERE status='active'"),("openTickets","SELECT count(*) FROM community.support_tickets WHERE status IN ('open','in_progress')")):
            # Gọi cur.execute để thực hiện bước xử lý.
            cur.execute(sql);result[key]=cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return result

@router.get("/posts")
def admin_posts(content_status:str=Query(default="pending",alias="status",pattern="^(all|pending|active|hidden|deleted)$"),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.posts.moderate"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        where = "" if content_status == "all" else "WHERE p.status=%s"
        params = () if content_status == "all" else (content_status,)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(f"""SELECT p.id,p.author_user_id,p.body,p.visibility,p.status,p.created_at,p.updated_at,
                              p.moderation_reason,u.display_name AS author_display_name,
                              (SELECT '/posts/media/' || pm.object_key FROM community.post_media pm
                               WHERE pm.post_id=p.id AND pm.media_type='image' ORDER BY pm.sort_order LIMIT 1) AS image_url
                       FROM community.posts p LEFT JOIN auth.users u ON u.id=p.author_user_id::text
                       {where} ORDER BY p.created_at DESC LIMIT %s OFFSET %s""",(*params,limit,offset))
        items=[_record(cur,r) for r in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM community.posts"+("" if content_status == "all" else " WHERE status=%s"),params);total=cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items":items,"total":total,"limit":limit,"offset":offset}

@router.patch("/posts/{post_id}")
def moderate_post(post_id:uuid.UUID,body:ContentModeration,principal:dict[str,Any]=Depends(require_permissions("community.posts.moderate"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("UPDATE community.posts SET status=%s,moderation_reason=%s,moderated_by=%s,moderated_at=now(),updated_at=now() WHERE id=%s RETURNING id,status,moderation_reason,moderated_at",(body.status,body.reason,principal["id"],post_id));row=cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:raise HTTPException(status_code=404,detail="Post not found")
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur,row)

@router.get("/comments")
def admin_comments(content_status:str=Query(default="active",alias="status",pattern="^(all|active|hidden|deleted)$"),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.comments.moderate"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        where = "" if content_status == "all" else "WHERE c.status=%s"
        params = () if content_status == "all" else (content_status,)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(
            f"""SELECT c.id,c.post_id,c.author_user_id,c.parent_comment_id,c.body,c.status,c.created_at,c.moderation_reason,
                       u.display_name AS author_display_name,
                       (SELECT '/posts/media/' || pm.object_key FROM community.post_media pm
                        WHERE pm.post_id=c.post_id AND pm.media_type='image' ORDER BY pm.sort_order LIMIT 1) AS image_url
                FROM community.comments c
                LEFT JOIN auth.users u ON u.id=c.author_user_id::text
                {where} ORDER BY c.created_at DESC LIMIT %s OFFSET %s""",
            (*params,limit,offset),
        )
        items=[_record(cur,r) for r in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM community.comments c"+("" if content_status == "all" else " WHERE c.status=%s"),params);total=cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items":items,"total":total,"limit":limit,"offset":offset}

@router.patch("/comments/{comment_id}")
def moderate_comment(comment_id:uuid.UUID,body:ContentModeration,principal:dict[str,Any]=Depends(require_permissions("community.comments.moderate"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("UPDATE community.comments SET status=%s,moderation_reason=%s,moderated_by=%s,moderated_at=now(),updated_at=now() WHERE id=%s RETURNING id,status,moderation_reason,moderated_at",(body.status,body.reason,principal["id"],comment_id));row=cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:raise HTTPException(status_code=404,detail="Comment not found")
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur,row)

@router.get("/reports")
def admin_reports(report_status:str=Query(default="open",alias="status",pattern="^(open|in_review|resolved|dismissed)$"),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.posts.moderate","community.comments.moderate"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT id,reporter_user_id,subject_type,subject_id,reason_code,details,status,assigned_to,resolution,created_at,updated_at FROM community.content_reports WHERE status=%s ORDER BY created_at DESC LIMIT %s OFFSET %s",(report_status,limit,offset));items=[_record(cur,r) for r in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM community.content_reports WHERE status=%s",(report_status,));total=cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items":items,"total":total,"limit":limit,"offset":offset}

@router.patch("/reports/{report_id}")
def review_report(report_id:uuid.UUID,body:ReportReview,principal:dict[str,Any]=Depends(require_permissions("community.posts.moderate","community.comments.moderate"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("UPDATE community.content_reports SET status=%s,resolution=%s,assigned_to=%s,resolved_at=CASE WHEN %s IN ('resolved','dismissed') THEN now() ELSE NULL END,updated_at=now() WHERE id=%s RETURNING id,status,resolution,assigned_to,resolved_at",(body.status,body.resolution,principal["id"],body.status,report_id));row=cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if row is None:raise HTTPException(status_code=404,detail="Report not found")
        # Trả kết quả cho nơi gọi hàm.
        return _record(cur,row)

@router.get("/events")
def admin_events(limit:int=Query(default=100,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.events.manage"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("""SELECT e.id,e.title,e.description,e.starts_at,e.ends_at,e.location_label,e.status,e.created_at,
                              (SELECT count(*) FROM community.event_participants p WHERE p.event_id=e.id) AS participants
                       FROM community.events e ORDER BY e.starts_at DESC LIMIT %s OFFSET %s""",(limit,offset))
        items=[_record(cur,r) for r in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM community.events");total=cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items":items,"count":len(items),"total":total,"limit":limit,"offset":offset}

@router.post("/events",status_code=status.HTTP_201_CREATED)
def create_event(body:EventBody,principal:dict[str,Any]=Depends(require_permissions("community.events.manage"))):
    # Gọi _ensure_range để thực hiện bước xử lý.
    _ensure_range(body.startsAt,body.endsAt)
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("INSERT INTO community.events(created_by_user_id,title,description,starts_at,ends_at,location_label,status) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id,title,description,starts_at,ends_at,location_label,status,created_at",(uuid.UUID(principal["id"]),body.title.strip(),body.description,body.startsAt,body.endsAt,body.locationLabel,body.status));return _record(cur,cur.fetchone())

@router.patch("/events/{event_id}")
def update_event(event_id:uuid.UUID,body:EventPatch,principal:dict[str,Any]=Depends(require_permissions("community.events.manage"))):
    # Gán giá trị cho data.
    data=body.model_dump(exclude_unset=True,by_alias=True)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not data:raise HTTPException(status_code=422,detail="At least one field is required")
    # Gán giá trị cho values.
    values={"title":"title","description":"description","startsAt":"starts_at","endsAt":"ends_at","locationLabel":"location_label","status":"status"}
    # Gán giá trị cho sets.
    sets=", ".join(f"{values[k]}=%({k})s" for k in data);data.update(event_id=event_id)
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT starts_at,ends_at FROM community.events WHERE id=%s",(event_id,));old=cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if old is None:raise HTTPException(status_code=404,detail="Event not found")
        # Gán giá trị cho starts.
        starts=data.get("startsAt",old[0]);ends=data.get("endsAt",old[1]);_ensure_range(starts,ends)
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(f"UPDATE community.events SET {sets} WHERE id=%(event_id)s RETURNING id,title,description,starts_at,ends_at,location_label,status,created_at",data);return _record(cur,cur.fetchone())

@router.get("/challenges")
def admin_challenges(limit:int=Query(default=100,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.challenges.manage"))):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("""SELECT c.id,c.title,c.description,c.starts_at,c.ends_at,c.reward_xp,c.status,c.badge_code,c.badge_code AS target_species_key,c.created_at,
                              (SELECT count(*) FROM community.challenge_participants p WHERE p.challenge_id=c.id) AS participants
                       FROM community.conservation_challenges c ORDER BY c.starts_at DESC LIMIT %s OFFSET %s""",(limit,offset))
        items=[_record(cur,r) for r in cur.fetchall()]
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT count(*) FROM community.conservation_challenges");total=cur.fetchone()[0]
    # Trả kết quả cho nơi gọi hàm.
    return {"items":items,"count":len(items),"total":total,"limit":limit,"offset":offset}

@router.post("/challenges",status_code=status.HTTP_201_CREATED)
def create_challenge(body:ChallengeBody,_:dict[str,Any]=Depends(require_permissions("community.challenges.manage"))):
    # Gọi _ensure_range để thực hiện bước xử lý.
    _ensure_range(body.startsAt,body.endsAt)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if body.endsAt is None:raise HTTPException(status_code=422,detail="endsAt is required")
    # Gán giá trị cho target_sp.
    target_sp = body.targetSpeciesKey.strip() if body.targetSpeciesKey else None
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("INSERT INTO community.conservation_challenges(title,description,starts_at,ends_at,reward_xp,status,badge_code) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id,title,description,starts_at,ends_at,reward_xp,status,badge_code,badge_code AS target_species_key,created_at",(body.title.strip(),body.description,body.startsAt,body.endsAt,body.rewardXp,body.status,target_sp));return _record(cur,cur.fetchone())

@router.patch("/challenges/{challenge_id}")
def update_challenge(challenge_id:uuid.UUID,body:ChallengePatch,_:dict[str,Any]=Depends(require_permissions("community.challenges.manage"))):
    # Gán giá trị cho data.
    data=body.model_dump(exclude_unset=True,by_alias=True)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not data:raise HTTPException(status_code=422,detail="At least one field is required")
    # Gán giá trị cho cols.
    cols={"title":"title","description":"description","startsAt":"starts_at","endsAt":"ends_at","rewardXp":"reward_xp","status":"status","targetSpeciesKey":"badge_code"};sets=", ".join(f"{cols[k]}=%({k})s" for k in data);data["challenge_id"]=challenge_id
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT starts_at,ends_at FROM community.conservation_challenges WHERE id=%s",(challenge_id,));old=cur.fetchone()
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if old is None:raise HTTPException(status_code=404,detail="Challenge not found")
        # Gọi _ensure_range để thực hiện bước xử lý.
        _ensure_range(data.get("startsAt",old[0]),data.get("endsAt",old[1]))
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(f"UPDATE community.conservation_challenges SET {sets} WHERE id=%(challenge_id)s RETURNING id,title,description,starts_at,ends_at,reward_xp,status,badge_code,badge_code AS target_species_key,created_at",data);return _record(cur,cur.fetchone())
