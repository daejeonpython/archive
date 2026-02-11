"""
Visits Router
병원 방문 및 전사 처리
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
import uuid

from ..config import get_settings
from ..db import get_db, Visit, Patient
from ..services import STTService, StorageService, RAGService
from agentic_workflow.llm_tools import LLMTools
from langchain_openai import ChatOpenAI

router = APIRouter()
settings = get_settings()


class CreateVisitRequest(BaseModel):
    patient_id: str
    user_id: str
    started_at: str  # ISO 8601
    ended_at: str


class CreateVisitResponse(BaseModel):
    visit_id: str
    upload_url: str
    audio_url: str


class ProcessTranscriptRequest(BaseModel):
    visit_id: str
    skip_stt: bool = False  # 이미 전사 텍스트가 있으면 true


class UploadTranscriptRequest(BaseModel):
    transcript: str


@router.post("/create", response_model=CreateVisitResponse)
async def create_visit(
    request: CreateVisitRequest,
    db: Session = Depends(get_db)
):
    """
    새 방문 생성 및 업로드 URL 발급

    Android 앱이 녹음 완료 후 호출하는 첫 번째 API
    """
    # 환자 존재 확인
    patient = db.query(Patient).filter(Patient.id == request.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Visit 생성
    visit_id = f"visit_{uuid.uuid4().hex[:8]}"
    visit = Visit(
        id=visit_id,
        patient_id=request.patient_id,
        user_id=request.user_id,
        started_at=datetime.fromisoformat(request.started_at),
        ended_at=datetime.fromisoformat(request.ended_at)
    )
    db.add(visit)
    db.commit()

    # 업로드 세션 생성
    storage = StorageService()
    upload_session = await storage.create_upload_session(
        user_id=request.user_id,
        visit_id=visit_id,
        content_type="audio/m4a"
    )

    # DB에 audio_url 저장
    visit.audio_url = upload_session["audio_url"]
    db.commit()

    return CreateVisitResponse(
        visit_id=visit_id,
        upload_url=upload_session["upload_url"],
        audio_url=upload_session["audio_url"]
    )


@router.post("/upload-audio/{visit_id}")
async def upload_audio(
    visit_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    오디오 파일 업로드

    Android 앱이 녹음 파일을 직접 업로드
    """
    visit = db.query(Visit).filter(Visit.id == visit_id).first()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    # 파일 저장
    storage = StorageService()
    file_data = await file.read()
    file_path = await storage.save_file(file_data, visit.audio_url)

    return {"message": "Audio uploaded successfully", "audio_url": file_path}


@router.post("/upload-transcript/{visit_id}")
async def upload_transcript(
    visit_id: str,
    request: UploadTranscriptRequest,
    db: Session = Depends(get_db)
):
    """
    전사 텍스트 직접 업로드 (STT 없이)

    개발/테스트용: input1.txt 같은 파일 내용을 직접 업로드
    """
    visit = db.query(Visit).filter(Visit.id == visit_id).first()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    # transcript 저장
    visit.transcript = request.transcript
    db.commit()

    return {
        "message": "Transcript uploaded successfully",
        "visit_id": visit_id,
        "transcript_length": len(request.transcript)
    }


@router.post("/process/{visit_id}")
async def process_visit(
    visit_id: str,
    request: ProcessTranscriptRequest,
    db: Session = Depends(get_db)
):
    """
    방문 처리: STT → LLM Workflow → DB 저장

    가장 핵심적인 API - 전체 워크플로우 실행
    """
    visit = db.query(Visit).filter(Visit.id == visit_id).first()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    # 1. STT (전사 텍스트 생성)
    if not visit.transcript and not request.skip_stt:
        stt_service = STTService()
        stt_result = await stt_service.transcribe(visit.audio_url)
        visit.transcript = stt_result["transcript"]
        visit.stt_meta = stt_result
        db.commit()

    if not visit.transcript:
        raise HTTPException(status_code=400, detail="No transcript available")

    # 2. LLM Workflow 실행
    llm = ChatOpenAI(
        model=settings.upstage_model,
        base_url=settings.upstage_base_url,
        api_key=settings.upstage_api_key,
        temperature=0.1
    )
    llm_tools = LLMTools(llm)

    # Step 1: 전사 텍스트 정제
    cleaned = llm_tools.clean_and_summarize_transcript(visit.transcript)

    # Step 2: 의료 사실 추출
    medical = llm_tools.extract_medical_facts(cleaned["cleaned_text"])

    # Step 3: 진단 정규화
    diagnosis_result = None
    if medical["diagnosis_candidates"]:
        diagnosis_result = llm_tools.normalize_diagnosis_key(
            medical["diagnosis_candidates"],
            medical["medical_facts"]
        )

    # Step 4: 생활습관 추출
    lifestyle_result = llm_tools.extract_lifestyle_items(medical["medical_facts"])

    # Step 5: RAG 검색 (필요시)
    if lifestyle_result["needs_rag"] and diagnosis_result and isinstance(diagnosis_result, dict):
        rag_service = RAGService()
        query_result = llm_tools.build_rag_query_for_lifestyle(
            diagnosis_result.get("diagnosis_key", ""),
            medical["medical_facts"]
        )
        rag_result = await rag_service.search_guidelines(query_result["query"])

        # RAG 결과로 생활습관 재구성
        synthesized = llm_tools.synthesize_lifestyle_from_rag(
            rag_result["snippets"],
            diagnosis_result["diagnosis_key"]
        )
        lifestyle_result["lifestyle_items"].extend(synthesized["lifestyle_items"])

    # Step 6: 알림 추천 생성
    notification_recs = llm_tools.propose_notification_recommendations(
        lifestyle_result["lifestyle_items"]
    )

    # 3. 결과 반환
    return {
        "visit_id": visit_id,
        "cleaned_summary": cleaned["clean_summary"],
        "diagnosis": diagnosis_result,
        "medical_facts": medical["medical_facts"],
        "lifestyle_items": lifestyle_result["lifestyle_items"],
        "notification_recommendations": notification_recs["notification_recommendations"]
    }


@router.get("/{visit_id}")
async def get_visit(
    visit_id: str,
    db: Session = Depends(get_db)
):
    """방문 정보 조회"""
    visit = db.query(Visit).filter(Visit.id == visit_id).first()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    return {
        "id": visit.id,
        "patient_id": visit.patient_id,
        "user_id": visit.user_id,
        "audio_url": visit.audio_url,
        "transcript": visit.transcript,
        "started_at": visit.started_at.isoformat(),
        "ended_at": visit.ended_at.isoformat()
    }
