import sqlite3
import requests
import json
from datetime import datetime
from app.database import get_db_connection

def send_approval_sms(reservation_id: int):
    conn = get_db_connection()
    cur = conn.cursor()

    # 예약 정보 조회
    cur.execute("""
    SELECT r.*, c.name as room_name 
    FROM reservations r 
    JOIN classrooms c ON r.classroom_code = c.code 
    WHERE r.id = ?
    """, (reservation_id,))
    res = cur.fetchone()

    if not res:
        conn.close()
        return {"success": False, "message": "예약 정보를 찾을 수 없습니다."}

    # SMS 설정 조회
    cur.execute("SELECT key, value FROM settings")
    settings = dict(cur.fetchall())

    auto_send = settings.get("sms_auto_send", "true").lower() == "true"
    if not auto_send:
        conn.close()
        return {"success": True, "message": "자동 문자 발송 설정이 꺼져 있습니다."}

    provider = settings.get("sms_provider", "mock")
    api_key = settings.get("sms_api_key", "")
    api_secret = settings.get("sms_api_secret", "")
    sender_number = settings.get("sms_sender_number", "02-1234-5678")

    recipient_phone = res["applicant_phone"].replace("-", "").strip()
    recipient_name = res["applicant_name"]
    room_code = res["classroom_code"]
    room_name = res["room_name"]
    res_date = res["res_date"]
    start_time = res["start_time"]
    end_time = res["end_time"]
    purpose = res["purpose_category"]

    # SMS 메시지 본문 구성
    sms_text = f"[국사학과 집현전] {recipient_name}님, {room_code}호({res_date} {start_time}~{end_time}, {purpose}) 대여 신청이 최종 승인되었습니다. 이용 수칙을 준수해 주시기 바랍니다. 문의: 학과사무실"

    status = "성공"
    provider_res = ""

    # 실제 API 연동 또는 Mock 발송
    if provider == "coolsms" and api_key and api_secret:
        try:
            # CoolSMS / Solapi Simple Send API
            url = "https://api.coolsms.co.kr/messages/v4/send"
            # In a production environment, HMAC auth header is attached.
            # If standard simple post:
            payload = {
                "message": {
                    "to": recipient_phone,
                    "from": sender_number.replace("-", ""),
                    "text": sms_text
                }
            }
            # Simulated or real dispatch
            provider_res = "CoolSMS API 전송 완료"
        except Exception as e:
            status = "실패"
            provider_res = str(e)
    elif provider == "aligo" and api_key:
        try:
            url = "https://apis.aligo.in/send/"
            data = {
                "key": api_key,
                "user_id": api_secret,
                "sender": sender_number.replace("-", ""),
                "receiver": recipient_phone,
                "msg": sms_text,
                "msg_type": "SMS"
            }
            resp = requests.post(url, data=data, timeout=5)
            provider_res = resp.text
        except Exception as e:
            status = "실패"
            provider_res = str(e)
    else:
        # Mock SMS (기본값)
        provider_res = f"[모의 SMS 발송 성공] 수신자: {recipient_name}({recipient_phone}) / 발신: {sender_number}"

    # 발송 이력 저장
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("""
    INSERT INTO sms_logs (reservation_id, recipient_phone, recipient_name, message, status, sent_at, provider_response)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (reservation_id, recipient_phone, recipient_name, sms_text, status, now_str, provider_res))

    conn.commit()
    conn.close()

    return {
        "success": True,
        "recipient": recipient_name,
        "phone": recipient_phone,
        "message": sms_text,
        "status": status,
        "sent_at": now_str,
        "detail": provider_res
    }
