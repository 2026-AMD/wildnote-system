"""Personal field journal API backed by community.field_journals and journal_entries."""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Any
import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from app.core.authentication import current_principal
from app.core.config import get_dsn
from app.db.models_social import rows_to_list_snake as _rows

router=APIRouter(prefix="/journals",tags=["Community - Journals"])
class JournalCreate(BaseModel):
    title:str=Field(min_length=1,max_length=200)
    description:str|None=None
class JournalUpdate(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=200)
    description:str|None=None
class EntryCreate(BaseModel):
    observationId:uuid.UUID|None=None
    scanId:uuid.UUID|None=None
    speciesKey:str|None=Field(default=None,max_length=120)
    entryText:str|None=Field(default=None,max_length=10000)
    observedAt:datetime|None=None

@router.get("")
def list_journals(principal:dict[str,Any]=Depends(current_principal),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0)):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("SELECT id,owner_user_id,title,description,created_at,updated_at FROM community.field_journals WHERE owner_user_id=%s ORDER BY updated_at DESC LIMIT %s OFFSET %s",(uuid.UUID(principal['id']),limit,offset))
        items=_rows(cur)
    return {"items":items,"count":len(items)}

@router.post("",status_code=status.HTTP_201_CREATED)
def create_journal(body:JournalCreate,principal:dict[str,Any]=Depends(current_principal)):
    title=body.title.strip()
    if not title:raise HTTPException(status_code=422,detail="Title cannot be empty")
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("INSERT INTO community.field_journals(owner_user_id,title,description) VALUES(%s,%s,%s) RETURNING id,owner_user_id,title,description,created_at,updated_at",(uuid.UUID(principal['id']),title,body.description));return _rows(cur)[0]

@router.patch("/{journal_id}")
def update_journal(journal_id:uuid.UUID,body:JournalUpdate,principal:dict[str,Any]=Depends(current_principal)):
    data=body.model_dump(exclude_unset=True)
    if not data:raise HTTPException(status_code=422,detail="At least one field is required")
    if "title" in data and data["title"] is not None:data["title"]=data["title"].strip()
    sets=", ".join(f"{k}=%s" for k in data);params=list(data.values())+[uuid.UUID(principal['id']),journal_id]
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute(f"UPDATE community.field_journals SET {sets},updated_at=now() WHERE owner_user_id=%s AND id=%s RETURNING id,owner_user_id,title,description,created_at,updated_at",params);rows=_rows(cur)
        if not rows:raise HTTPException(status_code=404,detail="Journal not found")
        return rows[0]

@router.get("/{journal_id}/entries")
def list_entries(journal_id:uuid.UUID,principal:dict[str,Any]=Depends(current_principal),limit:int=Query(default=100,ge=1,le=300),offset:int=Query(default=0,ge=0)):
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("SELECT id FROM community.field_journals WHERE id=%s AND owner_user_id=%s",(journal_id,uuid.UUID(principal['id'])))
        if cur.fetchone() is None:raise HTTPException(status_code=404,detail="Journal not found")
        cur.execute("SELECT id,journal_id,observation_id,scan_id,species_key,entry_text,observed_at,created_at FROM community.journal_entries WHERE journal_id=%s ORDER BY created_at DESC LIMIT %s OFFSET %s",(journal_id,limit,offset));return {"items":_rows(cur)}

@router.post("/{journal_id}/entries",status_code=status.HTTP_201_CREATED)
def create_entry(journal_id:uuid.UUID,body:EntryCreate,principal:dict[str,Any]=Depends(current_principal)):
    if not any((body.observationId,body.scanId,body.speciesKey,body.entryText)):
        raise HTTPException(status_code=422,detail="Provide an observation, scan, species or entry text")
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        cur.execute("SELECT id FROM community.field_journals WHERE id=%s AND owner_user_id=%s",(journal_id,uuid.UUID(principal['id'])))
        if cur.fetchone() is None:raise HTTPException(status_code=404,detail="Journal not found")
        cur.execute("INSERT INTO community.journal_entries(journal_id,observation_id,scan_id,species_key,entry_text,observed_at) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id,journal_id,observation_id,scan_id,species_key,entry_text,observed_at,created_at",(journal_id,body.observationId,body.scanId,body.speciesKey,body.entryText,body.observedAt));return _rows(cur)[0]
