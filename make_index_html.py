import os
target = r"C:\Users\국사학과\.gemini\antigravity\scratch\jiphyeonjeon\app\templates\index.html"

p1 = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>집현전(集賢殿) - 국사학과 강의실 대여 및 이용 시스템</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
</head>
<body>
  <header>
    <div class="header-container">
      <a href="/" class="brand">
        <div class="brand-icon">집</div>
        <div class="brand-text">
          <h1>집현전 (集賢殿)</h1>
          <p>국사학과 강의실 대여 및 이용 시스템</p>
        </div>
      </a>
      <div class="nav-actions">
        <button onclick="openShareModal()" class="btn btn-outline btn-sm" title="카카오톡 공유 및 QR코드">
          <i class="fa-solid fa-share-nodes"></i> 모바일/카톡 공유
        </button>
        {% if user %}
          <span style="font-size: 0.85rem; opacity: 0.9; margin: 0 4px;">
            <strong>{{ user.name }}</strong>님 ({{ "조교" if user.role == "admin" else "학생" }})
          </span>
          {% if user.role == "admin" %}
            <a href="/admin" class="btn btn-accent btn-sm">
              <i class="fa-solid fa-shield-halved"></i> 조교 관리실
            </a>
          {% else %}
            <button onclick="openMyReservationsModal()" class="btn btn-outline btn-sm">
              <i class="fa-solid fa-list-check"></i> 내 예약
            </button>
          {% endif %}
          <button onclick="handleLogout()" class="btn btn-outline btn-sm">로그아웃</button>
        {% else %}
          <button onclick="openModal('loginModal')" class="btn btn-outline btn-sm">
            <i class="fa-solid fa-right-to-bracket"></i> 로그인 / 가입
          </button>
          <a href="/admin" class="btn btn-accent btn-sm">
            <i class="fa-solid fa-user-shield"></i> 조교 로그인
          </a>
        {% endif %}
        <button onclick="openBookingModal()" class="btn btn-primary btn-sm" style="font-weight: 700;">
          <i class="fa-solid fa-calendar-plus"></i> 대여 신청
        </button>
      </div>
    </div>
  </header>
  <main>
    <div class="card" style="background: #EFF6FF; border-color: #BFDBFE; margin-bottom: 1rem; padding: 0.9rem 1.25rem;">
      <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.6rem;">
          <i class="fa-solid fa-circle-info" style="color: #2563EB; font-size: 1.2rem;"></i>
          <span style="font-size: 0.875rem; color: #1E3A8A;">
            <strong>[이용 수칙]</strong> 대여 신청은 <strong>선착순</strong>이며, <strong>최소 이용 하루 전</strong>까지 신청하셔야 합니다. (학생 신청: <strong>인317호</strong> 가능 / 인107·인131호는 조교 전용)
          </span>
        </div>
        <div class="legend-bar">
          <div class="legend-item"><span class="legend-dot" style="background: #2563EB;"></span> 수업</div>
          <div class="legend-item"><span class="legend-dot" style="background: #059669;"></span> 일반 대여</div>
          <div class="legend-item"><span class="legend-dot" style="background: #F59E0B;"></span> 승인 대기</div>
        </div>
      </div>
    </div>
    <div class="card" style="padding: 1rem 1.25rem;">
      <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem;">
        <div style="display: flex; align-items: center; gap: 0.5rem;">
          <button onclick="changeDate(-1)" class="btn btn-secondary btn-sm"><i class="fa-solid fa-chevron-left"></i> 전날</button>
          <button onclick="goToToday()" class="btn btn-secondary btn-sm">오늘</button>
          <button onclick="changeDate(1)" class="btn btn-secondary btn-sm">다음날 <i class="fa-solid fa-chevron-right"></i></button>
          <input type="date" id="selectedDateInput" class="form-control" style="width: auto; padding: 0.35rem 0.5rem; font-weight: 600;" onchange="handleDateChange(this.value)">
          <span id="dateDisplay" style="font-weight: 800; font-size: 1.05rem; margin-left: 0.35rem; color: #0F172A;"></span>
        </div>
        <div class="room-pills" id="roomPills">
          <button class="room-pill active" onclick="filterRoom('ALL')">전체 공간</button>
        </div>
      </div>
    </div>
    <div class="card" style="padding: 1rem;">
      <div class="card-header" style="margin-bottom: 0.75rem;">
        <div class="card-title">
          <i class="fa-solid fa-clock" style="color: #2563EB;"></i>
          <span>실시간 강의실 이용 시간표 현황</span>
        </div>
        <div style="display: flex; gap: 0.5rem;">
          <button onclick="loadReservations()" class="btn btn-secondary btn-sm" title="새로고침">
            <i class="fa-solid fa-arrows-rotate"></i> 실시간 갱신
          </button>
        </div>
      </div>
      <div class="timetable-wrapper">
        <div class="timetable-grid" id="timetableGrid">
          <div class="grid-header-cell" style="grid-column: 1;">공간</div>
          <div class="grid-header-cell">08:00</div>
          <div class="grid-header-cell">09:00</div>
          <div class="grid-header-cell">10:00</div>
          <div class="grid-header-cell">11:00</div>
          <div class="grid-header-cell">12:00</div>
          <div class="grid-header-cell">13:00</div>
          <div class="grid-header-cell">14:00</div>
          <div class="grid-header-cell">15:00</div>
          <div class="grid-header-cell">16:00</div>
          <div class="grid-header-cell">17:00</div>
          <div class="grid-header-cell">18:00</div>
          <div class="grid-header-cell">19:00</div>
          <div class="grid-header-cell">20:00</div>
        </div>
      </div>
    </div>
    <div class="card">
      <div class="card-header">
        <div class="card-title">
          <i class="fa-solid fa-list" style="color: #0D9488;"></i>
          <span>일일 상세 대여 내역</span>
        </div>
      </div>
      <div style="overflow-x: auto;">
        <table style="width: 100%; border-collapse: collapse; font-size: 0.875rem;">
          <thead>
            <tr style="background: #F1F5F9; border-bottom: 2px solid var(--border); text-align: center;">
              <th style="padding: 0.6rem;">강의실</th>
              <th style="padding: 0.6rem;">시간</th>
              <th style="padding: 0.6rem;">구분</th>
              <th style="padding: 0.6rem;">사용 목적</th>
              <th style="padding: 0.6rem;">대여자</th>
              <th style="padding: 0.6rem;">인원</th>
              <th style="padding: 0.6rem;">상태</th>
            </tr>
          </thead>
          <tbody id="dailyReservationTable">
            <tr>
              <td colspan="7" style="text-align: center; padding: 2rem; color: #94A3B8;">대여 일정을 불러오는 중입니다...</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </main>
"""

with open(target, "w", encoding="utf-8") as f:
    f.write(p1)
print("make_index_html part 1 written")
