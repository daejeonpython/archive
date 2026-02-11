# Elder Care Agentic Workflow - Architecture

## 개요

노인 환자를 위한 의료 진료 전사 분석 및 질병 관리 자동화 시스템입니다.
안드로이드 앱을 통해 병원 진료를 녹음하고, AI가 전사 텍스트를 분석하여 의료 정보를 추출하고 생활습관 지침을 제안합니다.

## 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                     Android Application                      │
│  - 녹음 및 업로드                                              │
│  - 처리 결과 표시                                              │
│  - FCM 알림 수신                                              │
│  - 생활습관 수행 기록                                          │
└─────────────────────┬───────────────────────────────────────┘
                      │ REST API
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                     Backend API Server                       │
│                      (FastAPI)                               │
│  ┌─────────────┬──────────────┬─────────────┬──────────────┐│
│  │    Auth     │   Visits     │  Threads    │ Notifications││
│  │   Router    │   Router     │  Router     │   Router     ││
│  └─────────────┴──────────────┴─────────────┴──────────────┘│
│                                                               │
│  ┌───────────────────────────────────────────────────────┐  │
│  │          LLM Agent Workflow Orchestration             │  │
│  └───────────────────────────────────────────────────────┘  │
└────────┬──────────────┬──────────────┬──────────────┬───────┘
         │              │              │              │
         ▼              ▼              ▼              ▼
    ┌────────┐    ┌─────────┐   ┌─────────┐   ┌──────────┐
    │Database│    │   STT   │   │   RAG   │   │   FCM    │
    │(SQLite)│    │ Service │   │ Service │   │ Service  │
    └────────┘    └─────────┘   └─────────┘   └──────────┘
                       │              │
                       ▼              ▼
                  Whisper API    Tavily Search
```

## 계층 구조

### 1. **Android App (Frontend)**
- **역할**: 사용자 인터페이스 및 데이터 수집
- **기능**:
  - 병원 진료 녹음
  - 오디오 파일 업로드
  - 처리 결과 확인 (진단, 생활습관 지침)
  - 알림 설정 및 수신
  - 생활습관 수행 기록
- **기술**: Kotlin, Jetpack Compose, Retrofit, FCM

### 2. **Backend API Server (FastAPI)**
- **역할**: REST API 제공 및 비즈니스 로직 처리
- **주요 라우터**:
  - `/api/auth`: 인증 및 토큰 관리
  - `/api/visits`: 방문 생성, 오디오 업로드, 처리
  - `/api/threads`: 질병 관리 스레드 CRUD
  - `/api/notifications`: 알림 스케줄 및 FCM 관리

### 3. **LLM Agent Workflow**
- **역할**: AI 기반 의료 정보 추출 및 분석
- **도구** (`agentic_workflow/llm_tools.py`):
  1. `clean_and_summarize_transcript`: 전사 텍스트 정제
  2. `extract_medical_facts`: 의료 사실 구조화
  3. `normalize_diagnosis_key`: 진단명 정규화
  4. `extract_lifestyle_items`: 생활습관 추출
  5. `build_rag_query_for_lifestyle`: RAG 검색 쿼리 생성
  6. `synthesize_lifestyle_from_rag`: RAG 결과 재구성
  7. `propose_notification_recommendations`: 알림 추천 생성

### 4. **Backend Services**
- **STT Service** (`backend/services/stt.py`):
  - Whisper API 또는 Upstage STT를 통한 음성-텍스트 변환
- **RAG Service** (`backend/services/rag.py`):
  - Tavily Search를 통한 의료 가이드라인 검색
  - 향후 Vector DB (Pinecone, Weaviate) 연동 가능
- **Storage Service** (`backend/services/storage.py`):
  - 오디오 파일 저장 (로컬 또는 S3)
  - Presigned URL 발급
- **FCM Service** (`backend/services/fcm.py`):
  - Firebase Cloud Messaging을 통한 푸시 알림

### 5. **Database (SQLAlchemy + SQLite)**
- **테이블**:
  - `users`: 사용자 (보호자/환자)
  - `patients`: 환자 정보
  - `visits`: 병원 방문 기록
  - `threads`: 질병 관리 스레드
  - `notification_schedules`: 알림 스케줄
  - `adherence_logs`: 생활습관 수행 로그

## 핵심 워크플로우

### 1. 병원 방문 처리 플로우

```
Android App                Backend API                LLM Workflow           Services
    │                          │                          │                    │
    │ 1. POST /visits/create   │                          │                    │
    ├─────────────────────────>│                          │                    │
    │   (patient_id, times)    │                          │                    │
    │                          │ Create Visit             │                    │
    │                          │ Generate Upload URL      │                    │
    │<─────────────────────────┤                          │                    │
    │   (visit_id, upload_url) │                          │                    │
    │                          │                          │                    │
    │ 2. Upload Audio File     │                          │                    │
    ├─────────────────────────>│                          │                    │
    │                          │ Save to Storage ─────────┼───────────────────>│
    │                          │                          │                    │
    │ 3. POST /visits/process  │                          │                    │
    ├─────────────────────────>│                          │                    │
    │   (visit_id)             │                          │                    │
    │                          │ STT Transcribe ──────────┼───────────────────>│
    │                          │<─────────────────────────┼────────────────────┤
    │                          │   (transcript)           │                    │
    │                          │                          │                    │
    │                          │ Execute LLM Workflow ────>│                    │
    │                          │                          │ 1. Clean Text      │
    │                          │                          │ 2. Extract Medical │
    │                          │                          │ 3. Normalize Diag  │
    │                          │                          │ 4. Extract Lifestyle│
    │                          │                          │ 5. RAG Search ─────>│
    │                          │                          │<────────────────────┤
    │                          │                          │ 6. Synthesize      │
    │                          │                          │ 7. Propose Notif   │
    │                          │<─────────────────────────┤                    │
    │                          │   (results)              │                    │
    │<─────────────────────────┤                          │                    │
    │   (diagnosis, guidelines,│                          │                    │
    │    notification_recs)    │                          │                    │
    │                          │                          │                    │
    │ 4. User accepts notifs   │                          │                    │
    │ POST /notifications/     │                          │                    │
    │      create-schedules    │                          │                    │
    ├─────────────────────────>│                          │                    │
    │                          │ Create Schedules         │                    │
    │                          │ (DB insert)              │                    │
    │<─────────────────────────┤                          │                    │
