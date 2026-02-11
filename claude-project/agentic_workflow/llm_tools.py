"""
LLM-based Tools
순수 LLM 작업만 수행 (외부 시스템 호출 없음)
GPT 제안 tool spec 기반으로 재구성
"""
from typing import Dict, Any, List
from .utils import parse_json_safely


class LLMTools:
    """LLM 기반 도구 모음"""

    def __init__(self, llm):
        self.llm = llm

    def clean_and_summarize_transcript(
        self,
        transcript: str,
        language: str = "ko"
    ) -> Dict[str, Any]:
        """
        전사 텍스트에서 의료 내용과 무관한 대화를 제거하고,
        의료 중심 요약 및 정제 텍스트를 생성

        Returns:
            {
                "cleaned_text": str,
                "clean_summary": str,
                "removed_notes": List[str]
            }
        """
        prompt = f"""
너는 의료 진료 전사 텍스트를 정제한다.
의료와 관련 없는 잡담, 인삿말 등을 제거하고 의료 관련 내용만 남겨라.

오직 JSON만 출력. (설명, 마크다운 금지)
스키마:
{{
  "cleaned_text": "의료 관련 내용만 남긴 텍스트",
  "clean_summary": "의료 중심 요약 (2-3문장)",
  "removed_notes": ["제거한 내용 유형 예: 잡담", "인삿말"]
}}

원본 전사:
{transcript}
"""
        resp = self.llm.invoke(prompt)
        return parse_json_safely(resp.content)

    def extract_medical_facts(
        self,
        cleaned_text: str
    ) -> Dict[str, Any]:
        """
        정제 텍스트에서 의료 사실을 구조화하여 추출
        (진단/증상/검사/처방/생활습관/주의/추적)

        Returns:
            {
                "medical_facts": List[{
                    "category": str,
                    "text": str,
                    "source": str
                }],
                "diagnosis_candidates": List[str]
            }
        """
        prompt = f"""
너는 의료 전사 텍스트에서 구조화된 의료 사실을 추출한다.

오직 JSON만 출력.
스키마:
{{
  "medical_facts": [{{
    "category": "diagnosis|symptom|test|medication|lifestyle|warning|followup|other",
    "text": "구체적인 내용",
    "source": "doctor|patient"
  }}],
  "diagnosis_candidates": ["진단명1", "진단명2"]
}}

정제 텍스트:
{cleaned_text}
"""
        resp = self.llm.invoke(prompt)
        return parse_json_safely(resp.content)

    def normalize_diagnosis_key(
        self,
        diagnosis_candidates: List[str],
        medical_facts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        진단명 후보를 DB 조회에 적합한 표준 diagnosis_key로 정규화

        Returns:
            {
                "diagnosis_key": str,  # 예: "고혈압", "당뇨"
                "confidence": float
            }
        """
        prompt = f"""
진단명 후보들을 표준 진단 키로 정규화해라.
한국어 기준, 가장 일반적인 병명으로 통일.

오직 JSON만 출력.
스키마:
{{
  "diagnosis_key": "표준 진단명 (예: 고혈압, 당뇨, 고지혈증)",
  "confidence": 0.0~1.0
}}

진단명 후보: {diagnosis_candidates}
의료 사실: {medical_facts}
"""
        resp = self.llm.invoke(prompt)
        result = parse_json_safely(resp.content)

        # 타입 검증: 딕셔너리가 아니면 기본값 반환
        if not isinstance(result, dict):
            return {
                "diagnosis_key": diagnosis_candidates[0] if diagnosis_candidates else "",
                "confidence": 0.5
            }

        return result

    def extract_lifestyle_items(
        self,
        medical_facts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        의료 사실 중 생활습관 개선(행동 지침)을 추출

        Returns:
            {
                "lifestyle_items": List[{
                    "text": str,
                    "source": "doctor|rag|llm"
                }],
                "needs_rag": bool
            }
        """
        prompt = f"""
의료 사실에서 환자가 실천해야 할 생활습관 지침을 추출해라.
지침이 없거나 부족하면 needs_rag를 true로 설정.

오직 JSON만 출력.
스키마:
{{
  "lifestyle_items": [{{
    "text": "구체적인 생활습관 지침",
    "source": "doctor"
  }}],
  "needs_rag": true/false
}}

의료 사실:
{medical_facts}
"""
        resp = self.llm.invoke(prompt)
        return parse_json_safely(resp.content)

    def build_rag_query_for_lifestyle(
        self,
        diagnosis_key: str,
        medical_facts: List[Dict[str, Any]],
        language: str = "ko"
    ) -> Dict[str, str]:
        """
        생활습관 지침이 부족할 때 RAG 검색에 사용할 질의문 생성

        Returns:
            {"query": str}
        """
        prompt = f"""
진단명과 의료 사실을 바탕으로 생활습관 가이드라인 검색 쿼리를 만들어라.

오직 JSON만 출력.
스키마:
{{"query": "검색 쿼리"}}

진단명: {diagnosis_key}
의료 사실: {medical_facts}
"""
        resp = self.llm.invoke(prompt)
        return parse_json_safely(resp.content)

    def synthesize_lifestyle_from_rag(
        self,
        rag_snippets: List[Dict[str, Any]],
        diagnosis_key: str
    ) -> Dict[str, Any]:
        """
        RAG 검색 결과를 근거로 생활습관 항목을
        환자에게 적용 가능한 형태로 재구성 (근거 출처 유지)

        Returns:
            {
                "lifestyle_items": List[{
                    "text": str,
                    "source": "rag",
                    "evidence": {
                        "source_title": str,
                        "source_url": str
                    }
                }]
            }
        """
        prompt = f"""
웹 검색 결과를 바탕으로 노인 환자에게 안전한 생활습관 지침을 만들어라.
각 지침에 출처를 명시해라.

오직 JSON만 출력.
스키마:
{{
  "lifestyle_items": [{{
    "text": "구체적인 지침",
    "source": "rag",
    "evidence": {{
      "source_title": "출처 제목",
      "source_url": "출처 URL"
    }}
  }}]
}}

진단명: {diagnosis_key}
검색 결과:
{rag_snippets}
"""
        resp = self.llm.invoke(prompt)
        return parse_json_safely(resp.content)

    def propose_notification_recommendations(
        self,
        lifestyle_items: List[Dict[str, Any]],
        user_preferences_hint: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        생활습관 항목을 바탕으로 사용자에게 제안할
        알림 추천안을 생성 (사용자 동의 전 단계)

        Returns:
            {
                "notification_recommendations": List[{
                    "item_label": str,
                    "title": str,
                    "body": str,
                    "suggested_times": List[str],  # HH:MM
                    "frequency": "daily|weekly|custom"
                }]
            }
        """
        prompt = f"""
생활습관 지침을 바탕으로 알림 추천안을 만들어라.
노인 친화적인 표현 사용.

오직 JSON만 출력.
스키마:
{{
  "notification_recommendations": [{{
    "item_label": "라벨 (예: 물 마시기)",
    "title": "알림 제목",
    "body": "알림 내용",
    "suggested_times": ["09:00", "15:00"],
    "frequency": "daily"
  }}]
}}

생활습관 지침:
{lifestyle_items}

사용자 선호: {user_preferences_hint or "없음"}
"""
        resp = self.llm.invoke(prompt)
        return parse_json_safely(resp.content)
