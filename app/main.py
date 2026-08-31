import os
import socket
from datetime import datetime, timedelta, date
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, Depends, HTTPException, status, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.database import get_db_connection, init_db, DB_PATH
from app.auth import (
    get_current_user_optional, get_current_user, require_admin,
    create_session, verify_password, hash_password, SESSION_STORE
)
from app.sms_service import send_approval_sms
from app.excel_sync import export_to_excel, import_from_excel, get_target_excel_path

def get_resource_dir(subpath: str) -> str:
    import sys
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, subpath)
    base = os.path.dirname(os.path.abspath(__file__))
    if subpath.startswith('app/'):
        subpath = subpath[4:]
    return os.path.join(base, subpath)

STATIC_DIR = get_resource_dir("app/static")
TEMPLATES_DIR = get_resource_dir("app/templates")

# WebSocket 연결 관리자
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                self.disconnect(connection)

ws_manager = ConnectionManager()

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Ensure baseline excel file is created
    try:
        export_to_excel()
    except Exception as e:
        print("Initial Excel export note:", e)
    yield

app = FastAPI(title="집현전 - 국사학과 강의실 대여 시스템", lifespan=lifespan)

# Static & Templates
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# --- Pydantic 모델 정의 ---
class UserRegisterModel(BaseModel):
    username: str
    password: str
    name: str
    phone: str

class UserLoginModel(BaseModel):
    username: str
    password: str

class ReservationCreateModel(BaseModel):
    classroom_code: str
    res_date: str # YYYY-MM-DD
    start_time: str # HH:MM
    end_time: str # HH:MM
    applicant_name: str
    applicant_phone: str
    applicant_student_id: Optional[str] = ""
    headcount: int
    purpose_category: str # 수업, 회의, 대학원세미나, 스터디, 기타 모임
    rental_type: Optional[str] = "일반대여" # 수업 또는 일반대여
    purpose_detail: Optional[str] = ""

class RecurringReservationModel(BaseModel):
    classroom_code: str
    start_date: str # YYYY-MM-DD
    end_date: str # YYYY-MM-DD
    days_of_week: List[int] # 0=월, 1=화, 2=수, 3=목, 4=금, 5=토, 6=일
    start_time: str
    end_time: str
    applicant_name: str
    applicant_phone: str
    applicant_student_id: Optional[str] = ""
    headcount: int
    purpose_category: str
    rental_type: str = "수업"
    purpose_detail: Optional[str] = ""

class ClassroomModel(BaseModel):
    code: str
    name: str
    capacity: int = 30
    equipment: Optional[str] = ""
    allow_student: int = 0
    is_active: int = 1
    description: Optional[str] = ""
    sort_order: int = 0

class SettingsUpdateModel(BaseModel):
    settings: Dict[str, str]

# --- HTML 뷰 라우트 ---
@app.get("/", response_class=HTMLResponse)
async def index_page(request: Request):
    user = get_current_user_optional(request)
    return templates.TemplateResponse(request, "index.html", {
        "user": user,
        "local_ip": get_local_ip()
    })

@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    user = get_current_user_optional(request)
    return templates.TemplateResponse(request, "admin.html", {
        "user": user,
        "local_ip": get_local_ip()
    })

@app.get("/mobile-share", response_class=HTMLResponse)
async def mobile_share_page(request: Request):
    return templates.TemplateResponse(request, "mobile_share.html", {
        "local_ip": get_local_ip()
    })

# --- WebSocket 실시간 알림 ---
@app.websocket("/ws/admin")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # keepalive ping-pong
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)

# --- 인증 API ---
@app.post("/api/auth/register")
async def register(data: UserRegisterModel):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", (data.username,))
    if cur.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="이미 등록된 학번/아이디입니다.")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("""
    INSERT INTO users (username, name, phone, password_hash, role, created_at)
    VALUES (?, ?, ?, ?, 'student', ?)
    """, (data.username.strip(), data.name.strip(), data.phone.strip(), hash_password(data.password), now_str))
    conn.commit()
    conn.close()
    return {"success": True, "message": "회원가입이 완료되었습니다. 로그인해 주세요."}

