import sqlite3
import os
import sys
import json
from datetime import datetime, timedelta

def get_data_dir():
    user_home = os.path.expanduser("~")
    data_dir = os.path.join(user_home, ".jiphyeonjeon_data")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir

DB_PATH = os.path.join(get_data_dir(), "jiphyeonjeon.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # 1. 사용자 테이블 (학생 및 조교)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student',
        created_at TEXT NOT NULL
    )
    """)

    # 2. 강의실/공간 테이블
    cur.execute("""
    CREATE TABLE IF NOT EXISTS classrooms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        capacity INTEGER NOT NULL DEFAULT 30,
        equipment TEXT DEFAULT '',
        allow_student INTEGER NOT NULL DEFAULT 0,
        is_active INTEGER NOT NULL DEFAULT 1,
        description TEXT DEFAULT '',
        sort_order INTEGER NOT NULL DEFAULT 0
    )
    """)

    # 3. 예약 및 대여 테이블
    cur.execute("""
    CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        classroom_code TEXT NOT NULL,
        user_id INTEGER,
        applicant_name TEXT NOT NULL,
        applicant_phone TEXT NOT NULL,
        applicant_student_id TEXT,
        headcount INTEGER NOT NULL DEFAULT 1,
        res_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        purpose_category TEXT NOT NULL,
        rental_type TEXT NOT NULL DEFAULT '일반대여',
        purpose_detail TEXT DEFAULT '',
        status TEXT NOT NULL DEFAULT '대기',
        reject_reason TEXT DEFAULT '',
        recurring_group_id TEXT,
        created_at TEXT NOT NULL,
        approved_at TEXT,
        approved_by TEXT,
        FOREIGN KEY (classroom_code) REFERENCES classrooms (code) ON UPDATE CASCADE
    )
    """)

    # 4. 문자 발송 내역 테이블
    cur.execute("""
    CREATE TABLE IF NOT EXISTS sms_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reservation_id INTEGER,
        recipient_phone TEXT NOT NULL,
        recipient_name TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT '성공',
        sent_at TEXT NOT NULL,
        provider_response TEXT DEFAULT ''
    )
    """)

    # 5. 시스템 환경설정 테이블
    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        description TEXT
    )
    """)

    # 기본 강의실 3곳 주입
    default_rooms = [
        ("인317", "인문관 317호 (학생신청가능)", 40, "빔프로젝터, 전자교탁, 유무선마이크, 에어컨", 1, 1, "학생 빈 시간대 신청 가능", 1),
        ("인107", "인문관 107호 (대형강의실)", 80, "대형 스크린, 빔프로젝터, 음향앰프, 무선마이크 2기", 0, 1, "조교/학과 전용 대여 공간", 2),
        ("인131", "인문관 131호 (세미나실)", 25, "대형 모니터, 화이트보드, 원형 회의테이블", 0, 1, "조교/학과 전용 대여 공간", 3)
    ]

    for room in default_rooms:
        cur.execute("""
        INSERT OR IGNORE INTO classrooms (code, name, capacity, equipment, allow_student, is_active, description, sort_order)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, room)

    # 기본 관리자 계정 생성 (admin / 1234)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("""
    INSERT OR IGNORE INTO users (username, name, phone, password_hash, role, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    """, ("admin", "학과조교", "010-0000-0000", "1234", "admin", now_str))

    # 기본 시스템 설정
    default_settings = [
        ("alarm_sound_enabled", "true", "실시간 신청 알림 사운드 활성화 (true/false)"),
        ("alarm_popup_enabled", "true", "실시간 신청 알림 팝업 활성화 (true/false)"),
        ("sms_auto_send", "true", "승인 시 자동 문자 발송 (true/false)"),
        ("sms_provider", "mock", "SMS 발송 엔진 (mock/coolsms/aligo)"),
        ("sms_api_key", "", "SMS API Key"),
        ("sms_api_secret", "", "SMS API Secret"),
        ("sms_sender_number", "02-1234-5678", "발신번호 (학과사무실)"),
        ("d_minus_one_rule", "true", "최소 하루 전 신청 제한 활성화 (true/false)")
    ]

    for s in default_settings:
        cur.execute("""
        INSERT OR IGNORE INTO settings (key, value, description)
        VALUES (?, ?, ?)
        """, s)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database permanent path:", DB_PATH)
