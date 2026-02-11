"""
Shared data models for the agentic workflow
"""
from typing import TypedDict, Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field


class CareGuideline(BaseModel):
    """Individual care guideline for a patient"""
    category: Literal["lifestyle", "medication", "diet", "exercise", "followup", "warning", "other"]
    text: str
    # Tavily를 RAG 대체로 쓰지만 파이프라인 호환을 위해 rag로 표기
    source: Literal["doctor", "rag"]


class ThreadRef(BaseModel):
    """Reference to a disease management thread"""
    patient_id: str
    diagnosis_key: str
    thread_id: str
    status: Literal["active", "closed"] = "active"


class WFState(TypedDict, total=False):
    """Main workflow state"""
    # input
    patient_id: str
    visit_id: str
    transcript: str

    # intermediate
    doctor_text: str
    extracted: Dict[str, Any]
    has_diagnosis: bool
    diagnosis_key: Optional[str]

    is_existing: bool
    thread_id: Optional[str]
    thread: Optional[Dict[str, Any]]

    has_guideline: bool
    doctor_summary: Optional[str]

    tavily_query: Optional[str]
    tavily_raw: Optional[Dict[str, Any]]
    rag_guidelines: Optional[List[Dict[str, Any]]]
    safe_guidelines: Optional[List[Dict[str, Any]]]

    should_close: bool

    # output
    final_answer: Dict[str, Any]
