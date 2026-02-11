"""
Authentication Router
사용자 인증 및 토큰 관리
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta
import jwt
import uuid

from ..config import get_settings
from ..db import get_db, User, Patient

router = APIRouter()
settings = get_settings()


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    user_id: str
    token_type: str = "bearer"


def create_access_token(user_id: str) -> str:
    """JWT 토큰 생성"""
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": user_id,
        "exp": expire
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    사용자 로그인

    MVP: 간단한 인증 (실제로는 bcrypt 등 사용)
    """
    # DB에서 사용자 조회
    user = db.query(User).filter(User.username == request.username).first()

    if not user:
        # MVP: 사용자가 없으면 자동 생성
        user_id = f"user_{uuid.uuid4().hex[:8]}"
        user = User(
            id=user_id,
            username=request.username,
            hashed_password=request.password,  # MVP: 실제로는 해싱 필요
            role="caregiver"
        )
        db.add(user)

        # 1:1 관계: Patient도 자동 생성
        patient = Patient(
            id=user_id,  # user_id와 동일
            name=request.username  # 기본값으로 username 사용
        )
        db.add(patient)

        db.commit()
        db.refresh(user)

    # 비밀번호 확인 (MVP: 단순 비교)
    if user.hashed_password != request.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    # Patient가 없으면 생성 (기존 사용자용)
    existing_patient = db.query(Patient).filter(Patient.id == user.id).first()
    if not existing_patient:
        patient = Patient(
            id=user.id,
            name=request.username
        )
        db.add(patient)
        db.commit()

    # JWT 토큰 생성
    access_token = create_access_token(user.id)

    return LoginResponse(
        access_token=access_token,
        user_id=user.id
    )


@router.post("/register")
async def register(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    """사용자 등록"""
    # 중복 확인
    existing = db.query(User).filter(User.username == request.username).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )

    # 새 사용자 생성
    user_id = f"user_{uuid.uuid4().hex[:8]}"
    user = User(
        id=user_id,
        username=request.username,
        hashed_password=request.password,  # MVP: 실제로는 해싱 필요
        role="caregiver"
    )
    db.add(user)

    # 1:1 관계: Patient도 자동 생성
    patient = Patient(
        id=user_id,  # user_id와 동일
        name=request.username  # 기본값으로 username 사용
    )
    db.add(patient)

    db.commit()

    return {"message": "User registered successfully", "user_id": user.id}
