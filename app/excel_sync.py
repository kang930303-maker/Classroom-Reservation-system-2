import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
from app.database import get_db_connection

DESKTOP_DIR = r"C:\Users\국사학과\Desktop\사무실 작업 자료실"
DEFAULT_EXCEL_PATH = os.path.join(DESKTOP_DIR, "집현전_강의실예약대장.xlsx")

def ensure_desktop_dir():
    try:
        os.makedirs(DESKTOP_DIR, exist_ok=True)
    except Exception as e:
        print("Desktop dir create note:", e)

def get_target_excel_path():
    ensure_desktop_dir()
    if os.path.exists(DESKTOP_DIR):
        return DEFAULT_EXCEL_PATH
    # Fallback to project root if desktop dir not accessible
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "집현전_강의실예약대장.xlsx"))

def apply_header_style(cell, text, bg_color="1E3A8A", font_color="FFFFFF"):
    cell.value = text
    cell.font = Font(name="맑은 고딕", size=11, bold=True, color=font_color)
    cell.fill = PatternFill(start_color=bg_color, end_color=bg_color, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )
    cell.border = thin_border

def apply_data_style(cell, value, align="center", is_even=False):
    cell.value = value
    cell.font = Font(name="맑은 고딕", size=10)
    bg_color = "F8FAFC" if is_even else "FFFFFF"
    cell.fill = PatternFill(start_color=bg_color, end_color=bg_color, fill_type="solid")
    cell.alignment = Alignment(horizontal=align, vertical="center")
    thin_border = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )
    cell.border = thin_border

