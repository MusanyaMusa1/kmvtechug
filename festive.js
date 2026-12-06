
/*
 * KMVTECHUG — Year-End Experience
 * Active: 1 December 2026 – 6 January 2027
 *
 * Usage:
 * <script src="https://kmvtechug.app/festive.js"
 *   defer data-brand="KMVTECH"
 *   data-accent="#C9A66B"></script>
 */
(function () {
  'use strict';

  var script = document.currentScript ||
    document.querySelector('script[src*="festive.js"]');

  var brand = (script && script.getAttribute('data-brand')) ||
    'KMVTECHUG';

  var accent = (script && script.getAttribute('data-accent')) ||
    '#C9A66B';

  // Accept only valid six-digit hex colours.
  if (!/^#[0-9a-f]{6}$/i.test(accent)) {
    accent = '#C9A66B';
  }

  var dismissedPrefix = 'kmv-year-end-dismissed-';
  var styleId = 'kmv-year-end-styles';

  // 1. Keep footer copyright years current.
  function fixYear() {
    var year = new Date().getFullYear();
    var footers = document.querySelectorAll('footer');

    footers.forEach(function (footer) {
      var walker = document.createTreeWalker(
        footer,
        NodeFilter.SHOW_TEXT
      );

      var node;

      while ((node = walker.nextNode())) {
        node.nodeValue = node.nodeValue.replace(
          /(©|\(c\))\s*20\d{2}(?!\s*[-–]\s*20\d{2})/gi,
          '$1 ' + year
        );
      }
    });
  }

  // 2. Determine the seasonal display period.
  function getPeriod() {
    var now = new Date();
    var year = now.getFullYear();
    var month = now.getMonth() + 1;
    var day = now.getDate();

    if (year === 2026 && month === 12) {
      return 'eoy';
    }

    if (year === 2027 && month === 1 && day <= 6) {
      return 'newyear';
    }

    return null;
  }

  // 3. Seasonal content.
  function getContent(period) {
    if (period === 'newyear') {
      return {
        eyebrow: 'LOOKING AHEAD · 2027',
        heading: 'A new chapter begins.',
        message:
          'Wishing you a purposeful and productive 2027. Thank you for being part of our journey.'
      };
    }

    return {
      eyebrow: 'YEAR-END NOTE · 2026',
      heading: 'A year of progress.',
      message:
        'Thank you for being part of our 2026 journey. We look forward to building more together in 2027.'
    };
  }

  // 4. Remove the experience after the seasonal period.
  function scheduleEnd() {
    var end = new Date(2027, 0, 7, 0, 0, 0, 0);
    var delay = end.getTime() - Date.now();

    if (delay > 0) {
      window.setTimeout(removeExperience, delay);
    }
  }

  function removeExperience() {
    var card = document.querySelector('.kmv-year-end');
    if (card) card.remove();

    var style = document.getElementById(styleId);
    if (style) style.remove();
  }

  // 5. Add the visual design.
  function addStyles() {
    if (document.getElementById(styleId)) return;

    var style = document.createElement('style');
    style.id = styleId;

    style.textContent = `
      .kmv-year-end {
        position: fixed;
        right: 24px;
        bottom: 24px;
        z-index: 9999;
        width: min(390px, calc(100vw - 32px));
        box-sizing: border-box;
        padding: 22px 23px 18px;
        overflow: hidden;
        color: #F8FAFC;
        background:
          radial-gradient(
            ellipse at 100% 0%,
            rgba(201,166,107,.15),
            transparent 58%
          ),
          linear-gradient(145deg, #102039, #091321);
        border: 1px solid rgba(201,166,107,.55);
        border-radius: 17px;
        box-shadow: 0 18px 55px rgba(0,0,0,.25);
        font-family: Inter, ui-sans-serif, system-ui,
          -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        animation: kmv-enter .55s ease both;
      }

      .kmv-year-end::before {
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 3px;
        background: ${accent};
      }

      .kmv-year-end-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-bottom: 19px;
      }

      .kmv-year-end-label {
        color: ${accent};
        font-size: 10px;
        font-weight: 750;
        letter-spacing: 1.5px;
        text-transform: uppercase;
      }

      .kmv-year-end-close {
        display: grid;
        place-items: center;
        width: 30px;
        height: 30px;
        padding: 0;
        border: 1px solid rgba(255,255,255,.16);
        border-radius: 50%;
        background: rgba(255,255,255,.06);
        color: #F8FAFC;
        font-size: 19px;
        line-height: 1;
        cursor: pointer;
        transition: background .2s ease,
                    border-color .2s ease;
      }

      .kmv-year-end-close:hover {
        background: rgba(255,255,255,.15);
        border-color: ${accent};
      }

      .kmv-year-end h2 {
        margin: 0 0 10px;
        max-width: 310px;
        color: #FFFFFF;
        font-size: clamp(21px, 5vw, 27px);
        font-weight: 700;
        letter-spacing: -.8px;
        line-height: 1.2;
      }

      .kmv-year-end-message {
        margin: 0;
        color: #CBD5E1;
        font-size: 13px;
        font-weight: 400;
        line-height: 1.75;
      }

      .kmv-year-end-bottom {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-top: 19px;
        padding-top: 14px;
        border-top: 1px solid rgba(255,255,255,.12);
      }

      .kmv-year-end-brand {
        color: ${accent};
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1.2px;
        text-transform: uppercase;
      }

      .kmv-year-end-tagline {
        color: #94A3B8;
        font-size: 10px;
        letter-spacing: .3px;
      }

      @keyframes kmv-enter {
        from {
          opacity: 0;
          transform: translateY(14px);
        }
        to {
          opacity: 1;
          transform: translateY(0);
        }
      }

      @media (max-width: 480px) {
        .kmv-year-end {
          right: 16px;
          bottom: 16px;
          width: calc(100vw - 32px);
          padding: 19px;
          border-radius: 15px;
        }
      }

      @media (prefers-reduced-motion: reduce) {
        .kmv-year-end {
          animation: none;
        }
      }
    `;

    document.head.appendChild(style);
  }

  // 6. Create the seasonal card.
  function showExperience(period) {
    if (document.querySelector('.kmv-year-end')) return;

    var key = dismissedPrefix + period;

    try {
      if (localStorage.getItem(key)) return;
    } catch (error) {}

    var content = getContent(period);

    addStyles();

    var card = document.createElement('section');
    card.className = 'kmv-year-end';
    card.setAttribute('role', 'region');
    card.setAttribute('aria-label', 'Year-end message');

    var top = document.createElement('div');
    top.className = 'kmv-year-end-top';

    var label = document.createElement('span');
    label.className = 'kmv-year-end-label';
    label.textContent = content.eyebrow;

    var close = document.createElement('button');
    close.className = 'kmv-year-end-close';
    close.type = 'button';
    close.setAttribute('aria-label', 'Dismiss message');
    close.textContent = '×';

    close.addEventListener('click', function () {
      card.remove();

      try {
        localStorage.setItem(key, '1');
      } catch (error) {}
    });

    top.appendChild(label);
    top.appendChild(close);

    var heading = document.createElement('h2');
    heading.textContent = content.heading;

    var message = document.createElement('p');
    message.className = 'kmv-year-end-message';
    message.textContent = content.message;

    var bottom = document.createElement('div');
    bottom.className = 'kmv-year-end-bottom';

    var brandName = document.createElement('span');
    brandName.className = 'kmv-year-end-brand';
    brandName.textContent = brand;

    var tagline = document.createElement('span');
    tagline.className = 'kmv-year-end-tagline';
    tagline.textContent = 'Moving forward.';

    bottom.appendChild(brandName);
    bottom.appendChild(tagline);

    card.appendChild(top);
    card.appendChild(heading);
    card.appendChild(message);
    card.appendChild(bottom);

    document.body.appendChild(card);
  }

  // 7. Initialise.
  function run() {
    fixYear();

    var period = getPeriod();

    if (!period || (script &&
        script.getAttribute('data-festive') === 'off')) {
      return;
    }

    showExperience(period);
    scheduleEnd();

    // Also check when someone returns to an already-open page.
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible' &&
          !getPeriod()) {
        removeExperience();
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', run);
  } else {
    run();
  }
})();
