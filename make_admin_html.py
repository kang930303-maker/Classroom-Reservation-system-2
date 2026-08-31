import os
target = r"C:\Users\국사학과\.gemini\antigravity\scratch\jiphyeonjeon\app\templates\admin.html"

p1 = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>집현전 조교 관리실 - 국사학과 강의실 대여 관리</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
  <style>
    .admin-tab-btn {
      padding: 0.6rem 1.1rem;
      border: none;
      background: none;
      font-weight: 700;
      font-size: 0.9rem;
      color: #64748B;
      cursor: pointer;
      border-bottom: 3px solid transparent;
      transition: all 0.15s;
    }
    .admin-tab-btn.active {
      color: #1E3A8A;
      border-bottom-color: #1E3A8A;
    }
    .admin-section {
      display: none;
    }
    .admin-section.active {
      display: block;
    }
    .switch {
      position: relative;
      display: inline-block;
      width: 44px;
      height: 24px;
    }
    .switch input { opacity: 0; width: 0; height: 0; }
    .slider {
      position: absolute; cursor: pointer; top: 0; left: 0; right: 0; bottom: 0;
      background-color: #CBD5E1; transition: .2s; border-radius: 24px;
    }
    .slider:before {
      position: absolute; content: ""; height: 18px; width: 18px; left: 3px; bottom: 3px;
      background-color: white; transition: .2s; border-radius: 50%;
    }
    input:checked + .slider { background-color: #10B981; }
    input:checked + .slider:before { transform: translateX(20px); }
  </style>
</head>
<body>
  <header style="background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);">
    <div class="header-container">
      <a href="/" class="brand">
        <div class="brand-icon" style="background: #3B82F6; color: white;">조</div>
        <div class="brand-text">
          <h1>집현전 관리자 대시보드</h1>
          <p>국사학과 사무실 강의실 관리 시스템</p>
        </div>
      </a>
      <div class="nav-actions">
        <div style="display: flex; align-items: center; gap: 0.5rem; background: rgba(255,255,255,0.1); padding: 0.35rem 0.75rem; border-radius: 20px;">
          <i class="fa-solid fa-bell" style="color: #F59E0B;"></i>
          <span style="font-size: 0.8rem;">신청 알림음</span>
          <label class="switch">
            <input type="checkbox" id="alarmToggle" checked onchange="toggleAlarmSound(this.checked)">
            <span class="slider"></span>
          </label>
        </div>
        <button onclick="testChimeSound()" class="btn btn-outline btn-sm" title="알림음 테스트">
          <i class="fa-solid fa-volume-high"></i> 소리 테스트
        </button>
        <a href="/" class="btn btn-outline btn-sm">
          <i class="fa-solid fa-desktop"></i> 학생/대여 화면 보기
        </a>
        <button onclick="handleLogout()" class="btn btn-outline btn-sm">로그아웃</button>
      </div>
    </div>
  </header>

  <main>
    <!-- 상단 대시보드 상태 요약 카드 -->
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; margin-bottom: 1.25rem;">
      <div class="card" style="margin-bottom: 0; padding: 1rem; border-left: 4px solid #F59E0B;">
        <div style="font-size: 0.8rem; color: #64748B; font-weight: 600;">승인 대기 신청 건</div>
        <div style="font-size: 1.75rem; font-weight: 800; color: #D97706;" id="statPendingCount">0</div>
      </div>
      <div class="card" style="margin-bottom: 0; padding: 1rem; border-left: 4px solid #2563EB;">
        <div style="font-size: 0.8rem; color: #64748B; font-weight: 600;">오늘 대여 및 수업</div>
        <div style="font-size: 1.75rem; font-weight: 800; color: #2563EB;" id="statTodayCount">0</div>
      </div>
      <div class="card" style="margin-bottom: 0; padding: 1rem; border-left: 4px solid #10B981;">
        <div style="font-size: 0.8rem; color: #64748B; font-weight: 600;">운영 중인 공간</div>
        <div style="font-size: 1.75rem; font-weight: 800; color: #10B981;" id="statRoomCount">3</div>
      </div>
      <div class="card" style="margin-bottom: 0; padding: 1rem; border-left: 4px solid #0D9488;">
        <div style="font-size: 0.8rem; color: #64748B; font-weight: 600;">엑셀 파일 동기화</div>
        <div style="font-size: 0.9rem; font-weight: 700; color: #0F766E; margin-top: 0.5rem;" id="statExcelStatus">
          <button onclick="triggerExcelSync()" class="btn btn-sm btn-success" style="padding: 0.2rem 0.6rem;">지금 동기화</button>
        </div>
      </div>
    </div>

    <!-- 탭 네비게이션 -->
    <div class="card" style="padding: 0 1rem; margin-bottom: 1rem;">
      <div style="display: flex; gap: 0.5rem; overflow-x: auto; border-bottom: 1px solid var(--border);">
        <button class="admin-tab-btn active" onclick="switchAdminTab('tabApprovals')">
          <i class="fa-solid fa-list-check"></i> 신청 승인 & 대여 관리
        </button>
        <button class="admin-tab-btn" onclick="switchAdminTab('tabRecurring')">
          <i class="fa-solid fa-calendar-days"></i> 장기/정기 대여 일괄 등록
        </button>
        <button class="admin-tab-btn" onclick="switchAdminTab('tabClassrooms')">
          <i class="fa-solid fa-door-open"></i> 강의실 및 공간 관리
        </button>
        <button class="admin-tab-btn" onclick="switchAdminTab('tabExcel')">
          <i class="fa-solid fa-file-excel"></i> 엑셀 대장 연동
        </button>
        <button class="admin-tab-btn" onclick="switchAdminTab('tabSMS')">
          <i class="fa-solid fa-comment-sms"></i> 문자 발송 & 환경설정
        </button>
      </div>
    </div>
"""

with open(target, "w", encoding="utf-8") as f:
    f.write(p1)
print("admin.html part 1 written")