def export_to_excel(excel_path=None):
    if not excel_path:
        excel_path = get_target_excel_path()

    wb = openpyxl.Workbook()
    # 1. 예약 대장 시트
    ws_res = wb.active
    ws_res.title = "예약및대여현황"
    ws_res.views.sheetView[0].showGridLines = True

    headers_res = [
        "예약ID", "강의실", "구분", "대여일자", "시작시간", "종료시간", 
        "대여자성명", "연락처", "학번", "인원수", "사용목적", 
        "상태", "상세목적", "반려사유", "신청일시", "승인일시", "승인자"
    ]

    for col_idx, h in enumerate(headers_res, 1):
        apply_header_style(ws_res.cell(row=1, column=col_idx), h, bg_color="1E3A8A")

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM reservations ORDER BY res_date DESC, start_time DESC")
    reservations = cur.fetchall()

    for row_idx, r in enumerate(reservations, 2):
        is_even = (row_idx % 2 == 0)
        apply_data_style(ws_res.cell(row=row_idx, column=1), r["id"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=2), r["classroom_code"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=3), r["rental_type"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=4), r["res_date"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=5), r["start_time"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=6), r["end_time"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=7), r["applicant_name"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=8), r["applicant_phone"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=9), r["applicant_student_id"] or "", align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=10), r["headcount"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=11), r["purpose_category"], align="center", is_even=is_even)
        
        # 상태에 따른 배색
        status_cell = ws_res.cell(row=row_idx, column=12)
        apply_data_style(status_cell, r["status"], align="center", is_even=is_even)
        if r["status"] == "승인":
            status_cell.font = Font(name="맑은 고딕", size=10, bold=True, color="15803D") # Green
        elif r["status"] == "대기":
            status_cell.font = Font(name="맑은 고딕", size=10, bold=True, color="D97706") # Orange
        elif r["status"] == "반려":
            status_cell.font = Font(name="맑은 고딕", size=10, bold=True, color="DC2626") # Red

        apply_data_style(ws_res.cell(row=row_idx, column=13), r["purpose_detail"] or "", align="left", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=14), r["reject_reason"] or "", align="left", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=15), r["created_at"], align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=16), r["approved_at"] or "", align="center", is_even=is_even)
        apply_data_style(ws_res.cell(row=row_idx, column=17), r["approved_by"] or "", align="center", is_even=is_even)

    # 2. 강의실/공간 목록 시트
    ws_rooms = wb.create_sheet(title="강의실및공간목록")
    ws_rooms.views.sheetView[0].showGridLines = True
    headers_rooms = ["강의실코드", "강의실명", "수용인원", "구비시설", "학생신청가능(1/0)", "운영상태(1/0)", "설명", "정렬순서"]
    for col_idx, h in enumerate(headers_rooms, 1):
        apply_header_style(ws_rooms.cell(row=1, column=col_idx), h, bg_color="0F766E") # Dark Teal

    cur.execute("SELECT * FROM classrooms ORDER BY sort_order ASC")
    classrooms = cur.fetchall()
    for row_idx, c in enumerate(classrooms, 2):
        is_even = (row_idx % 2 == 0)
        apply_data_style(ws_rooms.cell(row=row_idx, column=1), c["code"], align="center", is_even=is_even)
        apply_data_style(ws_rooms.cell(row=row_idx, column=2), c["name"], align="left", is_even=is_even)
        apply_data_style(ws_rooms.cell(row=row_idx, column=3), c["capacity"], align="center", is_even=is_even)
        apply_data_style(ws_rooms.cell(row=row_idx, column=4), c["equipment"] or "", align="left", is_even=is_even)
        apply_data_style(ws_rooms.cell(row=row_idx, column=5), c["allow_student"], align="center", is_even=is_even)
        apply_data_style(ws_rooms.cell(row=row_idx, column=6), c["is_active"], align="center", is_even=is_even)
        apply_data_style(ws_rooms.cell(row=row_idx, column=7), c["description"] or "", align="left", is_even=is_even)
        apply_data_style(ws_rooms.cell(row=row_idx, column=8), c["sort_order"], align="center", is_even=is_even)

    # 3. SMS 발송 내역 시트
    ws_sms = wb.create_sheet(title="문자발송이력")
    ws_sms.views.sheetView[0].showGridLines = True
    headers_sms = ["발송ID", "예약ID", "수신자명", "수신번호", "발송메시지", "상태", "발송일시", "결과상세"]
    for col_idx, h in enumerate(headers_sms, 1):
        apply_header_style(ws_sms.cell(row=1, column=col_idx), h, bg_color="475569") # Slate

    cur.execute("SELECT * FROM sms_logs ORDER BY sent_at DESC LIMIT 200")
    sms_logs = cur.fetchall()
    for row_idx, s in enumerate(sms_logs, 2):
        is_even = (row_idx % 2 == 0)
        apply_data_style(ws_sms.cell(row=row_idx, column=1), s["id"], align="center", is_even=is_even)
        apply_data_style(ws_sms.cell(row=row_idx, column=2), s["reservation_id"] or "", align="center", is_even=is_even)
        apply_data_style(ws_sms.cell(row=row_idx, column=3), s["recipient_name"], align="center", is_even=is_even)
        apply_data_style(ws_sms.cell(row=row_idx, column=4), s["recipient_phone"], align="center", is_even=is_even)
        apply_data_style(ws_sms.cell(row=row_idx, column=5), s["message"], align="left", is_even=is_even)
        apply_data_style(ws_sms.cell(row=row_idx, column=6), s["status"], align="center", is_even=is_even)
        apply_data_style(ws_sms.cell(row=row_idx, column=7), s["sent_at"], align="center", is_even=is_even)
        apply_data_style(ws_sms.cell(row=row_idx, column=8), s["provider_response"] or "", align="left", is_even=is_even)

    # 컬럼 너비 자동 조정
    for ws in [ws_res, ws_rooms, ws_sms]:
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val = str(cell.value or '')
                # 한글 글자수 고려 가중치 계산
                length = sum(2 if ord(char) > 128 else 1 for char in val)
                if length > max_len:
                    max_len = length
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    conn.close()
    
    # 파일 저장
    wb.save(excel_path)
    print(f"Excel exported successfully to: {excel_path}")
    return excel_path

