"""
FCM (Firebase Cloud Messaging) Service
푸시 알림 전송
"""
import json
from typing import Dict, Any, Optional
from pathlib import Path
from ..config import get_settings


class FCMService:
    """FCM 알림 서비스"""

    def __init__(self):
        self.settings = get_settings()
        self._initialize_fcm()

    def _initialize_fcm(self):
        """FCM 초기화"""
        # TODO: Firebase Admin SDK 초기화
        # import firebase_admin
        # from firebase_admin import credentials, messaging
        # cred = credentials.Certificate(self.settings.fcm_credentials_path)
        # firebase_admin.initialize_app(cred)
        pass

    async def send_notification(
        self,
        fcm_token: str,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        단일 기기에 알림 전송

        Args:
            fcm_token: FCM 토큰
            title: 알림 제목
            body: 알림 내용
            data: 추가 데이터

        Returns:
            {"success": bool, "message_id": str or None}
        """
        # TODO: 실제 FCM 알림 전송
        # from firebase_admin import messaging
        # message = messaging.Message(
        #     notification=messaging.Notification(title=title, body=body),
        #     data=data or {},
        #     token=fcm_token
        # )
        # response = messaging.send(message)
        # return {"success": True, "message_id": response}

        # MVP: 더미 응답
        print(f"[FCM] 알림 전송 (더미): {title} - {body}")
        return {"success": True, "message_id": "dummy_message_id"}

    async def send_bulk_notifications(
        self,
        tokens: list[str],
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """다중 기기에 알림 전송"""
        # TODO: 실제 FCM 멀티캐스트 전송
        print(f"[FCM] 대량 알림 전송 (더미): {len(tokens)}개 기기")
        return {"success": True, "sent_count": len(tokens)}
