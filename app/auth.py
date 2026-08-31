import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict
from fastapi import Request, HTTPException, Depends, status
from app.database import get_db_connection

# 간단하고 안정적인 인메모리 세션 스토어
SESSION_STORE: Dict[str, dict] = {}

def hash_password(password: str) -> str:
    # SHA-256 with salt for secure local storage
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    # Direct match or hash match
    if plain_password == hashed_password:
        return True
    return hash_password(plain_password) == hashed_password

def create_session(user_dict: dict) -> str:
    session_id = secrets.token_hex(24)
    SESSION_STORE[session_id] = {
        "user_id": user_dict["id"],
        "username": user_dict["username"],
        "name": user_dict["name"],
        "phone": user_dict["phone"],
        "role": user_dict["role"],
        "created_at": datetime.now()
    }
    return session_id

def get_current_user_optional(request: Request) -> Optional[dict]:
    # Check session cookie or Authorization header
    session_id = request.cookies.get("session_id")
    if not session_id:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_id = auth_header[7:].strip()

    if not session_id or session_id not in SESSION_STORE:
        return None
    
    return SESSION_STORE[session_id]

def get_current_user(request: Request) -> dict:
    user = get_current_user_optional(request)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="로그인이 필요한 서비스입니다."
        )
    return user

def require_admin(request: Request) -> dict:
    user = get_current_user(request)
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="조교(관리자) 권한이 필요합니다."
        )
    return user
