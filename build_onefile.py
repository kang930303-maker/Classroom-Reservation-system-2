import os
import shutil
import subprocess

PROJECT_DIR = r"C:\Users\국사학과\.gemini\antigravity\scratch\jiphyeonjeon"
DESKTOP_TARGET_DIR = r"C:\Users\국사학과\Desktop\사무실 작업 자료실"
os.makedirs(DESKTOP_TARGET_DIR, exist_ok=True)

# Build single-file executable with PyInstaller
cmd = [
    "python", "-m", "PyInstaller",
    "--noconfirm",
    "--onefile",
    "--windowed",
    "--name", "집현전_강의실관리시스템",
    f"--add-data={os.path.join(PROJECT_DIR, 'app', 'static')};app/static",
    f"--add-data={os.path.join(PROJECT_DIR, 'app', 'templates')};app/templates",
    "--hidden-import=uvicorn.logging",
    "--hidden-import=uvicorn.loops",
    "--hidden-import=uvicorn.loops.auto",
    "--hidden-import=uvicorn.protocols",
    "--hidden-import=uvicorn.protocols.http",
    "--hidden-import=uvicorn.protocols.http.auto",
    "--hidden-import=uvicorn.protocols.websockets",
    "--hidden-import=uvicorn.protocols.websockets.auto",
    "--hidden-import=uvicorn.lifespans",
    "--hidden-import=uvicorn.lifespans.on",
    "--hidden-import=openpyxl",
    "--hidden-import=jinja2",
    "--hidden-import=websockets",
    "--distpath", DESKTOP_TARGET_DIR,
    "--workpath", os.path.join(PROJECT_DIR, "build"),
    os.path.join(PROJECT_DIR, "launcher.py")
]

print("Building single-file .exe into Desktop folder...")
res = subprocess.run(cmd, cwd=PROJECT_DIR, capture_output=True, text=True)
print("Build finished with exit code:", res.returncode)
if res.returncode != 0:
    print("STDERR:", res.stderr[-2000:])
else:
    print("Successfully built:", os.path.join(DESKTOP_TARGET_DIR, "집현전_강의실관리시스템.exe"))
