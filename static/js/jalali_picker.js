/* =========================================================
   Health Companion — date & time picker (Jalali / Gregorian)
   Persian mode: Jalali calendar with Persian labels and digits.
   English mode: Gregorian calendar with English labels.
   Both modes support selecting date + time in the same popup.
   Fully offline — no CDN and no external dependency.
   ========================================================= */
(function () {
    'use strict';

    /* ---------- تبدیل جلالی ↔ میلادی (الگوریتم استاندارد، آفلاین) ---------- */
    var BREAKS = [-61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210,
        1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178];

    function div(a, b) { return ~~(a / b); }
    function mod(a, b) { return a - ~~(a / b) * b; }

    function jalCal(jy, withoutLeap) {
        var bl = BREAKS.length, gy = jy + 621, leapJ = -14, jp = BREAKS[0],
            jm, jump = 0, leap, leapG, march, n, i;
        if (jy < jp || jy >= BREAKS[bl - 1]) throw new Error('سال شمسی نامعتبر: ' + jy);
        for (i = 1; i < bl; i += 1) {
            jm = BREAKS[i];
            jump = jm - jp;
            if (jy < jm) break;
            leapJ = leapJ + div(jump, 33) * 8 + div(mod(jump, 33), 4);
            jp = jm;
        }
        n = jy - jp;
        leapJ = leapJ + div(n, 33) * 8 + div(mod(n, 33) + 3, 4);
        if (mod(jump, 33) === 4 && jump - n === 4) leapJ += 1;
        leapG = div(gy, 4) - div((div(gy, 100) + 1) * 3, 4) - 150;
        march = 20 + leapJ - leapG;
        if (!withoutLeap) {
            if (jump - n < 6) n = n - jump + div(jump + 4, 33) * 33;
            leap = mod(mod(n + 1, 33) - 1, 4);
            if (leap === -1) leap = 4;
        }
        return { leap: leap, gy: gy, march: march };
    }

    function g2d(gy, gm, gd) {
        var d = div((gy + div(gm - 8, 6) + 100100) * 1461, 4)
            + div(153 * mod(gm + 9, 12) + 2, 5) + gd - 34840408;
        return d - div(div(gy + 100100 + div(gm - 8, 6), 100) * 3, 4) + 752;
    }

    function d2g(jdn) {
        var j = 4 * jdn + 139361631;
        j = j + div(div(4 * jdn + 183187720, 146097) * 3, 4) * 4 - 3908;
        var i = div(mod(j, 1461), 4) * 5 + 308;
        return {
            gd: div(mod(i, 153), 5) + 1,
            gm: mod(div(i, 153), 12) + 1,
            gy: div(j, 1461) - 100100 + div(8 - (mod(div(i, 153), 12) + 1), 6),
        };
    }

    function j2d(jy, jm, jd) {
        var r = jalCal(jy, true);
        return g2d(r.gy, 3, r.march) + (jm - 1) * 31 - div(jm, 7) * (jm - 7) + jd - 1;
    }

    function d2j(jdn) {
        var g = d2g(jdn), jy = g.gy - 621, r = jalCal(jy, false),
            jdn1f = g2d(g.gy, 3, r.march), k = jdn - jdn1f, jm, jd;
        if (k >= 0) {
            if (k <= 185) {
                jm = 1 + div(k, 31);
                jd = mod(k, 31) + 1;
                return { jy: jy, jm: jm, jd: jd };
            }
            k -= 186;
        } else {
            jy -= 1;
            k += 179;
            if (r.leap === 1) k += 1;
        }
        jm = 7 + div(k, 30);
        jd = mod(k, 30) + 1;
        return { jy: jy, jm: jm, jd: jd };
    }

    function toJalaali(gy, gm, gd) { return d2j(g2d(gy, gm, gd)); }
    function toGregorian(jy, jm, jd) { return d2g(j2d(jy, jm, jd)); }
    function isLeapJalali(jy) { return jalCal(jy, false).leap === 0; }

    /* ---------- نمایش فارسی ---------- */
    var FA_MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
        'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند'];
    var FA_WEEKDAYS = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه'];
    var EN_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
        'July', 'August', 'September', 'October', 'November', 'December'];
    var EN_WEEKDAYS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

    function faDigits(s) {
        return String(s).replace(/[0-9]/g, function (d) {
            return '۰۱۲۳۴۵۶۷۸۹'[+d];
        });
    }
    function latinDigits(s) {
        return String(s).replace(/[۰-۹]/g, function (d) {
            return String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d));
        }).replace(/[٠-٩]/g, function (d) {
            return String('٠١٢٣٤٥٦٧٨٩'.indexOf(d));
        });
    }

    /* شنبه = ستون اول تقویم */
    function weekdayIndexSatFirst(gy, gm, gd) {
        return (new Date(gy, gm - 1, gd).getDay() + 1) % 7; /* Sat(6)+1=0 */
    }
    function daysInJalaliMonth(jy, jm) {
        if (jm <= 6) return 31;
        if (jm <= 11) return 30;
        return isLeapJalali(jy) ? 30 : 29;
    }

    /* ---------- پارس ورودی تایپی کاربر («۱۴۰۴/۰۸/۱۹ ۱۴:۳۵») ---------- */
    function parseTypedJalali(text, dateOnly) {
        text = latinDigits(text).trim();
        var m = text.match(/^(\d{3,4})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{1,2})/);
        if (!m) return null;
        var jy = +m[1], jm = +m[2], jd = +m[3];
        if (jm < 1 || jm > 12 || jd < 1 || jd > daysInJalaliMonth(jy, jm)) return null;
        var out = { jy: jy, jm: jm, jd: jd, hour: 0, minute: 0 };
        if (!dateOnly) {
            var t = text.match(/(?:T|\s)(\d{1,2}):(\d{1,2})/);
            if (t) {
                var h = +t[1], mi = +t[2];
                if (h > 23 || mi > 59) return null;
                out.hour = h; out.minute = mi;
            }
        }
        return out;
    }

    function formatJalali(p) {
        var base = faDigits(p.jy) + '/' + faDigits(('0' + p.jm).slice(-2)) + '/' + faDigits(('0' + p.jd).slice(-2));
        if (!p.hasTime) return base;
        return base + ' ' + faDigits(('0' + p.hour).slice(-2)) + ':' + faDigits(('0' + p.minute).slice(-2));
    }

    /* ---------- پارس/نمایش میلادی برای حالت انگلیسی ---------- */
    function parseTypedGregorian(text, dateOnly) {
        text = latinDigits(text).trim();
        var m = text.match(/^(\d{4})\s*[-\/.]\s*(\d{1,2})\s*[-\/.]\s*(\d{1,2})/);
        if (!m) return null;
        var gy = +m[1], gm = +m[2], gd = +m[3];
        if (gm < 1 || gm > 12 || gd < 1 || gd > new Date(gy, gm, 0).getDate()) return null;
        var out = { gy: gy, gm: gm, gd: gd, hour: 0, minute: 0 };
        if (!dateOnly) {
            var t = text.match(/(?:T|\s)(\d{1,2}):(\d{1,2})/);
            if (t) {
                var h = +t[1], mi = +t[2];
                if (h > 23 || mi > 59) return null;
                out.hour = h; out.minute = mi;
            }
        }
        return out;
    }

    function formatGregorian(p) {
        var base = p.gy + '-' + ('0' + p.gm).slice(-2) + '-' + ('0' + p.gd).slice(-2);
        if (!p.hasTime) return base;
        return base + ' ' + ('0' + p.hour).slice(-2) + ':' + ('0' + p.minute).slice(-2);
    }

    function daysInGregorianMonth(gy, gm) {
        return new Date(gy, gm, 0).getDate();
    }

    /* ---------- ویجت تقویم ---------- */
    var openPicker = null;

    function Picker(input) {
        this.input = input;
        this.dateOnly = input.getAttribute('data-date-only') === '1';
        this.mode = input.getAttribute('data-picker-mode') === 'gregorian' ? 'gregorian' : 'jalali';
        this.el = null;
        this.viewJy = 0; this.viewJm = 0;
        this.viewGy = 0; this.viewGm = 0;
        this.hour = 0; this.minute = 0;
        this.hasTime = !this.dateOnly;

        var now = new Date();
        this.nowG = { gy: now.getFullYear(), gm: now.getMonth() + 1, gd: now.getDate() };
        var todayJ = toJalaali(now.getFullYear(), now.getMonth() + 1, now.getDate());
        this.nowJ = todayJ;

        if (this.mode === 'gregorian') {
            var typedG = parseTypedGregorian(input.value, this.dateOnly);
            if (typedG) {
                this.viewGy = typedG.gy; this.viewGm = typedG.gm;
                this.gy = typedG.gy; this.gm = typedG.gm; this.gd = typedG.gd;
                this.hour = typedG.hour; this.minute = typedG.minute;
            } else {
                this.viewGy = this.nowG.gy; this.viewGm = this.nowG.gm;
                if (!this.dateOnly) {
                    this.hour = now.getHours(); this.minute = now.getMinutes();
                }
            }
        } else {
            this.viewJy = todayJ.jy; this.viewJm = todayJ.jm;
            var typed = parseTypedJalali(input.value, this.dateOnly);
            if (typed) {
                this.viewJy = typed.jy; this.viewJm = typed.jm;
                this.jy = typed.jy; this.jm = typed.jm; this.jd = typed.jd;
                this.hour = typed.hour; this.minute = typed.minute;
            } else if (!this.dateOnly) {
                this.hour = now.getHours(); this.minute = now.getMinutes();
            }
        }
    }

    Picker.prototype.open = function () {
        var self = this;
        if (openPicker && openPicker !== this) openPicker.close();
        openPicker = this;
        if (!this.el) {
            this.el = document.createElement('div');
            this.el.className = 'jpicker';
            this.el.dir = this.mode === 'gregorian' ? 'ltr' : 'rtl';
            document.body.appendChild(this.el);
            this.el.addEventListener('click', function (e) { e.stopPropagation(); });
            this.buildStatic();
        }
        this.el.style.display = 'block';
        this.render();
        this.position();
    };

    Picker.prototype.close = function () {
        if (this.el) { this.el.style.display = 'none'; }
        if (openPicker === this) openPicker = null;
    };

    Picker.prototype.position = function () {
        if (!this.el) return;
        var r = this.input.getBoundingClientRect(),
            scrollY = window.scrollY || document.documentElement.scrollTop,
            scrollX = window.scrollX || document.documentElement.scrollLeft;
        this.el.style.top = (r.bottom + scrollY + 4) + 'px';
        /* در RTL ورودی معمولاً سمت راست است؛ تقویم هم از همان لبه رشد می‌کند */
        var left;
        if (getComputedStyle(this.el).direction === 'rtl') {
            left = r.right + scrollX - this.el.offsetWidth;
        } else {
            left = r.left + scrollX;
        }
        left = Math.max(8, left);
        /* اگر پایین جا نبود، بالای input باز شود */
        var docH = document.documentElement.clientHeight + scrollY;
        if (scrollY + r.bottom + this.el.offsetHeight + 8 > docH && r.top > this.el.offsetHeight) {
            this.el.style.top = (r.top + scrollY - this.el.offsetHeight - 4) + 'px';
        }
        this.el.style.left = left + 'px';
    };

    Picker.prototype.buildStatic = function () {
        var self = this, el = this.el, html = '';
        var isGreg = this.mode === 'gregorian';
        var labels = isGreg
            ? { prev: 'Previous month', next: 'Next month', today: 'Today', clear: 'Clear', hour: 'Hour', minute: 'Minute' }
            : { prev: 'ماه قبل', next: 'ماه بعد', today: 'امروز', clear: 'پاک‌کردن', hour: 'ساعت', minute: 'دقیقه' };
        var weekdays = isGreg ? EN_WEEKDAYS : FA_WEEKDAYS.map(function (w) { return w.substring(0, 1); });
        html += '<div class="jpicker-head">'
            + '<button type="button" class="jp-btn jp-prev" title="' + labels.prev + '">‹</button>'
            + '<div class="jpicker-title"><span class="jp-month"></span> <span class="jp-year"></span></div>'
            + '<button type="button" class="jp-btn jp-next" title="' + labels.next + '">›</button>'
            + '</div>';
        html += '<div class="jpicker-grid"><div class="jpicker-week">';
        weekdays.forEach(function (w) { html += '<span class="jp-wd">' + w + '</span>'; });
        html += '</div><div class="jp-days"></div></div>';
        html += '<div class="jp-time jp-row">'
            + '<button type="button" class="jp-btn jp-hour-1">−</button>'
            + '<input type="text" class="jp-h" inputmode="numeric" maxlength="2" aria-label="' + labels.hour + '">'
            + '<button type="button" class="jp-btn jp-hour+1">＋</button>'
            + '<span class="jp-colon">:</span>'
            + '<button type="button" class="jp-btn jp-min-1">−</button>'
            + '<input type="text" class="jp-m" inputmode="numeric" maxlength="2" aria-label="' + labels.minute + '">'
            + '<button type="button" class="jp-btn jp-min+1">＋</button>'
            + '</div>';
        html += '<div class="jpicker-foot">'
            + '<button type="button" class="jp-btn jp-now">' + labels.today + '</button>'
            + '<button type="button" class="jp-btn jp-clear">' + labels.clear + '</button>'
            + '</div>';
        el.innerHTML = html;

        el.querySelector('.jp-prev').addEventListener('click', function () { self.shiftMonth(-1); });
        el.querySelector('.jp-next').addEventListener('click', function () { self.shiftMonth(1); });
        el.querySelector('.jp-year').addEventListener('click', function () { self.shiftMonth(-12); });
        el.querySelector('.jp-year').addEventListener('dblclick', function () { self.shiftMonth(12); });
        el.querySelector('.jp-month').addEventListener('click', function () { self.shiftMonth(12); });
        el.querySelector('.jp-now').addEventListener('click', function () { self.pickNow(); });
        el.querySelector('.jp-clear').addEventListener('click', function () { self.clear(); });

        /* بخش زمان — برای فیلدهای تاریخ‌وساعت همیشه کنار تقویم است */
        var timeRow = el.querySelector('.jp-time');
        if (self.dateOnly) timeRow.style.display = 'none';
        var hInput = el.querySelector('.jp-h'), mInput = el.querySelector('.jp-m');
        function two(v) { return ('0' + v).slice(-2); }
        function display(v) { return self.mode === 'gregorian' ? two(v) : faDigits(two(v)); }
        hInput.value = display(self.hour); mInput.value = display(self.minute);
        hInput.addEventListener('input', function () {
            var v = parseInt(latinDigits(hInput.value) || '0', 10);
            if (!isNaN(v)) { self.hour = Math.min(23, Math.max(0, v)); self.apply(true); }
        });
        mInput.addEventListener('input', function () {
            var v = parseInt(latinDigits(mInput.value) || '0', 10);
            if (!isNaN(v)) { self.minute = Math.min(59, Math.max(0, v)); self.apply(true); }
        });
        var btns = el.querySelectorAll('.jp-btn');
        Array.prototype.forEach.call(btns, function (b) {
            if (b.classList.contains('jp-hour-1')) b.addEventListener('click', function () { self.setHour(self.hour - 1); });
            if (b.classList.contains('jp-hour+1')) b.addEventListener('click', function () { self.setHour(self.hour + 1); });
            if (b.classList.contains('jp-min-1')) b.addEventListener('click', function () { self.setMinute(self.minute - 1); });
            if (b.classList.contains('jp-min+1')) b.addEventListener('click', function () { self.setMinute(self.minute + 1); });
        });
        /* کلیک روی روزها */
        el.querySelector('.jp-days').addEventListener('click', function (e) {
            var td = e.target.closest('.jp-day');
            if (!td || td.classList.contains('jp-muted')) return;
            self.pick(+td.getAttribute('data-jd'));
        });
    };

    Picker.prototype.setHour = function (h) { this.hour = (h + 24) % 24; this.hasTime = true; this.render(); this.apply(true); };
    Picker.prototype.setMinute = function (m) {
        this.minute = (m + 60) % 60; this.hasTime = true; this.render(); this.apply(true);
    };

    Picker.prototype.shiftMonth = function (delta) {
        if (this.mode === 'gregorian') {
            var gy = this.viewGy, gm = this.viewGm + delta;
            if (gm < 1) { gm += 12; gy -= 1; }
            if (gm > 12) { gm -= 12; gy += 1; }
            this.viewGy = gy; this.viewGm = gm;
        } else {
            var jy = this.viewJy, jm = this.viewJm + delta;
            if (jm < 1) { jm += 12; jy -= 1; }
            if (jm > 12) { jm -= 12; jy += 1; }
            this.viewJy = jy; this.viewJm = jm;
        }
        this.render();
    };

    Picker.prototype.pick = function (day) {
        if (this.mode === 'gregorian') {
            this.gy = this.viewGy; this.gm = this.viewGm; this.gd = day;
        } else {
            this.jy = this.viewJy; this.jm = this.viewJm; this.jd = day;
        }
        if (!this.dateOnly) this.hasTime = true;
        this.render();
        this.apply(false);
        this.close();
        this.input.dispatchEvent(new Event('change', { bubbles: true }));
    };

    Picker.prototype.pickNow = function () {
        var now = new Date();
        if (this.mode === 'gregorian') {
            this.gy = now.getFullYear(); this.gm = now.getMonth() + 1; this.gd = now.getDate();
            this.viewGy = this.gy; this.viewGm = this.gm;
        } else {
            var j = toJalaali(now.getFullYear(), now.getMonth() + 1, now.getDate());
            this.jy = j.jy; this.jm = j.jm; this.jd = j.jd;
            this.viewJy = j.jy; this.viewJm = j.jm;
        }
        if (!this.dateOnly) {
            this.hour = now.getHours(); this.minute = now.getMinutes(); this.hasTime = true;
        }
        this.apply(false);
        this.close();
        this.input.dispatchEvent(new Event('change', { bubbles: true }));
    };

    Picker.prototype.clear = function () { this.input.value = ''; this.close(); };

    /* نوشتن مقدار در input — قالب دقیقاً همان قالبِ پارس سمت سرور */
    Picker.prototype.apply = function (keepOpen) {
        if (this.mode === 'gregorian') {
            if (!this.gd) return; /* بدون انتخاب روز، فقط ساعت را ننویس */
            this.input.value = formatGregorian({
                gy: this.gy, gm: this.gm, gd: this.gd,
                hour: this.hour, minute: this.minute, hasTime: this.hasTime,
            });
        } else {
            if (!this.jd) return;
            this.input.value = formatJalali({
                jy: this.jy, jm: this.jm, jd: this.jd,
                hour: this.hour, minute: this.minute, hasTime: this.hasTime,
            });
        }
        this.input.dispatchEvent(new Event('input', { bubbles: true }));
    };

    Picker.prototype.render = function () {
        var el = this.el;
        var days = el.querySelector('.jp-days');
        var html = '';
        if (this.mode === 'gregorian') {
            el.querySelector('.jp-month').textContent = EN_MONTHS[this.viewGm - 1];
            el.querySelector('.jp-year').textContent = this.viewGy;
            var lead = new Date(this.viewGy, this.viewGm - 1, 1).getDay(); /* Sunday first */
            var total = daysInGregorianMonth(this.viewGy, this.viewGm);
            for (var i = 0; i < lead; i++) html += '<span class="jp-day jp-muted">·</span>';
            for (var gd = 1; gd <= total; gd++) {
                var isTodayG = (this.nowG.gy === this.viewGy && this.nowG.gm === this.viewGm && this.nowG.gd === gd);
                var isSelG = (this.gd === gd && this.gm === this.viewGm && this.gy === this.viewGy);
                html += '<button type="button" class="jp-day'
                    + (isTodayG ? ' jp-today' : '')
                    + (isSelG ? ' jp-sel' : '')
                    + '" data-jd="' + gd + '">' + gd + '</button>';
            }
            days.innerHTML = html;
        } else {
            el.querySelector('.jp-month').textContent = FA_MONTHS[this.viewJm - 1];
            el.querySelector('.jp-year').textContent = faDigits(this.viewJy);
            var first = toGregorian(this.viewJy, this.viewJm, 1);
            var leadJ = weekdayIndexSatFirst(first.gy, first.gm, first.gd);
            var totalJ = daysInJalaliMonth(this.viewJy, this.viewJm);
            for (var j = 0; j < leadJ; j++) html += '<span class="jp-day jp-muted">·</span>';
            for (var d = 1; d <= totalJ; d++) {
                var g = toGregorian(this.viewJy, this.viewJm, d);
                var isToday = (this.nowJ.jy === this.viewJy && this.nowJ.jm === this.viewJm && this.nowJ.jd === d);
                var isSel = (this.jd === d && this.jm === this.viewJm && this.jy === this.viewJy);
                var isFri = weekdayIndexSatFirst(g.gy, g.gm, g.gd) === 6;
                html += '<button type="button" class="jp-day'
                    + (isToday ? ' jp-today' : '')
                    + (isSel ? ' jp-sel' : '')
                    + (isFri ? ' jp-fri' : '')
                    + '" data-jd="' + d + '">' + faDigits(d) + '</button>';
            }
            days.innerHTML = html;
        }

        /* نمایش/به‌روزرسانی بخش ساعت */
        var timeRow = el.querySelector('.jp-time');
        if (!this.dateOnly) timeRow.style.display = '';
        var hInput = el.querySelector('.jp-h'), mInput = el.querySelector('.jp-m');
        function two(v) { return ('0' + v).slice(-2); }
        var self = this;
        if (document.activeElement !== hInput) hInput.value = (self.mode === 'gregorian' ? two(self.hour) : faDigits(two(self.hour)));
        if (document.activeElement !== mInput) mInput.value = (self.mode === 'gregorian' ? two(self.minute) : faDigits(two(self.minute)));
    };

    /* ---------- اتصال به inputها ---------- */
    function syncFromInput(p, input) {
        if (p.mode === 'gregorian') {
            var typedG = parseTypedGregorian(input.value, p.dateOnly);
            if (!typedG) return false;
            p.viewGy = typedG.gy; p.viewGm = typedG.gm;
            p.gy = typedG.gy; p.gm = typedG.gm; p.gd = typedG.gd;
            p.hour = typedG.hour; p.minute = typedG.minute;
            p.hasTime = !p.dateOnly;
            return true;
        }
        var typed = parseTypedJalali(input.value, p.dateOnly);
        if (!typed) return false;
        p.viewJy = typed.jy; p.viewJm = typed.jm;
        p.jy = typed.jy; p.jm = typed.jm; p.jd = typed.jd;
        p.hour = typed.hour; p.minute = typed.minute;
        p.hasTime = !p.dateOnly;
        return true;
    }

    function attach(input) {
        if (input._jalaliPicker) return;
        input._jalaliPicker = new Picker(input);
        var p = input._jalaliPicker;
        input.setAttribute('data-has-date-picker', '1');
        input.addEventListener('focus', function () { p.open(); });
        input.addEventListener('click', function (e) {
            e.stopPropagation(); /* بسته‌نشدن تقویم با کلیک روی خود input */
            if (syncFromInput(p, input)) p.render(); /* تقویم هم‌گام با مقدار تایپی */
        });
        input.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') { p.close(); }
        });
        /* همگام‌سازی تقویم با تایپ دستی */
        input.addEventListener('input', function () {
            if (openPicker === p && syncFromInput(p, input)) p.render();
        });
        /* هم‌ترازی دوباره هنگام اسکرول */
        window.addEventListener('scroll', function () { if (openPicker === p) p.position(); }, true);
        window.addEventListener('resize', function () { if (openPicker === p) p.position(); });
    }

    window.JalaliPicker = {
        init: function (root) {
            var scope = root || document;
            var inputs = scope.querySelectorAll('input.jalali-input, input.gregorian-input, input[data-picker-mode]');
            Array.prototype.forEach.call(inputs, function (el) { if (!el._jalaliPicker) attach(el); });
        },
        close: function () { if (openPicker) openPicker.close(); },
        /* ابزار تبدیل برای استفاده در جاهای دیگر */
        toJalaali: toJalaali, toGregorian: toGregorian, isLeapJalali: isLeapJalali,
    };

    document.addEventListener('DOMContentLoaded', function () { window.JalaliPicker.init(document); });
    /* تقویم با کلیک بیرون از آن بسته می‌شود (کلیک روی خود input با stopPropagation محافظت شده است) */
    document.addEventListener('click', function () { if (openPicker) openPicker.close(); });
    if (window.htmx) {
        document.addEventListener('htmx:afterSwap', function (e) {
            window.JalaliPicker.init(e.target || document);
        });
        document.addEventListener('htmx:oobAfterSwap', function (e) {
            window.JalaliPicker.init(e.target || document);
        });
    }
})();
