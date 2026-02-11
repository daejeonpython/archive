"""
Storage Service
파일 업로드 및 저장 관리 (S3, Local, etc.)
"""
import os
import uuid
from pathlib import Path
from typing import Dict
from ..config import get_settings


class StorageService:
    """스토리지 서비스 (MVP: Local File System)"""

    def __init__(self):
        self.settings = get_settings()
        self.upload_dir = Path(self.settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def create_upload_session(
        self,
        user_id: str,
        visit_id: str,
        content_type: str = "audio/m4a"
    ) -> Dict[str, str]:
        """
        파일 업로드 세션 생성 (Presigned URL 방식)

        Args:
            user_id: 사용자 ID
            visit_id: 방문 ID
            content_type: 파일 타입

        Returns:
            {
                "upload_url": str,  # 업로드할 URL (또는 경로)
                "audio_url": str    # 업로드 완료 후 접근 URL
            }
        """
        # 파일명 생성
        file_ext = self._get_extension_from_content_type(content_type)
        file_name = f"{visit_id}_{uuid.uuid4().hex[:8]}.{file_ext}"
        file_path = self.upload_dir / user_id / file_name

        # 디렉토리 생성
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # MVP: 로컬 파일 시스템
        # Production: S3 presigned URL 생성
        return {
            "upload_url": str(file_path),  # 실제로는 presigned URL
            "audio_url": str(file_path)
        }

    async def save_file(self, file_data: bytes, file_path: str) -> str:
        """파일 저장"""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(file_data)
        return str(path)

    async def get_file_url(self, file_path: str) -> str:
        """파일 접근 URL 반환"""
        # MVP: 로컬 경로 반환
        # Production: S3 signed URL 또는 CDN URL
        return file_path

    def _get_extension_from_content_type(self, content_type: str) -> str:
        """Content-Type에서 파일 확장자 추출"""
        mapping = {
            "audio/m4a": "m4a",
            "audio/mp4": "m4a",
            "audio/mpeg": "mp3",
            "audio/wav": "wav",
            "audio/webm": "webm"
        }
        return mapping.get(content_type, "m4a")