def import_from_excel(excel_path=None):
    if not excel_path:
        excel_path = get_target_excel_path()

    if not os.path.exists(excel_path):
        return {"success": False, "message": f"엑셀 파일을 찾을 수 없습니다: {excel_path}"}

    wb = openpyxl.load_workbook(excel_path, data_only=True)
    conn = get_db_connection()
    cur = conn.cursor()

    updated_count = 0
    inserted_count = 0
    room_updated_count = 0

    # 1. 강의실 목록 시트 동기화
    if "강의실및공간목록" in wb.sheetnames:
        ws_rooms = wb["강의실및공간목록"]
        for row in ws_rooms.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue
            code = str(row[0]).strip()
            name = str(row[1] or code).strip()
            capacity = int(row[2] or 30)
            equipment = str(row[3] or '').strip()
            allow_student = int(row[4] if row[4] is not None else 0)
            is_active = int(row[5] if row[5] is not None else 1)
            description = str(row[6] or '').strip()
            sort_order = int(row[7] or 0)

            cur.execute("""
            INSERT INTO classrooms (code, name, capacity, equipment, allow_student, is_active, description, sort_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                name=excluded.name,
                capacity=excluded.capacity,
                equipment=excluded.equipment,
                allow_student=excluded.allow_student,
                is_active=excluded.is_active,
                description=excluded.description,
                sort_order=excluded.sort_order
            """, (code, name, capacity, equipment, allow_student, is_active, description, sort_order))
            room_updated_count += 1

    # 2. 예약 대장 시트 동기화
    if "예약및대여현황" in wb.sheetnames:
        ws_res = wb["예약및대여현황"]
        for row in ws_res.iter_rows(min_row=2, values_only=True):
            if not row or (not row[0] and not row[1]):
                continue
            
            res_id = row[0]
            classroom_code = str(row[1]).strip() if row[1] else "인317"
            rental_type = str(row[2] or '일반대여').strip()
            res_date = str(row[3] or '').strip()
            start_time = str(row[4] or '').strip()
            end_time = str(row[5] or '').strip()
            applicant_name = str(row[6] or '').strip()
            applicant_phone = str(row[7] or '').strip()
            applicant_student_id = str(row[8] or '').strip()
            headcount = int(row[9] or 1)
            purpose_category = str(row[10] or '기타 모임').strip()
            status = str(row[11] or '대기').strip()
            purpose_detail = str(row[12] or '').strip()
            reject_reason = str(row[13] or '').strip()
            created_at = str(row[14] or datetime.now().strftime("%Y-%m-%d %H:%M:%S")).strip()
            approved_at = str(row[15] or '').strip() if row[15] else None
            approved_by = str(row[16] or '').strip() if row[16] else None

            if not res_date or not start_time or not end_time or not applicant_name:
                continue

            if res_id:
                try:
                    res_id_int = int(res_id)
                    cur.execute("""
                    UPDATE reservations SET
                        classroom_code=?, rental_type=?, res_date=?, start_time=?, end_time=?,
                        applicant_name=?, applicant_phone=?, applicant_student_id=?, headcount=?,
                        purpose_category=?, status=?, purpose_detail=?, reject_reason=?,
                        approved_at=?, approved_by=?
                    WHERE id=?
                    """, (
                        classroom_code, rental_type, res_date, start_time, end_time,
                        applicant_name, applicant_phone, applicant_student_id, headcount,
                        purpose_category, status, purpose_detail, reject_reason,
                        approved_at, approved_by, res_id_int
                    ))
                    if cur.rowcount > 0:
                        updated_count += 1
                    else:
                        # If ID not found, insert
                        cur.execute("""
                        INSERT INTO reservations (
                            classroom_code, rental_type, res_date, start_time, end_time,
                            applicant_name, applicant_phone, applicant_student_id, headcount,
                            purpose_category, status, purpose_detail, reject_reason,
                            created_at, approved_at, approved_by
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            classroom_code, rental_type, res_date, start_time, end_time,
                            applicant_name, applicant_phone, applicant_student_id, headcount,
                            purpose_category, status, purpose_detail, reject_reason,
                            created_at, approved_at, approved_by
                        ))
                        inserted_count += 1
                except ValueError:
                    continue
            else:
                cur.execute("""
                INSERT INTO reservations (
                    classroom_code, rental_type, res_date, start_time, end_time,
                    applicant_name, applicant_phone, applicant_student_id, headcount,
                    purpose_category, status, purpose_detail, reject_reason,
                    created_at, approved_at, approved_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    classroom_code, rental_type, res_date, start_time, end_time,
                    applicant_name, applicant_phone, applicant_student_id, headcount,
                    purpose_category, status, purpose_detail, reject_reason,
                    created_at, approved_at, approved_by
                ))
                inserted_count += 1

    conn.commit()
    conn.close()

    # Re-export to ensure neat formatting and updated IDs
    export_to_excel(excel_path)

    return {
        "success": True,
        "message": f"동기화 완료: 예약 {updated_count}건 수정, {inserted_count}건 신규 등록, 공간 {room_updated_count}개 갱신",
        "updated": updated_count,
        "inserted": inserted_count,
        "rooms_updated": room_updated_count
    }
