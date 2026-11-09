"""Community manager APIs: moderation queue, reports, events and challenges."""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any, Literal
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from app.core.authentication import require_permissions, require_roles
from app.core.config import get_dsn
from app.db.models_social import row_to_dict as _record

router=APIRouter(prefix="/admin",tags=["Admin - Community"])
class ContentModeration(BaseModel):
    status: Literal["pending","active","hidden","deleted"]
    reason: str|None=Field(default=None,max_length=2000)
class ReportReview(BaseModel):
    status: Literal["in_review","resolved","dismissed"]
    resolution: str|None=Field(default=None,max_length=2000)
class EventBody(BaseModel):
    title:str=Field(min_length=1,max_length=200)
    description:str|None=None
    startsAt:datetime
    endsAt:datetime|None=None
    locationLabel:str|None=Field(default=None,max_length=255)
    status:Literal["draft","active","cancelled"]="active"
class EventPatch(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=200)
    description:str|None=None
    startsAt:datetime|None=None
    endsAt:datetime|None=None
    locationLabel:str|None=Field(default=None,max_length=255)
    status:Literal["draft","active","cancelled"]|None=None
class ChallengeBody(BaseModel):
    title:str=Field(min_length=1,max_length=200)
    description:str|None=None
    startsAt:datetime
    endsAt:datetime
    rewardXp:int=Field(default=0,ge=0,le=100000)
    status:Literal["draft","active","cancelled"]="active"
    targetSpeciesKey:str|None=None
class ChallengePatch(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=200)
    description:str|None=None
    startsAt:datetime|None=None
    endsAt:datetime|None=None
    rewardXp:int|None=Field(default=None,ge=0,le=100000)
    status:Literal["draft","active","cancelled"]|None=None
    targetSpeciesKey:str|None=None

def _ensure_range(starts:datetime, ends:datetime|None):
    if ends is not None and ends < starts: raise HTTPException(status_code=422,detail="endsAt must not precede startsAt")

