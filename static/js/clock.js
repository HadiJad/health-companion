/* =========================================================
   Health Companion — ساعت و تاریخ زندهٔ سربرگ
   کاملاً سمت کلاینت و آفلاین (Intl مرورگر)؛ بدون CDN.
   - فارسی: تقویم شمسی (جلالی) و ارقام فارسی
   - انگلیسی: تقویم میلادی و ارقام لاتین
   ========================================================= */
(function () {
    'use strict';

    var lang = (document.documentElement.lang || 'fa').toLowerCase();
    var isFa = lang.indexOf('fa') === 0;
    var timeEl = document.getElementById('live-clock-time');
    var dateEl = document.getElementById('live-clock-date');

    if (!timeEl && !dateEl) return;

    function formatters() {
        if (isFa) {
            return {
                time: new Intl.DateTimeFormat('fa-IR', {
                    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
                }),
                date: new Intl.DateTimeFormat('fa-IR', {
                    calendar: 'persian', weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
                }),
            };
        }
        return {
            time: new Intl.DateTimeFormat('en-GB', {
                hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
            }),
            date: new Intl.DateTimeFormat('en-GB', {
                weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
            }),
        };
    }

    var fmt;
    try {
        fmt = formatters();
    } catch (err) {
        fmt = null;
    }

    function fallback(now) {
        var pad = function (n) { return (n < 10 ? '0' : '') + n; };
        return {
            time: pad(now.getHours()) + ':' + pad(now.getMinutes()) + ':' + pad(now.getSeconds()),
            date: now.toLocaleDateString(isFa ? 'fa-IR' : 'en-GB'),
        };
    }

    function update() {
        var now = new Date();
        var values = fmt ? { time: fmt.time.format(now), date: fmt.date.format(now) } : fallback(now);
        if (timeEl) timeEl.textContent = values.time;
        if (dateEl) dateEl.textContent = values.date;
    }

    update();
    setInterval(update, 1000);
})();
