// 집현전 프론트엔드 핵심 자바스크립트

// 1. 오디오 차임벨 (Web Audio API 기반 띵동 효과음)
class SoundPlayer {
  constructor() {
    this.audioCtx = null;
    this.isEnabled = localStorage.getItem('alarm_sound_enabled') !== 'false';
  }

  initContext() {
    if (!this.audioCtx) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      this.audioCtx = new AudioContext();
    }
  }

  playChime() {
    if (!this.isEnabled) return;
    try {
      this.initContext();
      if (this.audioCtx.state === 'suspended') {
        this.audioCtx.resume();
      }

      const now = this.audioCtx.currentTime;
      // Ding (고음 E5 / 659.25Hz)
      const osc1 = this.audioCtx.createOscillator();
      const gain1 = this.audioCtx.createGain();
      osc1.type = 'sine';
      osc1.frequency.setValueAtTime(659.25, now);
      gain1.gain.setValueAtTime(0.3, now);
      gain1.gain.exponentialRampToValueAtTime(0.001, now + 0.6);
      osc1.connect(gain1);
      gain1.connect(this.audioCtx.destination);
      osc1.start(now);
      osc1.stop(now + 0.6);

      // Dong (중음 C5 / 523.25Hz)
      const osc2 = this.audioCtx.createOscillator();
      const gain2 = this.audioCtx.createGain();
      osc2.type = 'sine';
      osc2.frequency.setValueAtTime(523.25, now + 0.25);
      gain2.gain.setValueAtTime(0.35, now + 0.25);
      gain2.gain.exponentialRampToValueAtTime(0.001, now + 1.2);
      osc2.connect(gain2);
      gain2.connect(this.audioCtx.destination);
      osc2.start(now + 0.25);
      osc2.stop(now + 1.2);
    } catch (e) {
      console.log('Audio chime note:', e);
    }
  }

  setSoundEnabled(enabled) {
    this.isEnabled = enabled;
    localStorage.setItem('alarm_sound_enabled', enabled ? 'true' : 'false');
  }
}

const soundPlayer = new SoundPlayer();

// 2. 모달 열기/닫기 유틸리티
function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.add('active');
}

function closeModal(id) {
  const modal = document.getElementById(id);
  if (modal) modal.classList.remove('active');
}

// 3. 날짜 포맷 유틸리티
function formatDate(d) {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function getDayOfWeekName(dateStr) {
  const days = ['일', '월', '화', '수', '목', '금', '토'];
  const d = new Date(dateStr + 'T00:00:00');
  return days[d.getDay()];
}

// 4. WebSocket 실시간 알림 연결
function initWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws/admin`;
  let ws;

  function connect() {
    ws = new WebSocket(wsUrl);
    ws.onopen = () => {
      console.log('실시간 알림 채널 연결됨');
    };
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        handleRealtimeMessage(data);
      } catch (e) {
        console.error('WS parse error:', e);
      }
    };
    ws.onclose = () => {
      setTimeout(connect, 3000);
    };
  }
  connect();
}

function handleRealtimeMessage(data) {
  if (data.type === 'new_reservation') {
    const res = data.reservation;
    soundPlayer.playChime();
    showLiveToast(`새 신청: ${res.applicant_name} (${res.classroom_code}호, ${res.res_date} ${res.start_time}~${res.end_time})`);
    if (typeof loadReservations === 'function') loadReservations();
    if (typeof loadAdminData === 'function') loadAdminData();
  } else if (data.type === 'reservation_status_changed' || data.type === 'reservation_deleted') {
    if (typeof loadReservations === 'function') loadReservations();
    if (typeof loadAdminData === 'function') loadAdminData();
  }
}

function showLiveToast(message) {
  const toast = document.getElementById('liveToast');
  if (!toast) return;
  const msgEl = document.getElementById('liveToastMsg');
  if (msgEl) msgEl.innerText = message;
  toast.classList.add('show');
  setTimeout(() => {
    toast.classList.remove('show');
  }, 6000);
}

// 5. 카카오톡 및 모바일 공유 링크 복사
function copyShareLink() {
  const url = window.location.origin;
  if (navigator.clipboard) {
    navigator.clipboard.writeText(url).then(() => {
      alert(`[집현전] 모바일 접속 링크가 복사되었습니다!\n카카오톡 대화방에 붙여넣어 공유하세요.\n${url}`);
    });
  } else {
    prompt('접속 링크를 복사하여 카카오톡에 공유하세요:', url);
  }
}

// 6. QR코드 렌더러 (초경량 Canvas QR 구현)
function generateQRCode(canvasId, text) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const size = canvas.width || 200;
  
  // Clean background
  ctx.fillStyle = '#FFFFFF';
  ctx.fillRect(0, 0, size, size);

  // Using Google Chart QR API as image or fallback canvas
  const img = new Image();
  img.crossOrigin = 'anonymous';
  img.onload = function() {
    ctx.drawImage(img, 0, 0, size, size);
  };
  img.onerror = function() {
    ctx.fillStyle = '#1E3A8A';
    ctx.font = '12px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('QR Code URL:', size/2, size/2 - 10);
    ctx.fillText(text, size/2, size/2 + 15);
  };
  img.src = `https://api.qrserver.com/v1/create-qr-code/?size=${size}x${size}&data=${encodeURIComponent(text)}`;
}

