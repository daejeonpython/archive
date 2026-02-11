"""
Graph node functions for the medical workflow
"""
from typing import Dict, Any
from .models import WFState, ThreadRef
from .utils import parse_json_safely


def n_extract_doctor(s: WFState, llm=None) -> WFState:
    """화자 태그 없음: 우선 전체를 의사 발화로 둠(나중에 개선)"""
    return {**s, "doctor_text": s["transcript"]}


def n_extract_clinical_info_llm(s: WFState, llm) -> WFState:
    """진료 전사에서 진단 및 의사 지침 추출"""
    prompt = f"""
너는 의료 진료 전사에서 구조화 정보를 추출한다.
오직 JSON만 출력해라. (설명, 마크다운, 코드블록 금지)

스키마:
{{
  "diagnoses": [{{"name": "string", "confidence": 0.0}}],
  "doctor_guidelines": [{{"category": "lifestyle|medication|diet|exercise|followup|warning|other",
                          "text": "string",
                          "source": "doctor"}}]
}}

전사:
{s["doctor_text"]}
"""
    resp = llm.invoke(prompt)
    extracted = parse_json_safely(resp.content)

    if not isinstance(extracted, dict):
        raise ValueError("extract_clinical must return a JSON object")

    extracted.setdefault("diagnoses", [])
    extracted.setdefault("doctor_guidelines", [])
    extracted.setdefault("meta", {})
    return {**s, "extracted": extracted}


def n_has_diagnosis(s: WFState, llm=None) -> WFState:
    """진단 정보가 있는지 확인"""
    diagnoses = (s.get("extracted") or {}).get("diagnoses", [])
    if not diagnoses:
        return {**s, "has_diagnosis": False, "diagnosis_key": None}
    return {**s, "has_diagnosis": True, "diagnosis_key": diagnoses[0].get("name")}


def n_save_general_visit(s: WFState, llm=None) -> WFState:
    """일반 방문 정보 저장 (진단 없음)"""
    # TODO: DB insert
    print(f"[DB] Saving general visit for patient {s['patient_id']}")
    return {**s}


def n_is_existing(s: WFState, llm=None) -> WFState:
    """기존 스레드 존재 여부 확인"""
    # TODO: DB 조회
    # 현재는 항상 새 스레드 생성
    return {**s, "is_existing": False, "thread_id": None}


def n_create_thread(s: WFState, llm=None) -> WFState:
    """새 질병 관리 스레드 생성"""
    t = ThreadRef(
        patient_id=s["patient_id"],
        diagnosis_key=s["diagnosis_key"] or "unknown",
        thread_id=f"thread_{s['patient_id']}_{s['diagnosis_key']}",
        status="active",
    ).model_dump()
    print(f"[DB] Creating new thread: {t['thread_id']}")
    return {**s, "thread": t, "thread_id": t["thread_id"]}


def n_load_thread(s: WFState, llm=None) -> WFState:
    """기존 스레드 로드"""
    # TODO: DB read
    t = ThreadRef(
        patient_id=s["patient_id"],
        diagnosis_key=s["diagnosis_key"] or "unknown",
        thread_id=s["thread_id"] or "thread_unknown",
        status="active",
    ).model_dump()
    print(f"[DB] Loading thread: {t['thread_id']}")
    return {**s, "thread": t}


def n_has_doctor_guideline(s: WFState, llm=None) -> WFState:
    """의사가 직접 제공한 지침이 있는지 확인"""
    guidelines = (s.get("extracted") or {}).get("doctor_guidelines", [])
    return {**s, "has_guideline": bool(guidelines)}


def n_summarize_doctor(s: WFState, llm) -> WFState:
    """의사 발화 요약 (Tavily 검색 쿼리용)"""
    prompt = f"아래 의사 발화를 2문장으로만 요약:\n{s['doctor_text']}"
    resp = llm.invoke(prompt)
    return {**s, "doctor_summary": resp.content.strip()}


