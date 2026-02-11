"""
STT (Speech-to-Text) Service
Upstage, Whisper, 또는 기타 STT API 통합
"""
import os
from typing import Dict, Any, Optional
from ..config import get_settings


class STTService:
    """STT 서비스 (MVP: Whisper API)"""

    def __init__(self):
        self.settings = get_settings()

    async def transcribe(
        self,
        audio_url: str,
        language: str = "ko"
    ) -> Dict[str, Any]:
        """
        오디오 파일을 텍스트로 변환

        Args:
            audio_url: 오디오 파일 경로 또는 URL
            language: 언어 코드 (기본: ko)

        Returns:
            {
                "transcript": str,
                "timestamps": list or None,
                "confidence": float or None
            }
        """
        # TODO: 실제 STT API 호출 구현
        # Whisper API 예시:
        # from openai import OpenAI
        # client = OpenAI(api_key=self.settings.openai_api_key)
        # with open(audio_url, "rb") as audio_file:
        #     transcription = client.audio.transcriptions.create(
        #         model="whisper-1",
        #         file=audio_file,
        #         language=language
        #     )
        # return {"transcript": transcription.text, ...}

        # MVP: 더미 응답
        return {
            "transcript": "[STT 서비스 미구현 - 더미 전사 텍스트]",
            "timestamps": None,
            "confidence": None
        }

    async def transcribe_from_file(
        self,
        file_path: str,
        language: str = "ko"
    ) -> Dict[str, Any]:
        """로컬 파일에서 전사"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")
        return await self.transcribe(file_path, language)
