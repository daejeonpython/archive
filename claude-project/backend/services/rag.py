"""
RAG (Retrieval-Augmented Generation) Service
Tavily Search 또는 Vector DB 기반 검색
"""
import os
from typing import List, Dict, Any, Optional
from langchain_tavily import TavilySearch
from ..config import get_settings


class RAGService:
    """RAG 서비스 (MVP: Tavily Search)"""

    def __init__(self):
        self.settings = get_settings()
        # 환경 변수 직접 읽기 (pydantic-settings 우회)
        tavily_key = os.getenv("TAVILY_API_KEY") or self.settings.tavily_api_key
        if not tavily_key:
            raise ValueError("TAVILY_API_KEY not found in environment or settings")
        self.tavily = TavilySearch(api_key=tavily_key)

    async def search_guidelines(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        생활습관 가이드라인 검색

        Args:
            query: 검색 쿼리
            top_k: 최대 결과 수
            filters: 선택적 필터 (domain, language 등)

        Returns:
            {
                "snippets": [
                    {
                        "text": str,
                        "source_title": str,
                        "source_url": str,
                        "score": float
                    }
                ]
            }
        """
        # Tavily 검색
        raw_results = self.tavily.invoke({
            "query": query,
            "max_results": top_k
        })

        # 결과 변환
        snippets = []
        if isinstance(raw_results, list):
            for item in raw_results[:top_k]:
                snippets.append({
                    "text": item.get("content", ""),
                    "source_title": item.get("title", ""),
                    "source_url": item.get("url", ""),
                    "score": item.get("score", 0.0)
                })

        return {"snippets": snippets}

    async def search_medical_info(
        self,
        diagnosis_key: str,
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """진단명 기반 의료 정보 검색"""
        query = f"{diagnosis_key} 관리 방법 생활습관"
        if context:
            query += f" {context}"
        return await self.search_guidelines(query)
