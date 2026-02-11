# Patient Care Agentic Workflow

환자를 위한 의료 진료 전사 분석 및 질병 관리 자동화 시스템

## 🎯 프로젝트 개요

안드로이드 앱을 통해 병원 진료를 녹음하고, AI가 전사 텍스트를 분석하여:
1. 의료 정보 추출 (진단, 증상, 처방 등)
2. 생활습관 지침 제안
3. 맞춤형 알림 추천

을 자동으로 수행하는 시스템입니다.

## 🏗️ 아키텍처

```
Android App ←→ Backend API (FastAPI) ←→ LLM Agent Workflow
                     ↓                           ↓
              Backend Services            Upstage Solar Pro
           (STT, RAG, FCM, Storage)      Tavily Search
```

자세한 아키텍처는 [ARCHITECTURE.md](./ARCHITECTURE.md)를 참고하세요.

## 📁 프로젝트 구조

```
claude-project/
├── backend/                    # Backend API 서버
│   ├── api/                   # FastAPI 라우터
│   │   ├── main.py           # 메인 앱
│   │   ├── auth.py           # 인증
│   │   ├── visits.py         # 방문 관리
│   │   ├── threads.py        # 스레드 관리
│   │   └── notifications.py  # 알림 관리
│   ├── services/             # 백엔드 서비스
│   │   ├── stt.py
│   │   ├── rag.py
│   │   ├── storage.py
│   │   └── fcm.py
│   ├── db/                   # 데이터베이스
│   │   ├── database.py
│   │   └── models.py
│   └── config.py             # 설정
├── agentic_workflow/         # LLM Agent Workflow
│   ├── llm_tools.py         # ⭐ LLM 도구 (핵심)
│   ├── models.py
│   ├── nodes.py             # 레거시
│   ├── graph.py             # 레거시
│   └── utils.py
├── main.py                   # CLI 테스트용
└── pyproject.toml
```

## 🚀 빠른 시작

### 1. 환경 설정

```bash
# 저장소 클론
cd /Users/yebin/claude-project

# 가상환경 생성 및 활성화
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# 의존성 설치
pip install -e .
# 또는
uv sync  # uv 사용 시
```

### 2. 환경 변수 설정

`.env` 파일 생성:

```bash
# LLM
UPSTAGE_API_KEY=your_upstage_api_key
UPSTAGE_MODEL=solar-pro
UPSTAGE_BASE_URL=https://api.upstage.ai/v1/solar

# STT (Whisper 사용 시)
OPENAI_API_KEY=your_openai_api_key

# RAG
TAVILY_API_KEY=your_tavily_api_key

# Database
DATABASE_URL=sqlite:///./elder_care.db

# Security
SECRET_KEY=your-secret-key-change-in-production

# FCM
FCM_CREDENTIALS_PATH=./fcm-credentials.json

# Storage
UPLOAD_DIR=./uploads
```

### 3. 서버 실행

```bash
# Backend API 서버 시작
python -m uvicorn backend.api.main:app --reload --port 8000

# 또는
cd backend/api
python main.py
```

서버가 시작되면:
- API 문서: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 📱 안드로이드 앱 연동

### API 엔드포인트

#### 1. 인증
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "user1",
  "password": "password"
}
```

#### 2. 방문 생성
```http
POST /api/visits/create
Content-Type: application/json

{
  "patient_id": "p1",
  "user_id": "user_abc123",
  "started_at": "2026-02-11T09:00:00Z",
  "ended_at": "2026-02-11T09:30:00Z"
}
```

#### 3. 오디오 업로드
```http
POST /api/visits/upload-audio/{visit_id}
Content-Type: multipart/form-data

file: audio.m4a
```

#### 4. 처리 실행
```http
POST /api/visits/process/{visit_id}
Content-Type: application/json

{
  "visit_id": "visit_abc123",
  "skip_stt": false
}
```

응답:
```json
{
  "visit_id": "visit_abc123",
  "cleaned_summary": "...",
  "diagnosis": {"diagnosis_key": "고혈압", "confidence": 0.9},
  "medical_facts": [...],
  "lifestyle_items": [...],
  "notification_recommendations": [...]
}
```

#### 5. 알림 스케줄 생성
```http
POST /api/notifications/create-schedules
Content-Type: application/json

{
  "user_id": "user_abc123",
  "thread_id": "thread_xyz",
  "timezone": "Asia/Seoul",
  "schedules": [
    {
      "item_label": "물 마시기",
      "title": "물 마실 시간이에요",
      "body": "하루 8잔의 물을 마셔주세요",
      "time": "09:00",
      "frequency": "daily",
      "start_date": "2026-02-11"
    }
  ]
}
```

## 🧪 테스트

### CLI 테스트 (레거시)

```bash
python main.py
```

### API 테스트

```bash
# Health check
curl http://localhost:8000/health

# 로그인 테스트
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "test", "password": "test"}'
```

## 🔧 개발

### 의존성 추가

```bash
# pyproject.toml에 추가 후
pip install -e .
```

### 데이터베이스 초기화

서버 시작 시 자동으로 테이블이 생성됩니다. 수동 초기화:

```python
from backend.db import init_db
init_db()
```

## 📚 핵심 컴포넌트

### 1. LLM Tools (`agentic_workflow/llm_tools.py`)
- 순수 AI 작업만 수행 (외부 시스템 호출 없음)
- 7가지 핵심 도구:
  1. 전사 텍스트 정제
  2. 의료 사실 추출
  3. 진단 정규화
  4. 생활습관 추출
  5. RAG 쿼리 생성
  6. RAG 결과 재구성
  7. 알림 추천 생성

### 2. Backend Services (`backend/services/`)
- 외부 시스템 연동
- STT, RAG, Storage, FCM

### 3. API Routers (`backend/api/`)
- REST API 엔드포인트
- Auth, Visits, Threads, Notifications

## 🔒 보안

- JWT 기반 인증
- HTTPS 권장 (Production)
- 의료 데이터 암호화 권장
- CORS 설정

## 📄 라이센스

MIT License

## 🤝 기여

이슈 및 PR 환영합니다!

## 📞 문의

GitHub Issues에 등록해주세요.

---

**Note**: 이 프로젝트는 의료 진단 도구가 아닌 보조 도구입니다. 실제 의료 결정은 반드시 의료 전문가와 상의하세요.
