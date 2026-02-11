"""
FastAPI Main Application
안드로이드 앱을 위한 REST API 서버
"""
from dotenv import load_dotenv

# .env 파일 로드 (최우선)
load_dotenv()

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import init_db, get_db
from .auth import router as auth_router
from .visits import router as visits_router
from .threads import router as threads_router
from .notifications import router as notifications_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Elder Care Agentic Workflow API"
)

# CORS 설정 (안드로이드 앱 연동)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production: 특정 도메인만 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """서버 시작 시 DB 초기화"""
    init_db()
    print(f"✅ {settings.app_name} v{settings.app_version} started")


@app.get("/")
async def root():
    """Health check"""
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version
    }


@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """상세 헬스 체크"""
    return {
        "status": "healthy",
        "database": "connected",
        "app": settings.app_name
    }


# 라우터 등록
app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(visits_router, prefix="/api/visits", tags=["Visits"])
app.include_router(threads_router, prefix="/api/threads", tags=["Threads"])
app.include_router(notifications_router, prefix="/api/notifications", tags=["Notifications"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
