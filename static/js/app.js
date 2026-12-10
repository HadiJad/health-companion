/* =========================================================
   Health Companion — اسکریپت سراسری (کاملاً آفلاین، بدون CDN)
   ========================================================= */

/** فرمت عدد با ارقام زبان فعال (فارسی یا لاتین) — بدون اینترنت */
function faNumber(value, fractionDigits) {
    var isFa = (document.documentElement.lang || 'fa').toLowerCase().indexOf('fa') === 0;
    try {
        return new Intl.NumberFormat(isFa ? 'fa-IR' : 'en-US', {
            maximumFractionDigits: fractionDigits === undefined ? 1 : fractionDigits,
        }).format(value);
    } catch (err) {
        return String(value);
    }
}
window.faNumber = faNumber;

document.addEventListener('DOMContentLoaded', function () {
    var isFa = (document.documentElement.lang || 'fa').toLowerCase().indexOf('fa') === 0;
    // ۱) فیلدهای تاریخ شمسی: اگر خالی بودند، مقدار ابتدای امیدوار برای تایپ سریع
    //    (مقدار صفر پیش‌فرض از سمت سرور می‌آید؛ این فقط آخرین تلاش پشتیبان است)
    document.querySelectorAll('input.jalali-input').forEach(function (el) {
        if (!el.value && el.placeholder) {
            // مقدار دقیق «اکنون شمسی» از data-initial که سمت سرور ست می‌شود
            var initial = el.getAttribute('data-initial');
            if (initial) el.value = initial;
        }
        // نشانگر مکث نزولی: تبدیل ارقام فارسی تایپ‌شده خودکار نیست لازم؛ پارس سمت سرور پذیرا است.
        el.dir = 'ltr';
    });

    // ۲) ثبت Service Worker برای تجربه آفلاین (PWA)
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js').catch(function () { /* بی‌خطر */ });
    }

    // ۳) تنظیمات سراسری Chart.js با فونت و جهت زبان
    if (window.Chart) {
        Chart.defaults.font.family = "'Vazirmatn', Tahoma, sans-serif";
        Chart.defaults.color = '#475569';
        Chart.defaults.font.size = 12;
        Chart.defaults.plugins.legend.rtl = isFa;
        Chart.defaults.plugins.legend.textDirection = isFa ? 'rtl' : 'ltr';
        Chart.defaults.plugins.tooltip.rtl = isFa;
        Chart.defaults.plugins.tooltip.textDirection = isFa ? 'rtl' : 'ltr';
        Chart.defaults.plugins.legend.position = 'bottom';
    }
});

/** افزودن ردیف جدید به فرم‌ست (برای مواد غذایی غذا) */
window.addFormRow = function (templateId, containerId, prefix) {
    var template = document.getElementById(templateId);
    var container = document.getElementById(containerId);
    var totalField = document.getElementById('id_' + prefix + '-TOTAL_FORMS');
    if (!template || !container || !totalField) return;
    var index = parseInt(totalField.value, 10);
    var wrap = document.createElement('div');
    wrap.innerHTML = template.innerHTML.replace(/__prefix__/g, index);
    container.appendChild(wrap.firstElementChild);
    totalField.value = index + 1;
};

/** حذف ردیف پویای فرم‌ست */
window.removeFormRow = function (button) {
    var row = button.closest('.dynamic-row');
    if (!row) return;
    var delInput = row.querySelector('input[name$="DELETE"]');
    if (delInput) {
        // ردیف ذخیره‌شده: با تیک چک‌باکس حذف پنهان می‌شود
        delInput.checked = true;
        row.classList.add('d-none');
    } else {
        // ردیف تازه: فقط از DOM حذف می‌شود
        row.remove();
    }
};
