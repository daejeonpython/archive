"""
SQLAlchemy Database Models
"""
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey, Boolean, JSON, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    """사용자 (보호자 또는 환자)"""
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="caregiver")  # caregiver or patient
    created_at = Column(DateTime, default=datetime.utcnow)

    # FCM
    fcm_token = Column(String, nullable=True)
    device_id = Column(String, nullable=True)
    platform = Column(String, nullable=True)  # ios, android, web


class Patient(Base):
    """환자 정보 (1 user = 1 patient)"""
    __tablename__ = "patients"

    id = Column(String, ForeignKey("users.id"), primary_key=True)  # users.id와 동일
    name = Column(String, nullable=False)
    birth_date = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    visits = relationship("Visit", back_populates="patient")
    threads = relationship("Thread", back_populates="patient")


class Visit(Base):
    """병원 방문 기록"""
    __tablename__ = "visits"

    id = Column(String, primary_key=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)

    # 오디오 및 전사
    audio_url = Column(String, nullable=True)
    transcript = Column(Text, nullable=True)
    stt_meta = Column(JSON, nullable=True)

    # 타임스탬프
    started_at = Column(DateTime, nullable=False)
    ended_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="visits")


class Thread(Base):
    """질병 관리 스레드"""
    __tablename__ = "threads"

    id = Column(String, primary_key=True)
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False)
    diagnosis_key = Column(String, nullable=False)  # 정규화된 진단명
    status = Column(String, default="active")  # active, closed

    # 누적 데이터
    visit_ids = Column(JSON, default=list)  # 관련된 visit ID 목록
    summaries = Column(JSON, default=list)  # 각 visit의 요약
    medical_facts = Column(JSON, default=list)  # 의료 사실 누적
    guidelines = Column(JSON, default=list)  # 생활습관 지침

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)

    patient = relationship("Patient", back_populates="threads")
    schedules = relationship("NotificationSchedule", back_populates="thread")


class NotificationSchedule(Base):
    """알림 스케줄"""
    __tablename__ = "notification_schedules"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    thread_id = Column(String, ForeignKey("threads.id"), nullable=False)

    item_label = Column(String, nullable=False)  # 예: "물 마시기"
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)

    time = Column(String, nullable=False)  # HH:MM
    frequency = Column(String, default="daily")  # daily, weekly, custom
    cron = Column(String, nullable=True)  # custom 일 때

    start_date = Column(String, nullable=False)  # YYYY-MM-DD
    end_date = Column(String, nullable=True)  # YYYY-MM-DD or null

    timezone = Column(String, default="Asia/Seoul")
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    thread = relationship("Thread", back_populates="schedules")


class AdherenceLog(Base):
    """생활습관 수행 로그"""
    __tablename__ = "adherence_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    thread_id = Column(String, ForeignKey("threads.id"), nullable=False)

    item_label = Column(String, nullable=False)
    date = Column(String, nullable=False)  # YYYY-MM-DD
    status = Column(String, nullable=False)  # done, skipped, unknown
    note = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
