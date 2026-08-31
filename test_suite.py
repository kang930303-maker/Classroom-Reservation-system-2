import os
import sys
from datetime import datetime, timedelta

# Set working directory to project root
sys.path.insert(0, r"C:\Users\국사학과\.gemini\antigravity\scratch\jiphyeonjeon")

from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db, get_db_connection
from app.excel_sync import export_to_excel, import_from_excel, get_target_excel_path

client = TestClient(app)

def run_tests():
    print("=== [1] 시스템 초기화 및 DB 테스트 ===")
    init_db()
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT count(*) as cnt FROM classrooms")
    print(f"기본 강의실 개수: {cur.fetchone()['cnt']}개")
    conn.close()

    print("\n=== [2] 학생 회원가입 및 로그인 테스트 ===")
    reg_resp = client.post("/api/auth/register", json={
        "username": "20260001",
        "password": "password123",
        "name": "홍길동",
        "phone": "010-1234-5678"
    })
    print("학생 가입 결과:", reg_resp.status_code, reg_resp.json())

    login_resp = client.post("/api/auth/login", json={
        "username": "20260001",
        "password": "password123"
    })
    print("학생 로그인 결과:", login_resp.status_code, login_resp.json()["user"])
    student_cookies = login_resp.cookies

    print("\n=== [3] 이용 규칙 테스트 (D-1 규칙 & 공간 권한) ===")
    today_str = datetime.now().strftime("%Y-%m-%d")
    tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    future_str = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d")

    # 3-1: 당일 신청 시도 (차단 확인)
    today_book = client.post("/api/reservations", cookies=student_cookies, json={
        "classroom_code": "인317",
        "res_date": today_str,
        "start_time": "14:00",
        "end_time": "16:00",
        "applicant_name": "홍길동",
        "applicant_phone": "010-1234-5678",
        "headcount": 4,
        "purpose_category": "스터디"
    })
    print("당일 신청 차단 검증 (400 기대):", today_book.status_code, today_book.json().get("detail"))
    assert today_book.status_code == 400

    # 3-2: 학생이 조교 전용 공간(인107) 신청 시도 (차단 확인)
    admin_room_book = client.post("/api/reservations", cookies=student_cookies, json={
        "classroom_code": "인107",
        "res_date": future_str,
        "start_time": "14:00",
        "end_time": "16:00",
        "applicant_name": "홍길동",
        "applicant_phone": "010-1234-5678",
        "headcount": 4,
        "purpose_category": "회의"
    })
    print("학생의 인107 신청 차단 검증 (403 기대):", admin_room_book.status_code, admin_room_book.json().get("detail"))
    assert admin_room_book.status_code == 403

    # 3-3: 인317호 정상 신청
    valid_book = client.post("/api/reservations", cookies=student_cookies, json={
        "classroom_code": "인317",
        "res_date": future_str,
        "start_time": "14:00",
        "end_time": "16:00",
        "applicant_name": "홍길동",
        "applicant_phone": "010-1234-5678",
        "headcount": 4,
        "purpose_category": "스터디",
        "purpose_detail": "한국근현대사 스터디"
    })
    print("인317호 정상 신청 검증 (200 기대):", valid_book.status_code, valid_book.json())
    assert valid_book.status_code == 200
    res_id = valid_book.json()["reservation_id"]

    # 3-4: 중복 시간대 충돌 신청 시도 (차단 확인)
    conflict_book = client.post("/api/reservations", cookies=student_cookies, json={
        "classroom_code": "인317",
        "res_date": future_str,
        "start_time": "15:00",
        "end_time": "17:00",
        "applicant_name": "김철수",
        "applicant_phone": "010-9999-8888",
        "headcount": 2,
        "purpose_category": "회의"
    })
    print("중복 시간대 충돌 차단 검증 (409 기대):", conflict_book.status_code, conflict_book.json().get("detail"))
    assert conflict_book.status_code == 409

    print("\n=== [4] 조교 관리자 승인 및 자동 SMS 발송 테스트 ===")
    admin_login = client.post("/api/auth/login", json={
        "username": "admin",
        "password": "1234"
    })
    admin_cookies = admin_login.cookies

    # 승인 처리
    appr_resp = client.post(f"/api/admin/approve/{res_id}", cookies=admin_cookies)
    print("승인 및 SMS 결과:", appr_resp.status_code, appr_resp.json())
    assert appr_resp.status_code == 200

    # SMS 로그 확인
    sms_logs = client.get("/api/admin/sms-logs", cookies=admin_cookies).json()["sms_logs"]
    print(f"발송된 문자 건수: {len(sms_logs)}건 | 최신 메시지: {sms_logs[0]['message']}")

    print("\n=== [5] 공간 추가/변경 관리자 기능 테스트 ===")
    # 신규 공간 '인205' 추가
    add_room_resp = client.post("/api/admin/classrooms", cookies=admin_cookies, json={
        "code": "인205",
        "name": "인문관 205호 (멀티미디어실)",
        "capacity": 35,
        "equipment": "전자칠판, 고성능PC 15대",
        "allow_student": 1,
        "is_active": 1,
        "description": "영상강의 및 실습 공간",
        "sort_order": 4
    })
    print("새 공간 추가 결과:", add_room_resp.status_code, add_room_resp.json()["message"])
    assert add_room_resp.status_code == 200

    # 공간 수정
    edit_room_resp = client.put("/api/admin/classrooms/인205", cookies=admin_cookies, json={
        "code": "인205",
        "name": "인문관 205호 (멀티미디어 세미나실)",
        "capacity": 40,
        "equipment": "전자칠판, 빔프로젝터",
        "allow_student": 0, # 조교전용으로 변경
        "is_active": 1,
        "description": "세미나 및 학술회의",
        "sort_order": 4
    })
    print("공간 정보 수정 결과:", edit_room_resp.status_code, edit_room_resp.json()["message"])
    assert edit_room_resp.status_code == 200

    print("\n=== [6] 정기 수업 / 장기 대여 일괄 등록 테스트 ===")
    rec_start = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    rec_end = (datetime.now() + timedelta(days=28)).strftime("%Y-%m-%d")
    rec_resp = client.post("/api/admin/recurring", cookies=admin_cookies, json={
        "classroom_code": "인107",
        "start_date": rec_start,
        "end_date": rec_end,
        "days_of_week": [1, 3], # 화요일, 목요일
        "start_time": "10:00",
        "end_time": "12:00",
        "rental_type": "수업",
        "purpose_category": "수업",
        "applicant_name": "이순신 교수",
        "applicant_phone": "010-3333-4444",
        "headcount": 50,
        "purpose_detail": "한국사개론 정규강의"
    })
    print("정기 수업 일괄 등록 결과:", rec_resp.status_code, rec_resp.json()["message"])
    assert rec_resp.status_code == 200

    print("\n=== [7] 엑셀 양방향 연동 테스트 ===")
    excel_path = export_to_excel()
    print("엑셀 내보내기 성공:", excel_path)
    assert os.path.exists(excel_path)

    import_res = import_from_excel(excel_path)
    print("엑셀 가져오기(동기화) 성공:", import_res["message"])
    assert import_res["success"] is True

    print("\n==========================================")
    print("[SUCCESS] 모든 검증 테스트 100% 성공 완료!")
    print("==========================================")

if __name__ == "__main__":
    run_tests()