@router.get("/dashboard")
def dashboard(_:dict[str,Any]=Depends(require_roles("community_manager"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        result={}
        for key,sql in (("activePosts","SELECT count(*) FROM community.posts WHERE status='active'"),("hiddenPosts","SELECT count(*) FROM community.posts WHERE status='hidden'"),("totalPosts","SELECT count(*) FROM community.posts"),("pendingReports","SELECT count(*) FROM community.content_reports WHERE status IN ('open','in_review')"),("activeEvents","SELECT count(*) FROM community.events WHERE status='active'"),("activeChallenges","SELECT count(*) FROM community.conservation_challenges WHERE status='active'"),("openTickets","SELECT count(*) FROM community.support_tickets WHERE status IN ('open','in_progress')")):
            cur.execute(sql);result[key]=cur.fetchone()[0]
    return result

@router.get("/posts")
def admin_posts(content_status:str=Query(default="pending",alias="status",pattern="^(pending|active|hidden|deleted)$"),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.posts.moderate"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("""SELECT p.id,p.author_user_id,p.body,p.visibility,p.status,p.created_at,p.updated_at,
                              p.moderation_reason,u.display_name AS author_display_name,
                              (SELECT '/posts/media/' || pm.object_key FROM community.post_media pm
                               WHERE pm.post_id=p.id AND pm.media_type='image' ORDER BY pm.sort_order LIMIT 1) AS image_url
                       FROM community.posts p LEFT JOIN auth.users u ON u.id=p.author_user_id::text
                       WHERE p.status=%s ORDER BY p.created_at DESC LIMIT %s OFFSET %s""",(content_status,limit,offset));items=[_record(cur,r) for r in cur.fetchall()]
        cur.execute("SELECT count(*) FROM community.posts WHERE status=%s",(content_status,));total=cur.fetchone()[0]
    return {"items":items,"total":total,"limit":limit,"offset":offset}

@router.patch("/posts/{post_id}")
def moderate_post(post_id:uuid.UUID,body:ContentModeration,principal:dict[str,Any]=Depends(require_permissions("community.posts.moderate"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("UPDATE community.posts SET status=%s,moderation_reason=%s,moderated_by=%s,moderated_at=now(),updated_at=now() WHERE id=%s RETURNING id,status,moderation_reason,moderated_at",(body.status,body.reason,principal["id"],post_id));row=cur.fetchone()
        if row is None:raise HTTPException(status_code=404,detail="Post not found")
        return _record(cur,row)

@router.get("/comments")
def admin_comments(content_status:str=Query(default="active",alias="status",pattern="^(active|hidden|deleted)$"),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.comments.moderate"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("SELECT id,post_id,author_user_id,parent_comment_id,body,status,created_at,moderation_reason FROM community.comments WHERE status=%s ORDER BY created_at DESC LIMIT %s OFFSET %s",(content_status,limit,offset));items=[_record(cur,r) for r in cur.fetchall()]
        cur.execute("SELECT count(*) FROM community.comments WHERE status=%s",(content_status,));total=cur.fetchone()[0]
    return {"items":items,"total":total,"limit":limit,"offset":offset}

@router.patch("/comments/{comment_id}")
def moderate_comment(comment_id:uuid.UUID,body:ContentModeration,principal:dict[str,Any]=Depends(require_permissions("community.comments.moderate"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("UPDATE community.comments SET status=%s,moderation_reason=%s,moderated_by=%s,moderated_at=now(),updated_at=now() WHERE id=%s RETURNING id,status,moderation_reason,moderated_at",(body.status,body.reason,principal["id"],comment_id));row=cur.fetchone()
        if row is None:raise HTTPException(status_code=404,detail="Comment not found")
        return _record(cur,row)

@router.get("/reports")
def admin_reports(report_status:str=Query(default="open",alias="status",pattern="^(open|in_review|resolved|dismissed)$"),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.posts.moderate","community.comments.moderate"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("SELECT id,reporter_user_id,subject_type,subject_id,reason_code,details,status,assigned_to,resolution,created_at,updated_at FROM community.content_reports WHERE status=%s ORDER BY created_at DESC LIMIT %s OFFSET %s",(report_status,limit,offset));items=[_record(cur,r) for r in cur.fetchall()]
        cur.execute("SELECT count(*) FROM community.content_reports WHERE status=%s",(report_status,));total=cur.fetchone()[0]
    return {"items":items,"total":total,"limit":limit,"offset":offset}

@router.patch("/reports/{report_id}")
def review_report(report_id:uuid.UUID,body:ReportReview,principal:dict[str,Any]=Depends(require_permissions("community.posts.moderate","community.comments.moderate"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("UPDATE community.content_reports SET status=%s,resolution=%s,assigned_to=%s,resolved_at=CASE WHEN %s IN ('resolved','dismissed') THEN now() ELSE NULL END,updated_at=now() WHERE id=%s RETURNING id,status,resolution,assigned_to,resolved_at",(body.status,body.resolution,principal["id"],body.status,report_id));row=cur.fetchone()
        if row is None:raise HTTPException(status_code=404,detail="Report not found")
        return _record(cur,row)

@router.get("/events")
def admin_events(limit:int=Query(default=100,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.events.manage"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("""SELECT e.id,e.title,e.description,e.starts_at,e.ends_at,e.location_label,e.status,e.created_at,
                              (SELECT count(*) FROM community.event_participants p WHERE p.event_id=e.id) AS participants
                       FROM community.events e ORDER BY e.starts_at DESC LIMIT %s OFFSET %s""",(limit,offset));items=[_record(cur,r) for r in cur.fetchall()]
        cur.execute("SELECT count(*) FROM community.events");total=cur.fetchone()[0]
    return {"items":items,"count":len(items),"total":total,"limit":limit,"offset":offset}

@router.post("/events",status_code=status.HTTP_201_CREATED)
def create_event(body:EventBody,principal:dict[str,Any]=Depends(require_permissions("community.events.manage"))):
    _ensure_range(body.startsAt,body.endsAt)
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("INSERT INTO community.events(created_by_user_id,title,description,starts_at,ends_at,location_label,status) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id,title,description,starts_at,ends_at,location_label,status,created_at",(uuid.UUID(principal["id"]),body.title.strip(),body.description,body.startsAt,body.endsAt,body.locationLabel,body.status));return _record(cur,cur.fetchone())

@router.patch("/events/{event_id}")
def update_event(event_id:uuid.UUID,body:EventPatch,principal:dict[str,Any]=Depends(require_permissions("community.events.manage"))):
    data=body.model_dump(exclude_unset=True,by_alias=True)
    if not data:raise HTTPException(status_code=422,detail="At least one field is required")
    values={"title":"title","description":"description","startsAt":"starts_at","endsAt":"ends_at","locationLabel":"location_label","status":"status"}
    sets=", ".join(f"{values[k]}=%({k})s" for k in data);data.update(event_id=event_id)
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("SELECT starts_at,ends_at FROM community.events WHERE id=%s",(event_id,));old=cur.fetchone()
        if old is None:raise HTTPException(status_code=404,detail="Event not found")
        starts=data.get("startsAt",old[0]);ends=data.get("endsAt",old[1]);_ensure_range(starts,ends)
        cur.execute(f"UPDATE community.events SET {sets} WHERE id=%(event_id)s RETURNING id,title,description,starts_at,ends_at,location_label,status,created_at",data);return _record(cur,cur.fetchone())

@router.get("/challenges")
def admin_challenges(limit:int=Query(default=100,ge=1,le=200),offset:int=Query(default=0,ge=0),_:dict[str,Any]=Depends(require_permissions("community.challenges.manage"))):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("""SELECT c.id,c.title,c.description,c.starts_at,c.ends_at,c.reward_xp,c.status,c.badge_code,c.badge_code AS target_species_key,c.created_at,
                              (SELECT count(*) FROM community.challenge_participants p WHERE p.challenge_id=c.id) AS participants
                       FROM community.conservation_challenges c ORDER BY c.starts_at DESC LIMIT %s OFFSET %s""",(limit,offset));items=[_record(cur,r) for r in cur.fetchall()]
        cur.execute("SELECT count(*) FROM community.conservation_challenges");total=cur.fetchone()[0]
    return {"items":items,"count":len(items),"total":total,"limit":limit,"offset":offset}

@router.post("/challenges",status_code=status.HTTP_201_CREATED)
def create_challenge(body:ChallengeBody,_:dict[str,Any]=Depends(require_permissions("community.challenges.manage"))):
    _ensure_range(body.startsAt,body.endsAt)
    if body.endsAt is None:raise HTTPException(status_code=422,detail="endsAt is required")
    target_sp = body.targetSpeciesKey.strip() if body.targetSpeciesKey else None
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("INSERT INTO community.conservation_challenges(title,description,starts_at,ends_at,reward_xp,status,badge_code) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id,title,description,starts_at,ends_at,reward_xp,status,badge_code,badge_code AS target_species_key,created_at",(body.title.strip(),body.description,body.startsAt,body.endsAt,body.rewardXp,body.status,target_sp));return _record(cur,cur.fetchone())

@router.patch("/challenges/{challenge_id}")
def update_challenge(challenge_id:uuid.UUID,body:ChallengePatch,_:dict[str,Any]=Depends(require_permissions("community.challenges.manage"))):
    data=body.model_dump(exclude_unset=True,by_alias=True)
    if not data:raise HTTPException(status_code=422,detail="At least one field is required")
    cols={"title":"title","description":"description","startsAt":"starts_at","endsAt":"ends_at","rewardXp":"reward_xp","status":"status","targetSpeciesKey":"badge_code"};sets=", ".join(f"{cols[k]}=%({k})s" for k in data);data["challenge_id"]=challenge_id
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("SELECT starts_at,ends_at FROM community.conservation_challenges WHERE id=%s",(challenge_id,));old=cur.fetchone()
        if old is None:raise HTTPException(status_code=404,detail="Challenge not found")
        _ensure_range(data.get("startsAt",old[0]),data.get("endsAt",old[1]))
        cur.execute(f"UPDATE community.conservation_challenges SET {sets} WHERE id=%(challenge_id)s RETURNING id,title,description,starts_at,ends_at,reward_xp,status,badge_code,badge_code AS target_species_key,created_at",data);return _record(cur,cur.fetchone())