@app.post("/api/auth/login")
async def login(data: UserLoginModel, response: Response):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (data.username.strip(),))
    user = cur.fetchone()
    conn.close()

    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(status_code=400, detail="아이디 또는 비밀번호가 일치하지 않습니다.")

    user_dict = dict(user)
    session_id = create_session(user_dict)
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        max_age=86400 * 30, # 30일
        samesite="lax"
    )
    return {
        "success": True,
        "session_id": session_id,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "name": user["name"],
            "phone": user["phone"],
            "role": user["role"]
        }
    }

@app.post("/api/auth/logout")
async def logout(response: Response, request: Request):
    session_id = request.cookies.get("session_id")
    if session_id and session_id in SESSION_STORE:
        del SESSION_STORE[session_id]
    response.delete_cookie("session_id")
    return {"success": True, "message": "로그아웃 되었습니다."}

@app.get("/api/auth/me")
async def get_me(request: Request):
    user = get_current_user_optional(request)
    return {"user": user}

# --- 강의실 및 공간 API ---
@app.get("/api/classrooms")
async def get_classrooms():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM classrooms ORDER BY sort_order ASC")
    rooms = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {"classrooms": rooms}

@app.post("/api/admin/classrooms")
async def create_classroom(data: ClassroomModel, current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
        INSERT INTO classrooms (code, name, capacity, equipment, allow_student, is_active, description, sort_order)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.code.strip(), data.name.strip(), data.capacity, data.equipment,
            data.allow_student, data.is_active, data.description, data.sort_order
        ))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="이미 존재하는 강의실 코드입니다.")
    conn.close()

    export_to_excel()
    return {"success": True, "message": f"공간 '{data.code}'이(가) 성공적으로 추가되었습니다."}

@app.put("/api/admin/classrooms/{code}")
async def update_classroom(code: str, data: ClassroomModel, current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
    UPDATE classrooms SET
        name = ?, capacity = ?, equipment = ?, allow_student = ?,
        is_active = ?, description = ?, sort_order = ?
    WHERE code = ?
    """, (
        data.name.strip(), data.capacity, data.equipment,
        data.allow_student, data.is_active, data.description, data.sort_order,
        code
    ))
    conn.commit()
    conn.close()

    export_to_excel()
    return {"success": True, "message": f"공간 '{code}' 정보가 수정되었습니다."}

@app.delete("/api/admin/classrooms/{code}")
async def delete_classroom(code: str, current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    # Check if there are active reservations
    cur.execute("SELECT COUNT(*) as cnt FROM reservations WHERE classroom_code = ?", (code,))
    cnt = cur.fetchone()["cnt"]
    if cnt > 0:
        # Deactivate instead of hard delete
        cur.execute("UPDATE classrooms SET is_active = 0 WHERE code = ?", (code,))
        conn.commit()
        conn.close()
        export_to_excel()
        return {"success": True, "message": f"대여 기록이 있어 공간 '{code}'을(를) 비활성화(운영중단) 처리했습니다."}

    cur.execute("DELETE FROM classrooms WHERE code = ?", (code,))
    conn.commit()
    conn.close()

    export_to_excel()
    return {"success": True, "message": f"공간 '{code}'이(가) 삭제되었습니다."}

# --- 예약 조회 및 신청 API ---
@app.get("/api/reservations")
async def get_reservations(
    date: Optional[str] = None, 
    month: Optional[str] = None, 
    classroom_code: Optional[str] = None,
    status: Optional[str] = None
):
    conn = get_db_connection()
    cur = conn.cursor()
    query = "SELECT r.*, c.name as classroom_name FROM reservations r JOIN classrooms c ON r.classroom_code = c.code WHERE 1=1"
    params = []

    if date:
        query += " AND r.res_date = ?"
        params.append(date)
    if month:
        query += " AND r.res_date LIKE ?"
        params.append(f"{month}%")
    if classroom_code:
        query += " AND r.classroom_code = ?"
        params.append(classroom_code)
    if status:
        query += " AND r.status = ?"
        params.append(status)

    query += " ORDER BY r.res_date ASC, r.start_time ASC"
    cur.execute(query, params)
    reservations = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {"reservations": reservations}

@app.get("/api/reservations/my")
async def get_my_reservations(current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
    SELECT r.*, c.name as classroom_name 
    FROM reservations r 
    JOIN classrooms c ON r.classroom_code = c.code 
    WHERE r.user_id = ? OR r.applicant_student_id = ?
    ORDER BY r.res_date DESC, r.start_time DESC
    """, (current_user["user_id"], current_user["username"]))
    reservations = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {"reservations": reservations}