// Global initialization
document.addEventListener('DOMContentLoaded', () => {
  initWebSocket();
});


// --- 캘린더 뷰 (FullCalendar) ---
let calendar = null;

function toggleView(viewType) {
  const btnTimetable = document.getElementById('btnViewTimetable');
  const btnCalendar = document.getElementById('btnViewCalendar');
  const timetableView = document.getElementById('timetableView');
  const calendarView = document.getElementById('calendarView');
  
  if (viewType === 'timetable') {
    btnTimetable.className = 'btn btn-primary btn-sm';
    btnCalendar.className = 'btn btn-outline btn-sm';
    timetableView.style.display = 'block';
    calendarView.style.display = 'none';
  } else {
    btnTimetable.className = 'btn btn-outline btn-sm';
    btnCalendar.className = 'btn btn-primary btn-sm';
    timetableView.style.display = 'none';
    calendarView.style.display = 'block';
    
    if (!calendar) {
      initCalendar();
    } else {
      calendar.render(); // resize fix
    }
  }
}

function initCalendar() {
  const calendarEl = document.getElementById('calendar');
  if (!calendarEl || typeof FullCalendar === 'undefined') return;
  
  calendar = new FullCalendar.Calendar(calendarEl, {
    initialView: 'dayGridMonth',
    locale: 'ko',
    headerToolbar: {
      left: 'prev,next today',
      center: 'title',
      right: 'dayGridMonth,timeGridWeek'
    },
    buttonText: {
      today: '오늘',
      month: '월간',
      week: '주간'
    },
    height: 'auto',
    events: [],
    eventClick: function(info) {
      const r = info.event.extendedProps;
      alert(`[${r.classroom_code}] ${r.applicant_name}\n목적: ${r.purpose_category}\n시간: ${r.start_time} ~ ${r.end_time}\n상태: ${r.status}`);
    }
  });
  calendar.render();
  updateCalendarEvents();
}

function updateCalendarEvents() {
  if (!calendar || !window.allReservations) return;
  
  // Clear old
  calendar.removeAllEvents();
  
  // Add new
  window.allReservations.forEach(r => {
    let bgColor = '#059669'; // 일반대여
    if (r.purpose_category === '수업') bgColor = '#2563EB';
    if (r.status === '대기') bgColor = '#F59E0B';
    if (r.status === '거절' || r.status === '취소') return;
    
    calendar.addEvent({
      title: `${r.classroom_code} (${r.applicant_name})`,
      start: `${r.res_date}T${r.start_time}:00`,
      end: `${r.res_date}T${r.end_time}:00`,
      backgroundColor: bgColor,
      borderColor: bgColor,
      extendedProps: r
    });
  });
}