def n_tavily_search(s: WFState, llm=None, tavily=None) -> WFState:
    """Tavily를 이용한 웹 검색"""
    if tavily is None:
        raise ValueError("Tavily instance is required")

    q = " | ".join(
        [f"{s['diagnosis_key']} 관리 방법", f"{s['diagnosis_key']} 생활습관", f"{s['diagnosis_key']} 주의사항"]
        + ([f"진료 요약: {s['doctor_summary']}"] if s.get("doctor_summary") else [])
    )
    print(f"[Tavily] Searching: {q}")
    raw = tavily.invoke({"query": q, "max_results": 5})
    return {**s, "tavily_query": q, "tavily_raw": raw}


def n_tavily_to_guidelines_llm(s: WFState, llm) -> WFState:
    """Tavily 검색 결과를 관리 지침으로 변환"""
    prompt = f"""
너는 웹 검색 결과를 바탕으로 환자(노인)에게 안전한 관리 지침을 만든다.
오직 JSON 배열만 출력해라. (설명/마크다운 금지)

각 원소 스키마:
{{"category":"lifestyle|medication|diet|exercise|followup|warning|other",
  "text":"string",
  "source":"rag"}}

검색 결과:
{s.get("tavily_raw")}
"""
    resp = llm.invoke(prompt)
    guidelines = parse_json_safely(resp.content)
    if not isinstance(guidelines, list):
        raise ValueError("tavily_to_guidelines must return a JSON array")
    return {**s, "rag_guidelines": guidelines}


def n_safety_check(s: WFState, llm=None) -> WFState:
    """안전성 체크 및 지침 선택"""
    extracted = s.get("extracted") or {}
    if s.get("has_guideline"):
        safe = extracted.get("doctor_guidelines", [])
    else:
        safe = s.get("rag_guidelines") or []
    # TODO: 위험/금기 필터링
    return {**s, "safe_guidelines": safe}


def n_save_thread_note(s: WFState, llm=None) -> WFState:
    """스레드에 노트 저장"""
    # TODO: DB insert
    print(f"[DB] Saving note to thread {s.get('thread_id')}")
    return {**s}


def n_create_reminders(s: WFState, llm=None) -> WFState:
    """알림 생성"""
    # TODO: 알림 시스템
    print(f"[Reminder] Creating reminders for {s.get('patient_id')}")
    return {**s}


def n_detect_closure_llm(s: WFState, llm) -> WFState:
    """질병 관리 종료 감지"""
    prompt = f"""
아래 의사 발화에서 '이 질병 관리/추적을 종료'한다는 의미가 있는지 판단해라.
오직 JSON만 출력.
{{"should_close": true/false, "confidence": 0.0, "reason": null}}

의사 발화:
{s["doctor_text"]}
"""
    resp = llm.invoke(prompt)
    out = parse_json_safely(resp.content)
    return {**s, "should_close": bool(out.get("should_close", False))}


def n_close_thread(s: WFState, llm=None) -> WFState:
    """스레드 종료"""
    # TODO: DB update
    print(f"[DB] Closing thread {s.get('thread_id')}")
    return {**s}


def n_finalize(s: WFState, llm=None) -> WFState:
    """최종 결과 생성"""
    extracted = s.get("extracted") or {}

    if not s.get("has_diagnosis"):
        final = {
            "type": "general_visit",
            "patient_id": s.get("patient_id"),
            "visit_id": s.get("visit_id"),
            "message": "진단/병명 언급이 없어 일반 방문으로 저장",
        }
        return {**s, "final_answer": final}

    guidelines = (
        s.get("safe_guidelines")
        or extracted.get("doctor_guidelines")
        or s.get("rag_guidelines")
        or []
    )

    final = {
        "type": "disease_thread_update",
        "patient_id": s.get("patient_id"),
        "visit_id": s.get("visit_id"),
        "diagnosis_key": s.get("diagnosis_key"),
        "thread_id": s.get("thread_id"),
        "guidelines": guidelines,
        "should_close": bool(s.get("should_close", False)),
    }
    return {**s, "final_answer": final}
