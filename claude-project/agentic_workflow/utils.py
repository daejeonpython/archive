"""
Utility functions for JSON parsing and other helpers
"""
import json
import re
from typing import Any


def parse_json_safely(text: str) -> Any:
    """
    LLM 출력에서 JSON을 안전하게 추출/파싱

    Args:
        text: LLM이 반환한 텍스트

    Returns:
        파싱된 JSON 객체 (dict 또는 list)

    Raises:
        ValueError: JSON을 찾을 수 없거나 파싱 실패시
    """
    if text is None:
        raise ValueError("LLM output is None")

    s = text.strip()
    if not s:
        raise ValueError("LLM output is empty")

    # 코드블록 제거
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s).strip()

    # 바로 JSON이면 파싱
    if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
        return json.loads(s)

    # 첫 JSON object/array 추출
    m_obj = re.search(r"\{[\s\S]*\}", s)
    m_arr = re.search(r"\[[\s\S]*\]", s)

    cand = None
    if m_obj and m_arr:
        cand = m_obj.group(0) if m_obj.start() < m_arr.start() else m_arr.group(0)
    elif m_obj:
        cand = m_obj.group(0)
    elif m_arr:
        cand = m_arr.group(0)

    if not cand:
        raise ValueError(f"No JSON found in LLM output. Head: {s[:160]}")

    return json.loads(cand)
