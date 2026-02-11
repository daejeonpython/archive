"""
Notifications Router
FCM 알림 및 스케줄 관리
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid

from ..config import get_settings
from ..db import get_db, User, NotificationSchedule, AdherenceLog
from ..services import FCMService

router = APIRouter()
settings = get_settings()


class RegisterDeviceRequest(BaseModel):
    user_id: str
    device_id: str
    platform: str  # ios, android, web
    fcm_token: str


class CreateScheduleItem(BaseModel):
    item_label: str
    title: str
    body: str
    time: str  # HH:MM
    frequency: str  # daily, weekly, custom
    cron: Optional[str] = None
    start_date: str  # YYYY-MM-DD
    end_date: Optional[str] = None


class CreateSchedulesRequest(BaseModel):
    user_id: str
    thread_id: str
    timezone: str = "Asia/Seoul"
    schedules: List[CreateScheduleItem]


class CreateSchedulesResponse(BaseModel):
    schedule_ids: List[str]


class LogAdherenceRequest(BaseModel):
    user_id: str
    thread_id: str
    item_label: str
    date: str  # YYYY-MM-DD
    status: str  # done, skipped, unknown
    note: Optional[str] = None


@router.post("/register-device")
async def register_device(
    request: RegisterDeviceRequest,
    db: Session = Depends(get_db)
):
    """
    FCM 토큰 등록/갱신
    """
    user = db.query(User).filter(User.id == request.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # FCM 토큰 업데이트
    user.fcm_token = request.fcm_token
    user.device_id = request.device_id
    user.platform = request.platform
    db.commit()

    return {"ok": True, "message": "Device registered successfully"}


@router.post("/create-schedules", response_model=CreateSchedulesResponse)
async def create_schedules(
    request: CreateSchedulesRequest,
    db: Session = Depends(get_db)
):
    """
    사용자가 알림을 허용한 뒤, 추천안을 스케줄로 등록
    """
    schedule_ids = []

    for item in request.schedules:
        schedule_id = f"sched_{uuid.uuid4().hex[:8]}"
        schedule = NotificationSchedule(
            id=schedule_id,
            user_id=request.user_id,
            thread_id=request.thread_id,
            item_label=item.item_label,
            title=item.title,
            body=item.body,
            time=item.time,
            frequency=item.frequency,
            cron=item.cron,
            start_date=item.start_date,
            end_date=item.end_date,
            timezone=request.timezone,
            is_active=True
        )
        db.add(schedule)
        schedule_ids.append(schedule_id)

    db.commit()

    return CreateSchedulesResponse(schedule_ids=schedule_ids)


@router.get("/schedules/{user_id}")
async def get_user_schedules(
    user_id: str,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """사용자의 알림 스케줄 조회"""
    query = db.query(NotificationSchedule).filter(
        NotificationSchedule.user_id == user_id
    )
    if is_active is not None:
        query = query.filter(NotificationSchedule.is_active == is_active)

    schedules = query.all()

    return {
        "user_id": user_id,
        "schedules": [
            {
                "id": s.id,
                "thread_id": s.thread_id,
                "item_label": s.item_label,
                "title": s.title,
                "body": s.body,
                "time": s.time,
                "frequency": s.frequency,
                "is_active": s.is_active
            }
            for s in schedules
        ]
    }


@router.post("/test-send")
async def test_send_notification(
    user_id: str,
    title: str,
    body: str,
    db: Session = Depends(get_db)
):
    """테스트 알림 전송"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.fcm_token:
        raise HTTPException(status_code=404, detail="User or FCM token not found")

    fcm_service = FCMService()
    result = await fcm_service.send_notification(
        fcm_token=user.fcm_token,
        title=title,
        body=body
    )

    return result


@router.post("/adherence/log")
async def log_adherence(
    request: LogAdherenceRequest,
    db: Session = Depends(get_db)
):
    """
    환자가 알림 내용을 수행했는지 기록
    """
    log = AdherenceLog(
        user_id=request.user_id,
        thread_id=request.thread_id,
        item_label=request.item_label,
        date=request.date,
        status=request.status,
        note=request.note
    )
    db.add(log)
    db.commit()

    return {"ok": True, "message": "Adherence logged successfully"}


@router.get("/adherence/stats/{thread_id}")
async def get_adherence_stats(
    thread_id: str,
    date_from: str,  # YYYY-MM-DD
    date_to: str,
    db: Session = Depends(get_db)
):
    """
    기간별 수행 통계 조회
    """
    logs = db.query(AdherenceLog).filter(
        AdherenceLog.thread_id == thread_id,
        AdherenceLog.date >= date_from,
        AdherenceLog.date <= date_to
    ).all()

    counts = {"done": 0, "skipped": 0, "unknown": 0}
    for log in logs:
        counts[log.status] = counts.get(log.status, 0) + 1

    total = sum(counts.values())
    completion_rate = counts["done"] / total if total > 0 else 0.0

    return {
        "thread_id": thread_id,
        "date_from": date_from,
        "date_to": date_to,
        "completion_rate": completion_rate,
        "counts": counts
    }