```

## 디렉토리 구조

```
/Users/yebin/claude-project/
├── backend/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI 앱 엔트리 포인트
│   │   ├── auth.py              # 인증 라우터
│   │   ├── visits.py            # 방문 관리 라우터
│   │   ├── threads.py           # 스레드 관리 라우터
│   │   └── notifications.py     # 알림 관리 라우터
│   ├── services/
│   │   ├── __init__.py
│   │   ├── stt.py               # STT 서비스
│   │   ├── rag.py               # RAG 검색 서비스
│   │   ├── storage.py           # 파일 스토리지 서비스
│   │   └── fcm.py               # FCM 알림 서비스
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py          # DB 연결 및 세션
│   │   └── models.py            # SQLAlchemy 모델
│   └── config.py                # 설정 관리
├── agentic_workflow/
│   ├── __init__.py
│   ├── models.py                # State 모델 (레거시)
│   ├── nodes.py                 # 워크플로우 노드 (레거시)
│   ├── graph.py                 # LangGraph 그래프 (레거시)
│   ├── llm_tools.py             # ⭐ LLM 도구 (순수 AI 작업)
│   └── utils.py                 # 유틸리티
├── main.py                      # 개발/테스트용 CLI
├── pyproject.toml
├── .env
└── ARCHITECTURE.md              # 이 문서
```

## LLM Tools vs Backend Tools

### LLM Tools (순수 AI 작업)
- **위치**: `agentic_workflow/llm_tools.py`
- **특징**: 외부 시스템 호출 없음, LLM만 사용
- **목록**:
  1. `clean_and_summarize_transcript`
  2. `extract_medical_facts`
  3. `normalize_diagnosis_key`
  4. `extract_lifestyle_items`
  5. `build_rag_query_for_lifestyle`
  6. `synthesize_lifestyle_from_rag`
  7. `propose_notification_recommendations`

### Backend Tools (외부 시스템 연동)
- **위치**: `backend/services/`
- **특징**: DB, API, 파일 시스템 등 외부 시스템 호출
- **목록**:
  - `STTService.transcribe`
  - `RAGService.search_guidelines`
  - `StorageService.create_upload_session`
  - `FCMService.send_notification`

## 데이터 흐름

### 1. 오디오 → 전사 → 분석
```
Audio File → STT Service → Transcript → LLM Tools → Medical Facts
```

### 2. 의료 정보 → 생활습관 → 알림
```
Medical Facts → Extract Lifestyle → RAG Search → Synthesize → Notification Recs
```

### 3. 알림 → 수행 → 통계
```
Notification Schedule → FCM → Android App → User Action → Adherence Log → Stats
```

## 환경 변수 (.env)

```bash
# LLM
UPSTAGE_API_KEY=your-api-key
UPSTAGE_MODEL=solar-pro2
UPSTAGE_BASE_URL=https://api.upstage.ai/v1/solar

