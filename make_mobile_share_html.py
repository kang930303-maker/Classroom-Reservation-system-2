import os
target = r"C:\Users\국사학과\.gemini\antigravity\scratch\jiphyeonjeon\app\templates\mobile_share.html"

content = """<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>집현전 모바일 접속 및 카카오톡 공유</title>
  <link rel="stylesheet" href="/static/css/style.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
</head>
<body style="background: #F1F5F9; display: flex; align-items: center; justify-content: center; min-height: 100vh; padding: 1rem;">
  <div class="card" style="max-width: 480px; width: 100%; text-align: center; padding: 2rem 1.5rem; box-shadow: 0 10px 25px rgba(0,0,0,0.08);">
    <div class="brand-icon" style="width: 50px; height: 50px; margin: 0 auto 1rem; font-size: 1.5rem;">집</div>
    <h2 style="color: #0F172A; font-size: 1.4rem; font-weight: 800; margin-bottom: 0.25rem;">집현전(集賢殿) 모바일 접속</h2>
    <p style="color: #64748B; font-size: 0.875rem; margin-bottom: 1.5rem;">국사학과 강의실 실시간 대여 및 이용 현황</p>

    <!-- QR Code Section -->
    <div style="background: white; border: 1px solid var(--border); border-radius: 16px; padding: 1.25rem; display: inline-block; margin-bottom: 1.5rem; box-shadow: 0 4px 12px rgba(0,0,0,0.03);">
      <canvas id="shareQrCanvas" width="200" height="200"></canvas>
      <div style="font-size: 0.75rem; color: #94A3B8; margin-top: 0.5rem;">스마트폰 기본 카메라로 비추면 바로 열립니다</div>
    </div>

    <!-- 공유 및 바로가기 버튼군 -->
    <div style="display: flex; flex-direction: column; gap: 0.75rem; margin-bottom: 1.5rem;">
      <button onclick="copyShareLink()" class="btn btn-accent" style="padding: 0.8rem; font-size: 0.95rem;">
        <i class="fa-solid fa-copy"></i> 카카오톡 공유 링크 복사하기
      </button>
      <a href="/" class="btn btn-primary" style="padding: 0.8rem; font-size: 0.95rem;">
        <i class="fa-solid fa-house"></i> 메인 예약 시스템 바로가기
      </a>
    </div>

    <!-- 모바일 홈 화면 추가 안내 -->
    <div style="background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 10px; padding: 1rem; text-align: left; font-size: 0.8rem; color: #1E3A8A;">
      <div style="font-weight: 700; margin-bottom: 0.35rem; display: flex; align-items: center; gap: 0.4rem;">
        <i class="fa-solid fa-circle-question"></i> 스마트폰 앱처럼 쓰는 팁 (PWA / 홈화면 추가)
      </div>
      <ul style="margin-left: 1.2rem; line-height: 1.6;">
        <li><strong>카카오톡</strong>에서 링크를 열고 우측 상단 <strong>[···]</strong> 버튼 ➔ <strong>[다른 브라우저로 열기]</strong> 클릭</li>
        <li>브라우저 메뉴에서 <strong>[홈 화면에 추가]</strong>를 누르면 스마트폰 바탕화면에 앱 아이콘이 생성되어 앱처럼 편리하게 실시간 이용할 수 있습니다!</li>
      </ul>
    </div>
  </div>

  <script src="/static/js/app.js"></script>
  <script>
    document.addEventListener('DOMContentLoaded', () => {
      const shareUrl = window.location.origin;
      generateQRCode('shareQrCanvas', shareUrl);
    });
  </script>
</body>
</html>
"""

with open(target, "w", encoding="utf-8") as f:
    f.write(content)
print("mobile_share.html created successfully")
