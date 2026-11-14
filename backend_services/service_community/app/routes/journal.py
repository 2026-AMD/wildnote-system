"""Personal field journal API backed by community.field_journals and journal_entries."""
# Nạp thành phần cần dùng: annotations.
from __future__ import annotations
# Nạp thành phần cần dùng: uuid.
import uuid
# Nạp thành phần cần dùng: datetime.
from datetime import datetime
# Nạp thành phần cần dùng: Any.
from typing import Any
# Nạp thành phần cần dùng: psycopg.
import psycopg
# Nạp thành phần cần dùng: APIRouter, Depends, HTTPException.
from fastapi import APIRouter, Depends, HTTPException, Query, status
# Nạp thành phần cần dùng: BaseModel, Field.
from pydantic import BaseModel, Field
# Nạp thành phần cần dùng: current_principal.
from app.core.authentication import current_principal
# Nạp thành phần cần dùng: get_dsn.
from app.core.config import get_dsn
# Nạp thành phần cần dùng: rows_to_list_snake.
from app.db.models_social import rows_to_list_snake as _rows

# Gán giá trị cho router.
router=APIRouter(prefix="/journals",tags=["Community - Journals"])
# Định nghĩa lớp JournalCreate để nhóm dữ liệu và hành vi liên quan.
class JournalCreate(BaseModel):
    # Gán giá trị cho title.
    title:str=Field(min_length=1,max_length=200)
    # Gán giá trị cho description.
    description:str|None=None
# Định nghĩa lớp JournalUpdate để nhóm dữ liệu và hành vi liên quan.
class JournalUpdate(BaseModel):
    # Gán giá trị cho title.
    title:str|None=Field(default=None,min_length=1,max_length=200)
    # Gán giá trị cho description.
    description:str|None=None
# Định nghĩa lớp EntryCreate để nhóm dữ liệu và hành vi liên quan.
class EntryCreate(BaseModel):
    # Gán giá trị cho observationId.
    observationId:uuid.UUID|None=None
    # Gán giá trị cho scanId.
    scanId:uuid.UUID|None=None
    # Gán giá trị cho speciesKey.
    speciesKey:str|None=Field(default=None,max_length=120)
    # Gán giá trị cho entryText.
    entryText:str|None=Field(default=None,max_length=10000)
    # Gán giá trị cho observedAt.
    observedAt:datetime|None=None

@router.get("")
def list_journals(principal:dict[str,Any]=Depends(current_principal),limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0)):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT id,owner_user_id,title,description,created_at,updated_at FROM community.field_journals WHERE owner_user_id=%s ORDER BY updated_at DESC LIMIT %s OFFSET %s",(uuid.UUID(principal['id']),limit,offset))
        # Gán giá trị cho items.
        items=_rows(cur)
    # Trả kết quả cho nơi gọi hàm.
    return {"items":items,"count":len(items)}

@router.post("",status_code=status.HTTP_201_CREATED)
def create_journal(body:JournalCreate,principal:dict[str,Any]=Depends(current_principal)):
    # Gán giá trị cho title.
    title=body.title.strip()
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not title:raise HTTPException(status_code=422,detail="Title cannot be empty")
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("INSERT INTO community.field_journals(owner_user_id,title,description) VALUES(%s,%s,%s) RETURNING id,owner_user_id,title,description,created_at,updated_at",(uuid.UUID(principal['id']),title,body.description));return _rows(cur)[0]

@router.patch("/{journal_id}")
def update_journal(journal_id:uuid.UUID,body:JournalUpdate,principal:dict[str,Any]=Depends(current_principal)):
    # Gán giá trị cho data.
    data=body.model_dump(exclude_unset=True)
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not data:raise HTTPException(status_code=422,detail="At least one field is required")
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if "title" in data and data["title"] is not None:data["title"]=data["title"].strip()
    # Gán giá trị cho sets.
    sets=", ".join(f"{k}=%s" for k in data);params=list(data.values())+[uuid.UUID(principal['id']),journal_id]
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute(f"UPDATE community.field_journals SET {sets},updated_at=now() WHERE owner_user_id=%s AND id=%s RETURNING id,owner_user_id,title,description,created_at,updated_at",params);rows=_rows(cur)
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if not rows:raise HTTPException(status_code=404,detail="Journal not found")
        # Trả kết quả cho nơi gọi hàm.
        return rows[0]

@router.get("/{journal_id}/entries")
def list_entries(journal_id:uuid.UUID,principal:dict[str,Any]=Depends(current_principal),limit:int=Query(default=100,ge=1,le=300),offset:int=Query(default=0,ge=0)):
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT id FROM community.field_journals WHERE id=%s AND owner_user_id=%s",(journal_id,uuid.UUID(principal['id'])))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:raise HTTPException(status_code=404,detail="Journal not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT id,journal_id,observation_id,scan_id,species_key,entry_text,observed_at,created_at FROM community.journal_entries WHERE journal_id=%s ORDER BY created_at DESC LIMIT %s OFFSET %s",(journal_id,limit,offset));return {"items":_rows(cur)}

@router.post("/{journal_id}/entries",status_code=status.HTTP_201_CREATED)
def create_entry(journal_id:uuid.UUID,body:EntryCreate,principal:dict[str,Any]=Depends(current_principal)):
    # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
    if not any((body.observationId,body.scanId,body.speciesKey,body.entryText)):
        # Báo lỗi để nơi gọi xử lý.
        raise HTTPException(status_code=422,detail="Provide an observation, scan, species or entry text")
    # Mở tài nguyên trong phạm vi được quản lý tự động.
    with psycopg.connect(get_dsn(),connect_timeout=10) as conn,conn.cursor() as cur:
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("SELECT id FROM community.field_journals WHERE id=%s AND owner_user_id=%s",(journal_id,uuid.UUID(principal['id'])))
        # Kiểm tra điều kiện để chọn nhánh xử lý phù hợp.
        if cur.fetchone() is None:raise HTTPException(status_code=404,detail="Journal not found")
        # Gọi cur.execute để thực hiện bước xử lý.
        cur.execute("INSERT INTO community.journal_entries(journal_id,observation_id,scan_id,species_key,entry_text,observed_at) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id,journal_id,observation_id,scan_id,species_key,entry_text,observed_at,created_at",(journal_id,body.observationId,body.scanId,body.speciesKey,body.entryText,body.observedAt));return _rows(cur)[0]
