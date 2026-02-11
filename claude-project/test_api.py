"""
API 테스트 스크립트
STT 없이 input1.txt로 전체 워크플로우 테스트
"""
import requests
from pathlib import Path

API = "http://localhost:8000/api"

print("🚀 Patient Care API 테스트 시작\n")

# 1. 로그인 (자동 회원가입됨, Patient도 자동 생성됨)
print("1️⃣ 로그인 중...")
r = requests.post(f"{API}/auth/login", json={"username": "test", "password": "test"})
user_id = r.json()["user_id"]
print(f"   ✅ 로그인 성공: {user_id}")
print(f"   ℹ️  Patient도 자동 생성됨 (1:1 관계)\n")

# 2. Visit 생성
print("2️⃣ Visit 생성 중...")
r = requests.post(f"{API}/visits/create", json={
    "patient_id": user_id,  # patient_id = user_id (1:1 관계)
    "user_id": user_id,
    "started_at": "2026-02-11T09:00:00",
    "ended_at": "2026-02-11T09:30:00"
})

if r.status_code != 200:
    print(f"   ❌ 에러 발생: {r.status_code}")
    print(f"   응답: {r.text}")
    exit(1)

response_data = r.json()
print(f"   📋 응답 데이터: {response_data}")

if "visit_id" not in response_data:
    print(f"   ❌ 'visit_id' 키가 응답에 없습니다!")
    print(f"   실제 키들: {list(response_data.keys())}")
    exit(1)

visit_id = response_data["visit_id"]
print(f"   ✅ Visit 생성 완료: {visit_id}\n")

# 3. Transcript 업로드
print("3️⃣ Transcript 업로드 중...")
transcript = Path("input1.txt").read_text(encoding="utf-8")
r = requests.post(f"{API}/visits/upload-transcript/{visit_id}",
                  json={"transcript": transcript})
print(f"   ✅ Transcript 업로드 완료: {r.json()['transcript_length']}자\n")

# 4. 처리 실행
print("4️⃣ LLM Workflow 실행 중... (시간이 좀 걸릴 수 있습니다)")
r = requests.post(f"{API}/visits/process/{visit_id}",
                  json={"visit_id": visit_id, "skip_stt": True})

if r.status_code == 200:
    result = r.json()
    print("   ✅ 처리 완료!\n")

    print("=" * 60)
    print("📊 결과 요약")
    print("=" * 60)

    if result.get('diagnosis'):
        print(f"\n🏥 진단:")
        print(f"   - 병명: {result['diagnosis'].get('diagnosis_key')}")
        print(f"   - 확신도: {result['diagnosis'].get('confidence')}")

    if result.get('medical_facts'):
        print(f"\n📝 의료 사실: {len(result['medical_facts'])}개")
        for i, fact in enumerate(result['medical_facts'][:3], 1):
            print(f"   {i}. [{fact['category']}] {fact['text'][:50]}...")

    if result.get('lifestyle_items'):
        print(f"\n💊 생활습관 지침: {len(result['lifestyle_items'])}개")
        for i, item in enumerate(result['lifestyle_items'][:3], 1):
            print(f"   {i}. {item['text'][:60]}...")

    if result.get('notification_recommendations'):
        print(f"\n🔔 알림 추천: {len(result['notification_recommendations'])}개")
        for i, notif in enumerate(result['notification_recommendations'][:3], 1):
            print(f"   {i}. {notif['title']}")

    print("\n" + "=" * 60)
    print("✨ 테스트 완료!")
else:
    print(f"   ❌ 에러 발생: {r.status_code}")
    print(f"   {r.text}")
