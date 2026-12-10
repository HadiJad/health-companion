/* =========================================================
   Health Companion — تغییر حالت روشن/تیره
   ذخیره در localStorage("theme")؛ پیش‌فرض: prefers-color-scheme
   ========================================================= */
(function () {
    'use strict';

    var docEl = document.documentElement;

    function currentTheme() {
        return docEl.dataset.theme === 'dark' ? 'dark' : 'light';
    }

    function apply(theme) {
        // data-theme برای تم اختصاصی پروژه، data-bs-theme برای حالت تیره بوت‌استرپ ۵.۳
        docEl.dataset.theme = theme;
        docEl.dataset.bsTheme = theme;
        var meta = document.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', theme === 'dark' ? '#0b1220' : '#0d9488');
        document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
            btn.textContent = theme === 'dark' ? '☀️' : '🌙';
            btn.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
        });
    }

    function toggle() {
        var next = currentTheme() === 'dark' ? 'light' : 'dark';
        try { localStorage.setItem('theme', next); } catch (e) { /* حالت خصوصی مرورگر */ }
        apply(next);
    }

    document.addEventListener('DOMContentLoaded', function () {
        apply(currentTheme());
        document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
            btn.addEventListener('click', toggle);
        });
    });

    // همگام شدن بین تب‌های باز
    window.addEventListener('storage', function (e) {
        if (e.key === 'theme' && e.newValue) apply(e.newValue);
    });
})();
