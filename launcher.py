import os
import sys
import threading
import webbrowser
import socket
import time
import asyncio
import traceback
import tkinter as tk
from tkinter import messagebox

# Crash and execution logging
LOG_DIR = os.path.join(os.path.expanduser("~"), ".jiphyeonjeon_data")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "launcher.log")

def log(msg):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{timestamp}] {msg}\n")

log("Launcher starting...")

# PyInstaller bundle support
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BASE_DIR = sys._MEIPASS
    os.chdir(os.path.dirname(sys.executable))
    log(f"Running as frozen executable. MEIPASS={BASE_DIR}")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    log(f"Running in development mode. BASE_DIR={BASE_DIR}")

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    import uvicorn
    from app.main import app
    from app.database import init_db
    from app.excel_sync import export_to_excel, import_from_excel, get_target_excel_path
    log("Imported all modules successfully.")
except Exception as e:
    log(f"Import error:\n{traceback.format_exc()}")

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

class JiphyeonjeonLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("집현전(集賢殿) - 국사학과 강의실 관리 시스템")
        self.root.geometry("620x520")
        self.root.minsize(580, 480)
        self.root.configure(bg="#F8FAFC")

        self.server_thread = None
        self.local_ip = get_local_ip()
        self.port = 8000

        # DB & Excel Init
        try:
            init_db()
            self.excel_path = get_target_excel_path()
            export_to_excel(self.excel_path)
            log("DB and Excel initialized.")
        except Exception as e:
            log(f"DB/Excel init error:\n{traceback.format_exc()}")

        self.setup_ui()
        self.start_server()

        # Auto-open browser on launch after 1.5 seconds
        self.root.after(1500, self.auto_open_browser)

    def setup_ui(self):
        header_frame = tk.Frame(self.root, bg="#1E3A8A", height=75)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)

        title_lbl = tk.Label(header_frame, text="집현전 (集賢殿) - 국사학과 강의실 대여 관리", font=("맑은 고딕", 14, "bold"), fg="white", bg="#1E3A8A")
        title_lbl.pack(pady=(12, 2))

        sub_lbl = tk.Label(header_frame, text="데스크탑 실행기 · 엑셀 양방향 실시간 동기화 · 모바일/카카오톡 연동", font=("맑은 고딕", 9), fg="#93C5FD", bg="#1E3A8A")
        sub_lbl.pack()

        body_frame = tk.Frame(self.root, bg="#F8FAFC", padx=20, pady=15)
        body_frame.pack(fill="both", expand=True)

        status_card = tk.LabelFrame(body_frame, text=" [시스템 가동 상태] ", font=("맑은 고딕", 10, "bold"), fg="#1E3A8A", bg="white", padx=15, pady=10, relief="groove")
        status_card.pack(fill="x", pady=(0, 15))

        self.status_lbl = tk.Label(status_card, text="● 시스템 서버 정상 가동 중 (포트 8000)", font=("맑은 고딕", 10, "bold"), fg="#059669", bg="white")
        self.status_lbl.pack(anchor="w", pady=(0, 4))

        pc_url_lbl = tk.Label(status_card, text="• PC/데스크탑 접속 주소: http://localhost:8000", font=("맑은 고딕", 9, "bold"), fg="#1E3A8A", bg="white")
        pc_url_lbl.pack(anchor="w")

        mobile_url_lbl = tk.Label(status_card, text="• 모바일/카카오톡 공유 주소: http://" + self.local_ip + ":8000", font=("맑은 고딕", 9, "bold"), fg="#2563EB", bg="white")
        mobile_url_lbl.pack(anchor="w", pady=(0, 4))

        excel_info_lbl = tk.Label(status_card, text="• 엑셀 연동 대장 파일: " + str(self.excel_path), font=("맑은 고딕", 8), fg="#64748B", bg="white", wraplength=500, justify="left")
        excel_info_lbl.pack(anchor="w")

        btn_frame = tk.Frame(body_frame, bg="#F8FAFC")
        btn_frame.pack(fill="both", expand=True)

        btn_admin = tk.Button(btn_frame, text="🛡️ 조교 관리자 대시보드 열기", font=("맑은 고딕", 10, "bold"), bg="#1E3A8A", fg="white", activebackground="#1D4ED8", activeforeground="white", relief="raised", cursor="hand2", command=self.open_admin)
        btn_admin.grid(row=0, column=0, padx=6, pady=6, sticky="nsew", ipady=8)

        btn_student = tk.Button(btn_frame, text="🖥️ 학생 대여 현황판 열기", font=("맑은 고딕", 10, "bold"), bg="#2563EB", fg="white", activebackground="#1D4ED8", activeforeground="white", relief="raised", cursor="hand2", command=self.open_student)
        btn_student.grid(row=0, column=1, padx=6, pady=6, sticky="nsew", ipady=8)

        btn_open_excel = tk.Button(btn_frame, text="📊 엑셀 대장(.xlsx) 바로 열기", font=("맑은 고딕", 10, "bold"), bg="#0D9488", fg="white", activebackground="#0F766E", activeforeground="white", relief="raised", cursor="hand2", command=self.open_excel)
        btn_open_excel.grid(row=1, column=0, padx=6, pady=6, sticky="nsew", ipady=8)

        btn_sync_excel = tk.Button(btn_frame, text="🔄 엑셀 파일과 지금 동기화", font=("맑은 고딕", 10, "bold"), bg="#10B981", fg="white", activebackground="#059669", activeforeground="white", relief="raised", cursor="hand2", command=self.sync_excel)
        btn_sync_excel.grid(row=1, column=1, padx=6, pady=6, sticky="nsew", ipady=8)

        btn_qr = tk.Button(btn_frame, text="📱 모바일/카톡 접속 QR코드 안내", font=("맑은 고딕", 10, "bold"), bg="#F59E0B", fg="#0F172A", activebackground="#D97706", activeforeground="white", relief="raised", cursor="hand2", command=self.open_mobile_share)
        btn_qr.grid(row=2, column=0, padx=6, pady=6, sticky="nsew", ipady=8)

        btn_refresh = tk.Button(btn_frame, text="⚡ 시스템 상태 새로고침", font=("맑은 고딕", 10), bg="#E2E8F0", fg="#334155", activebackground="#CBD5E1", relief="groove", cursor="hand2", command=self.refresh_status)
        btn_refresh.grid(row=2, column=1, padx=6, pady=6, sticky="nsew", ipady=8)

        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=1)

        footer_lbl = tk.Label(self.root, text="국사학과 집현전 강의실 대여 관리 시스템 | 창을 닫으시면 백그라운드 서버가 종료됩니다.", font=("맑은 고딕", 8), fg="#94A3B8", bg="#F8FAFC", pady=6)
        footer_lbl.pack(side="bottom")

    def start_server(self):
        def run_uvicorn():
            try:
                log("Starting uvicorn server in worker thread...")
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                config = uvicorn.Config(app=app, host="0.0.0.0", port=self.port, log_level="warning", loop="asyncio")
                server = uvicorn.Server(config)
                loop.run_until_complete(server.serve())
                log("Uvicorn server exited.")
            except Exception as e:
                log(f"Uvicorn startup exception:\n{traceback.format_exc()}")

        self.server_thread = threading.Thread(target=run_uvicorn, daemon=True)
        self.server_thread.start()

    def auto_open_browser(self):
        try:
            log("Auto-opening default browser at http://localhost:8000")
            webbrowser.open("http://localhost:8000/")
        except Exception as e:
            log(f"Auto-open browser error: {e}")

    def open_admin(self):
        webbrowser.open("http://localhost:8000/admin")

    def open_student(self):
        webbrowser.open("http://localhost:8000/")

    def open_mobile_share(self):
        webbrowser.open("http://localhost:8000/mobile-share")

    def open_excel(self):
        target = get_target_excel_path()
        if not os.path.exists(target):
            export_to_excel(target)
        try:
            os.startfile(target)
        except Exception as e:
            messagebox.showerror("오류", "엑셀 파일을 열 수 없습니다:\n" + str(e))

    def sync_excel(self):
        target = get_target_excel_path()
        if not os.path.exists(target):
            export_to_excel(target)
            messagebox.showinfo("엑셀 생성", "새로운 엑셀 대장이 생성되었습니다:\n" + str(target))
            return

        res = import_from_excel(target)
        if res.get("success"):
            messagebox.showinfo("동기화 완료", "엑셀 대장과의 동기화가 성공적으로 완료되었습니다!\n\n" + str(res.get("message")))
        else:
            messagebox.showerror("동기화 실패", res.get("message", "동기화 중 오류 발생"))

    def refresh_status(self):
        self.excel_path = get_target_excel_path()
        self.local_ip = get_local_ip()
        messagebox.showinfo("상태 갱신", "시스템 상태가 갱신되었습니다.\n- IP: " + str(self.local_ip) + "\n- 엑셀 파일: " + str(self.excel_path))

if __name__ == "__main__":
    try:
        root = tk.Tk()
        launcher = JiphyeonjeonLauncher(root)
        root.mainloop()
        log("Tkinter mainloop exited cleanly.")
    except Exception as e:
        log(f"Fatal launcher exception:\n{traceback.format_exc()}")