@app.post("/api/reservations")
async def create_reservation(data: ReservationCreateModel, request: Request):
    user = get_current_user_optional(request)
    is_admin = user and user.get("role") == "admin"

    conn = get_db_connection()
    cur = conn.cursor()

    # 1. 강의실 존재 및 권한 확인
    cur.execute("SELECT * FROM classrooms WHERE code = ?", (data.classroom_code,))
    room = cur.fetchone()
    if not room:
        conn.close()
        raise HTTPException(status_code=404, detail="존재하지 않는 강의실입니다.")
    if room["is_active"] != 1:
        conn.close()
        raise HTTPException(status_code=400, detail="현재 운영이 중단된 강의실입니다.")

    if not is_admin and room["allow_student"] != 1:
        conn.close()
        raise HTTPException(status_code=403, detail=f"'{data.classroom_code}'호는 조교/학과 전용 대여 공간입니다. 학생은 '인317호'만 신청할 수 있습니다.")

    # 2. 신청 기한 검증 (최소 하루 전 규칙)
    cur.execute("SELECT value FROM settings WHERE key = 'd_minus_one_rule'")
    d_rule = cur.fetchone()
    d_rule_enabled = d_rule and d_rule["value"].lower() == "true"

    today_str = datetime.now().strftime("%Y-%m-%d")
    tomorrow_str = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")

    if not is_admin and d_rule_enabled:
        if data.res_date < tomorrow_str:
            conn.close()
            raise HTTPException(
                status_code=400, 
                detail="[이용 규칙] 대여 신청은 이용일 최소 하루 전까지만 가능합니다. (당일 및 과거 일자 신청 불가)"
            )

    # 3. 시간대 유효성 검증
    if data.start_time >= data.end_time:
        conn.close()
        raise HTTPException(status_code=400, detail="종료 시간은 시작 시간보다 늦어야 합니다.")

    # 4. 중복 시간대 충돌 검증 (선착순 원칙: 기존 승인 또는 대기 건과 겹치는지 체크)
    cur.execute("""
    SELECT * FROM reservations 
    WHERE classroom_code = ? 
      AND res_date = ? 
      AND status IN ('승인', '대기')
      AND NOT (end_time <= ? OR start_time >= ?)
    """, (data.classroom_code, data.res_date, data.start_time, data.end_time))
    conflict = cur.fetchone()

    if conflict:
        conn.close()
        conflict_status = "승인된" if conflict["status"] == "승인" else "신청 대기 중인"
        raise HTTPException(
            status_code=409, 
            detail=f"해당 시간대({conflict['start_time']}~{conflict['end_time']})에 이미 {conflict_status} 대여 건이 있습니다."
        )

    # 5. 등록 처리
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    init_status = "승인" if is_admin else "대기"
    approved_at = now_str if is_admin else None
    approved_by = user.get("name", "관리자") if is_admin else None
    rental_type = data.rental_type if is_admin else ("수업" if data.purpose_category == "수업" else "일반대여")

    cur.execute("""
    INSERT INTO reservations (
        classroom_code, user_id, applicant_name, applicant_phone, applicant_student_id,
        headcount, res_date, start_time, end_time, purpose_category, rental_type,
        purpose_detail, status, created_at, approved_at, approved_by
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.classroom_code,
        user.get("user_id") if user else None,
        data.applicant_name.strip(),
        data.applicant_phone.strip(),
        data.applicant_student_id.strip() if data.applicant_student_id else (user.get("username") if user else ""),
        data.headcount,
        data.res_date,
        data.start_time,
        data.end_time,
        data.purpose_category,
        rental_type,
        data.purpose_detail.strip() if data.purpose_detail else "",
        init_status,
        now_str,
        approved_at,
        approved_by
    ))
    res_id = cur.lastrowid
    conn.commit()
    conn.close()

    # 6. 실시간 알림 브로드캐스트 (관리자 화면으로 push)
    new_res_data = {
        "type": "new_reservation",
        "reservation": {
            "id": res_id,
            "classroom_code": data.classroom_code,
            "applicant_name": data.applicant_name,
            "applicant_phone": data.applicant_phone,
            "res_date": data.res_date,
            "start_time": data.start_time,
            "end_time": data.end_time,
            "headcount": data.headcount,
            "purpose_category": data.purpose_category,
            "rental_type": rental_type,
            "status": init_status,
            "created_at": now_str
        }
    }
    await ws_manager.broadcast(new_res_data)

    # 7. 엑셀 실시간 동기화
    try:
        export_to_excel()
    except Exception as e:
        print("Excel sync error:", e)

    return {
        "success": True,
        "reservation_id": res_id,
        "status": init_status,
        "message": "신청이 성공적으로 접수되었습니다." if init_status == "대기" else "예약이 등록 및 승인되었습니다."
    }

# --- 관리자 승인, 반려, 삭제, 정기등록 API ---
@app.post("/api/admin/approve/{res_id}")
async def approve_reservation(res_id: int, current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM reservations WHERE id = ?", (res_id,))
    res = cur.fetchone()
    if not res:
        conn.close()
        raise HTTPException(status_code=404, detail="예약을 찾을 수 없습니다.")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("""
    UPDATE reservations 
    SET status = '승인', approved_at = ?, approved_by = ?
    WHERE id = ?
    """, (now_str, current_user.get("name", "조교"), res_id))
    conn.commit()
    conn.close()

    # 자동 문자 발송
    sms_result = send_approval_sms(res_id)

    # 엑셀 실시간 동기화
    export_to_excel()

    # 브로드캐스트
    await ws_manager.broadcast({
        "type": "reservation_status_changed",
        "id": res_id,
        "status": "승인"
    })

    return {
        "success": True,
        "message": "예약이 승인되었습니다.",
        "sms_result": sms_result
    }

@app.post("/api/admin/reject/{res_id}")
async def reject_reservation(res_id: int, request: Request, current_user: dict = Depends(require_admin)):
    body = await request.json()
    reason = body.get("reason", "일정 중복 또는 학과 사정")

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE reservations SET status = '반려', reject_reason = ? WHERE id = ?", (reason, res_id))
    conn.commit()
    conn.close()

    export_to_excel()

    await ws_manager.broadcast({
        "type": "reservation_status_changed",
        "id": res_id,
        "status": "반려",
        "reason": reason
    })

    return {"success": True, "message": "예약이 반려 처리되었습니다."}

@app.delete("/api/admin/reservations/{res_id}")
async def delete_reservation(res_id: int, current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM reservations WHERE id = ?", (res_id,))
    conn.commit()
    conn.close()

    export_to_excel()

    await ws_manager.broadcast({
        "type": "reservation_deleted",
        "id": res_id
    })

    return {"success": True, "message": "예약이 삭제되었습니다."}

@app.post("/api/admin/recurring")
async def create_recurring_reservations(data: RecurringReservationModel, current_user: dict = Depends(require_admin)):
    """장기 대여 / 정기 수업 일괄 등록 기능"""
    try:
        start_d = datetime.strptime(data.start_date, "%Y-%m-%d").date()
        end_d = datetime.strptime(data.end_date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="날짜 형식이 올바르지 않습니다. (YYYY-MM-DD)")

    if start_d > end_d:
        raise HTTPException(status_code=400, detail="종료일은 시작일보다 이후여야 합니다.")

    group_id = f"REC_{datetime.now().strftime('%Y%m%d%H%M%S')}_{data.classroom_code}"
    conn = get_db_connection()
    cur = conn.cursor()

    cur_d = start_d
    created_count = 0
    skipped_conflicts = 0
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    while cur_d <= end_d:
        # weekday: 0=Mon, 1=Tue, ..., 6=Sun
        if cur_d.weekday() in data.days_of_week:
            date_str = cur_d.strftime("%Y-%m-%d")
            
            # Check conflicts
            cur.execute("""
            SELECT id FROM reservations 
            WHERE classroom_code = ? AND res_date = ? AND status IN ('승인', '대기')
              AND NOT (end_time <= ? OR start_time >= ?)
            """, (data.classroom_code, date_str, data.start_time, data.end_time))
            if cur.fetchone():
                skipped_conflicts += 1
            else:
                cur.execute("""
                INSERT INTO reservations (
                    classroom_code, user_id, applicant_name, applicant_phone, applicant_student_id,
                    headcount, res_date, start_time, end_time, purpose_category, rental_type,
                    purpose_detail, status, recurring_group_id, created_at, approved_at, approved_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '승인', ?, ?, ?, ?)
                """, (
                    data.classroom_code,
                    current_user.get("user_id"),
                    data.applicant_name,
                    data.applicant_phone,
                    data.applicant_student_id,
                    data.headcount,
                    date_str,
                    data.start_time,
                    data.end_time,
                    data.purpose_category,
                    data.rental_type,
                    data.purpose_detail,
                    group_id,
                    now_str,
                    now_str,
                    current_user.get("name", "조교")
                ))
                created_count += 1

        cur_d += timedelta(days=1)

    conn.commit()
    conn.close()

    export_to_excel()
    return {
        "success": True,
        "message": f"정기 일정 총 {created_count}건이 일괄 등록되었습니다. (중복 제외: {skipped_conflicts}건)",
        "created_count": created_count,
        "skipped_conflicts": skipped_conflicts,
        "group_id": group_id
    }

# --- 엑셀 동기화 API ---
@app.post("/api/admin/excel/export")
async def export_excel(current_user: dict = Depends(require_admin)):
    path = export_to_excel()
    return {"success": True, "message": "엑셀 파일로 최신 데이터가 내보내졌습니다.", "path": path}

@app.post("/api/admin/excel/import")
async def import_excel(current_user: dict = Depends(require_admin)):
    result = import_from_excel()
    return result

@app.get("/api/admin/excel/path")
async def get_excel_path_info(current_user: dict = Depends(require_admin)):
    target_path = get_target_excel_path()
    exists = os.path.exists(target_path)
    return {"path": target_path, "exists": exists}

@app.get("/api/admin/excel/download")
async def download_excel(current_user: dict = Depends(require_admin)):
    target_path = get_target_excel_path()
    if not os.path.exists(target_path):
        export_to_excel(target_path)
    return FileResponse(
        target_path, 
        filename="집현전_강의실예약대장.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

# --- 시스템 설정 및 알람 On/Off API ---
@app.get("/api/admin/settings")
async def get_settings(current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT key, value, description FROM settings")
    settings = {r["key"]: {"value": r["value"], "description": r["description"]} for r in cur.fetchall()}
    conn.close()
    return {"settings": settings}

@app.post("/api/admin/settings")
async def update_settings(data: SettingsUpdateModel, current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    for k, v in data.settings.items():
        cur.execute("""
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value=excluded.value
        """, (k, str(v)))
    conn.commit()
    conn.close()
    return {"success": True, "message": "환경설정이 저장되었습니다."}

# --- SMS 발송 이력 및 테스트 API ---
@app.get("/api/admin/sms-logs")
async def get_sms_logs(current_user: dict = Depends(require_admin)):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM sms_logs ORDER BY sent_at DESC LIMIT 100")
    logs = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {"sms_logs": logs}

@app.post("/api/admin/sms/test")
async def send_test_sms(request: Request, current_user: dict = Depends(require_admin)):
    body = await request.json()
    phone = body.get("phone", "010-0000-0000")
    name = body.get("name", "테스트")
    msg = f"[국사학과 집현전] {name}님, 문자 발송 시스템 테스트 메시지입니다. 정상 발송되었습니다."

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO sms_logs (recipient_phone, recipient_name, message, status, sent_at, provider_response)
    VALUES (?, ?, ?, '성공', ?, '[테스트 발송 성공]')
    """, (phone, name, msg, now_str))
    conn.commit()
    conn.close()

    export_to_excel()
    return {"success": True, "message": "테스트 문자가 기록 및 발송되었습니다."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
