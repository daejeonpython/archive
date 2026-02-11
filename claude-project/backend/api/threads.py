"""
Threads Router
질병 관리 스레드 관리
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import uuid

from ..config import get_settings
from ..db import get_db, Thread, Patient

router = APIRouter()
settings = get_settings()


class FindThreadRequest(BaseModel):
    patient_id: str
    diagnosis_key: str


class FindThreadResponse(BaseModel):
    found: bool
    thread_id: Optional[str] = None


class UpsertThreadRequest(BaseModel):
    patient_id: str
    visit_id: str
    diagnosis_key: str
    clean_summary: str
    medical_facts: List[dict]


class UpsertThreadResponse(BaseModel):
    thread_id: str
    action: str  # created or updated


@router.post("/find", response_model=FindThreadResponse)
async def find_thread(
    request: FindThreadRequest,
    db: Session = Depends(get_db)
):
    """
    환자 + 진단키 기준으로 thread 존재 여부 조회
    """
    thread = db.query(Thread).filter(
        Thread.patient_id == request.patient_id,
        Thread.diagnosis_key == request.diagnosis_key,
        Thread.status == "active"
    ).first()

    if thread:
        return FindThreadResponse(found=True, thread_id=thread.id)
    else:
        return FindThreadResponse(found=False, thread_id=None)


@router.post("/upsert", response_model=UpsertThreadResponse)
async def upsert_thread(
    request: UpsertThreadRequest,
    db: Session = Depends(get_db)
):
    """
    Thread가 있으면 업데이트, 없으면 생성
    visit의 요약과 medical_facts를 thread에 누적 저장
    """
    # 기존 thread 조회
    thread = db.query(Thread).filter(
        Thread.patient_id == request.patient_id,
        Thread.diagnosis_key == request.diagnosis_key,
        Thread.status == "active"
    ).first()

    if thread:
        # 업데이트
        thread.visit_ids = thread.visit_ids or []
        thread.summaries = thread.summaries or []
        thread.medical_facts = thread.medical_facts or []

        thread.visit_ids.append(request.visit_id)
        thread.summaries.append(request.clean_summary)
        thread.medical_facts.extend(request.medical_facts)

        db.commit()
        action = "updated"
    else:
        # 생성
        thread_id = f"thread_{uuid.uuid4().hex[:8]}"
        thread = Thread(
            id=thread_id,
            patient_id=request.patient_id,
            diagnosis_key=request.diagnosis_key,
            status="active",
            visit_ids=[request.visit_id],
            summaries=[request.clean_summary],
            medical_facts=request.medical_facts,
            guidelines=[]
        )
        db.add(thread)
        db.commit()
        action = "created"

    return UpsertThreadResponse(
        thread_id=thread.id,
        action=action
    )


@router.get("/{thread_id}")
async def get_thread(
    thread_id: str,
    db: Session = Depends(get_db)
):
    """스레드 정보 조회"""
    thread = db.query(Thread).filter(Thread.id == thread_id).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")

    return {
        "id": thread.id,
        "patient_id": thread.patient_id,
        "diagnosis_key": thread.diagnosis_key,
        "status": thread.status,
        "visit_ids": thread.visit_ids,
        "summaries": thread.summaries,
        "medical_facts": thread.medical_facts,
        "guidelines": thread.guidelines,
        "created_at": thread.created_at.isoformat(),
        "updated_at": thread.updated_at.isoformat()
    }


@router.post("/{thread_id}/close")
async def close_thread(
    thread_id: str,
    db: Session = Depends(get_db)
):
    """스레드 종료"""
    thread = db.query(Thread).filter(Thread.id == thread_id).first()
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")

    thread.status = "closed"
    from datetime import datetime
    thread.closed_at = datetime.utcnow()
    db.commit()

    return {"message": "Thread closed successfully"}


@router.get("/patient/{patient_id}")
async def get_patient_threads(
    patient_id: str,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """환자의 모든 스레드 조회"""
    query = db.query(Thread).filter(Thread.patient_id == patient_id)
    if status:
        query = query.filter(Thread.status == status)

    threads = query.all()

    return {
        "patient_id": patient_id,
        "threads": [
            {
                "id": t.id,
                "diagnosis_key": t.diagnosis_key,
                "status": t.status,
                "created_at": t.created_at.isoformat(),
                "updated_at": t.updated_at.isoformat()
            }
            for t in threads
        ]
    }