# STT
OPENAI_API_KEY=your_openai_key  # Whisper 사용 시

# RAG
TAVILY_API_KEY=your-api-key

# Database
DATABASE_URL=sqlite:///./elder_care.db

# Security
SECRET_KEY=your-secret-key-change-in-production

# FCM
FCM_CREDENTIALS_PATH=./fcm-credentials.json

# Storage
UPLOAD_DIR=./uploads
```

## 서버 실행

### 개발 모드
```bash
# Backend API 서버
cd /Users/yebin/claude-project
python -m uvicorn backend.api.main:app --reload --port 8000

# 또는
cd backend/api
python main.py
```

### API 문서
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 안드로이드 앱 연동 가이드

### 1. 초기 설정
```kotlin
// Retrofit 설정
val retrofit = Retrofit.Builder()
    .baseUrl("http://YOUR_SERVER_IP:8000")
    .addConverterFactory(GsonConverterFactory.create())
    .build()

val apiService = retrofit.create(ElderCareApiService::class.java)
```

### 2. 방문 생성 및 업로드
```kotlin
// 1. 방문 생성
val createRequest = CreateVisitRequest(
    patientId = "p1",
    userId = userId,
    startedAt = startTime.toIso8601(),
    endedAt = endTime.toIso8601()
)
val response = apiService.createVisit(createRequest)

// 2. 오디오 파일 업로드
val audioFile = File(audioPath)
val requestFile = audioFile.asRequestBody("audio/m4a".toMediaTypeOrNull())
val body = MultipartBody.Part.createFormData("file", audioFile.name, requestFile)
apiService.uploadAudio(response.visitId, body)

// 3. 처리 시작
val result = apiService.processVisit(response.visitId, ProcessRequest(skipStt = false))

// 4. 결과 표시
showDiagnosis(result.diagnosis)
showGuidelines(result.lifestyleItems)
showNotificationRecommendations(result.notificationRecommendations)
```

### 3. FCM 토큰 등록
```kotlin
FirebaseMessaging.getInstance().token.addOnCompleteListener { task ->
    val token = task.result
    apiService.registerDevice(RegisterDeviceRequest(
        userId = userId,
        deviceId = getDeviceId(),
        platform = "android",
        fcmToken = token
    ))
}
```

## MVP vs Production

### MVP (현재)
- ✅ SQLite 데이터베이스
- ✅ 로컬 파일 시스템 스토리지
- ✅ Tavily Search (RAG)
- ✅ 단순 JWT 인증
- ⚠️ STT/FCM은 stub (실제 구현 필요)

### Production (향후)
- 🔄 PostgreSQL / MySQL
- 🔄 S3 또는 GCS 스토리지
- 🔄 Vector DB (Pinecone, Weaviate)
- 🔄 OAuth2 인증
- 🔄 실제 STT/FCM 연동
- 🔄 CI/CD 파이프라인
- 🔄 Monitoring (Sentry, DataDog)

## 보안 고려사항

1. **인증**: JWT 토큰 기반 (Production에서는 OAuth2 권장)
2. **HTTPS**: Production 배포 시 필수
3. **민감 정보**: 의료 데이터는 암호화 저장 권장
4. **API Rate Limiting**: DDoS 방지
5. **CORS**: 특정 도메인만 허용

## 라이센스 및 규제

- **의료 데이터**: HIPAA, GDPR 준수 필요
- **AI 활용**: 진단이 아닌 보조 도구로 사용
- **면책**: 의사 지시를 대체하지 않음을 명시

---

**문의**: 프로젝트 관련 문의는 GitHub Issues에 등록해주세요.
