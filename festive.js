/* KMVTECHUG end-of-year feel. One file, one <script> line per page.
   Usage: <script src="https://kmvtechug.app/festive.js" defer data-brand="KMVTECH" data-accent="#3F51B5"></script>
   Shows from 1 Dec 2026 to 6 Jan 2027, then switches itself off. Also keeps the footer (c) year current. */
(function () {
  var s = document.currentScript || document.querySelector('script[src*="festive.js"]');
  var brand = (s && s.getAttribute('data-brand')) || 'KMVTECHUG';
  var accent = (s && s.getAttribute('data-accent')) || '#C9922A';
  var now = new Date(), y = now.getFullYear(), m = now.getMonth() + 1, d = now.getDate();

  // 1) Footer copyright year always current (e.g. 2026 -> 2027 on 1 January)
  function fixYear() {
    var foots = document.querySelectorAll('footer');
    for (var i = 0; i < foots.length; i++) {
      var w = document.createTreeWalker(foots[i], NodeFilter.SHOW_TEXT), n;
      while ((n = w.nextNode())) {
        if (/©\s*20\d\d/.test(n.nodeValue)) n.nodeValue = n.nodeValue.replace(/(©\s*)20\d\d/, '$1' + y);
      }
    }
  }

  // 2) Festive window: 1 Dec 2026 - 6 Jan 2027
  var inWindow = (y === 2026 && m === 12) || (y === 2027 && m === 1 && d <= 6);
  function run() {
    fixYear();
    if (!inWindow || (s && s.getAttribute('data-festive') === 'off')) return;
    var newYear = (m === 12 && d >= 31) || (y === 2027 && m === 1);
    var text = newYear
      ? 'Happy New Year 2027 from ' + brand + '!'
      : 'Thank you for 2026. Wishing you a bright 2027 from ' + brand + '.';
    var key = 'festive-closed-' + (newYear ? 'ny' : 'eoy');
    try { if (localStorage.getItem(key)) return; } catch (e) {}

    var css = document.createElement('style');
    css.textContent =
      '.fx-pill{position:fixed;left:16px;bottom:16px;z-index:60;max-width:calc(100% - 32px);display:flex;align-items:center;gap:12px;' +
      'background:#0D1B2A;color:#FFE9B0;border:1px solid ' + accent + ';border-left:5px solid ' + accent + ';border-radius:12px;padding:11px 14px;' +
      'font:600 13.5px/1.4 system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.28);animation:fxin .6s ease both}' +
      '.fx-pill button{background:none;border:0;color:#FFE9B0;font-size:18px;line-height:1;cursor:pointer;padding:2px 4px}' +
      '.fx-sp{position:fixed;inset:0;pointer-events:none;z-index:40;overflow:hidden}' +
      '.fx-sp i{position:absolute;width:6px;height:6px;background:#FFD166;transform:rotate(45deg);opacity:0;animation:fxtw 4s ease-in-out infinite}' +
      '@keyframes fxtw{0%,100%{opacity:0;transform:rotate(45deg) scale(.4)}50%{opacity:.75;transform:rotate(45deg) scale(1)}}' +
      '@keyframes fxin{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}' +
      '@media (prefers-reduced-motion:reduce){.fx-sp{display:none}.fx-pill{animation:none}}';
    document.head.appendChild(css);

    var sp = document.createElement('div'); sp.className = 'fx-sp'; sp.setAttribute('aria-hidden', 'true');
    for (var i = 0; i < 16; i++) {
      var e = document.createElement('i');
      e.style.left = (6 + (i * 37) % 90) + '%'; e.style.top = (5 + (i * 53) % 80) + '%';
      e.style.animationDelay = ((i * 0.37) % 4) + 's'; e.style.animationDuration = (3 + (i % 4)) + 's';
      if (i % 3 === 0) e.style.background = '#fff';
      sp.appendChild(e);
    }
    document.body.appendChild(sp);

    var pill = document.createElement('div'); pill.className = 'fx-pill'; pill.setAttribute('role', 'status');
    var t = document.createElement('span'); t.textContent = text;
    var b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-label', 'Close message'); b.textContent = '\u00d7';
    b.onclick = function () { pill.remove(); try { localStorage.setItem(key, '1'); } catch (e) {} };
    pill.appendChild(t); pill.appendChild(b); document.body.appendChild(pill);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
})();
