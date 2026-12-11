/* =========================================================
   Health Companion — date & time picker (HandyControl style)
   ---------------------------------------------------------
   • Persian mode: Jalali calendar, Persian labels and digits.
   • English mode: Gregorian calendar, English labels.
   • The popup combines a month calendar with a clock dial so
     the user can pick the date and the time in one place.
   • All colours come from the project CSS variables, so the
     widget follows the light/dark theme automatically.
   • Fully offline — no CDN and no external dependency.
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

    /* ---------- نمایش فارسی/انگلیسی ---------- */
    var FA_MONTHS = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
        'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند'];
    var FA_WEEKDAYS = ['ش', 'ی', 'د', 'س', 'چ', 'پ', 'ج'];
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
    function pad2(n) { return ('0' + n).slice(-2); }

    /* شنبه = ستون اول تقویم */
    function weekdayIndexSatFirst(gy, gm, gd) {
        return (new Date(gy, gm - 1, gd).getDay() + 1) % 7; /* Sat(6)+1=0 */
    }
    function daysInJalaliMonth(jy, jm) {
        if (jm <= 6) return 31;
        if (jm <= 11) return 30;
        return isLeapJalali(jy) ? 30 : 29;
    }
    function daysInGregorianMonth(gy, gm) {
        return new Date(gy, gm, 0).getDate();
    }

    /* موقعیت یک عدد روی صفحهٔ ساعت (درصد نسبت به قطر) */
    function anglePos(angle, radiusPct) {
        var rad = angle * Math.PI / 180;
        return {
            x: 50 + radiusPct * Math.sin(rad),
            y: 50 - radiusPct * Math.cos(rad),
        };
    }

    /* ---------- پارس ورودی تایپی کاربر ---------- */
    function parseTypedJalali(text, dateOnly) {
        text = latinDigits(text || '').trim();
        var m = text.match(/^(\d{3,4})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{1,2})/);
        if (!m) return null;
        var jy = +m[1], jm = +m[2], jd = +m[3];
        /* محدودهٔ پشتیبانی‌شدهٔ الگوریتم جلالی (جلوگیری از خطای محاسبه) */
        if (jy < 1 || jy > 3177) return null;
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
        var base = faDigits(p.jy) + '/' + faDigits(pad2(p.jm)) + '/' + faDigits(pad2(p.jd));
        if (!p.hasTime) return base;
        return base + ' ' + faDigits(pad2(p.hour)) + ':' + faDigits(pad2(p.minute));
    }

    function parseTypedGregorian(text, dateOnly) {
        text = latinDigits(text || '').trim();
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
        var base = p.gy + '-' + pad2(p.gm) + '-' + pad2(p.gd);
        if (!p.hasTime) return base;
        return base + ' ' + pad2(p.hour) + ':' + pad2(p.minute);
    }

    /* ---------- ویجت تقویم + ساعت ---------- */
    var openPicker = null;

    function Picker(input) {
        this.input = input;
        this.dateOnly = input.getAttribute('data-date-only') === '1';
        this.mode = input.getAttribute('data-picker-mode') === 'gregorian' ? 'gregorian' : 'jalali';
        this.isGreg = this.mode === 'gregorian';
        this.el = null;
        this.viewMode = 'days';   /* days | months */
        this.clockMode = 'hour';  /* hour | minute */
        this.dirty = false;
        this._writing = false;
        this.hasDate = false;
        this.hour = 0;
        this.minute = 0;

        var now = new Date();
        this.nowG = { gy: now.getFullYear(), gm: now.getMonth() + 1, gd: now.getDate() };
        this.nowJ = toJalaali(this.nowG.gy, this.nowG.gm, this.nowG.gd);
        this.hour = now.getHours();
        this.minute = now.getMinutes();

        if (this.isGreg) {
            this.gy = 0; this.gm = 0; this.gd = 0;
            this.viewGy = this.nowG.gy; this.viewGm = this.nowG.gm;
            var g = parseTypedGregorian(input.value, this.dateOnly);
            if (g) {
                this.gy = g.gy; this.gm = g.gm; this.gd = g.gd;
                this.viewGy = g.gy; this.viewGm = g.gm;
                this.hour = g.hour; this.minute = g.minute;
                this.hasDate = true;
            }
        } else {
            this.jy = 0; this.jm = 0; this.jd = 0;
            this.viewJy = this.nowJ.jy; this.viewJm = this.nowJ.jm;
            var j = parseTypedJalali(input.value, this.dateOnly);
            if (j) {
                this.jy = j.jy; this.jm = j.jm; this.jd = j.jd;
                this.viewJy = j.jy; this.viewJm = j.jm;
                this.hour = j.hour; this.minute = j.minute;
                this.hasDate = true;
            }
        }
    }

    /* مقدار عددی با ارقام زبان فعال */
    Picker.prototype.fmt = function (value) {
        return this.isGreg ? String(value) : faDigits(value);
    };

    Picker.prototype.labels = function () {
        if (this.isGreg) {
            return {
                prev: 'Previous month', next: 'Next month',
                chooseMonth: 'Choose month', today: 'Today',
                now: this.dateOnly ? 'Today' : 'Now',
                clear: 'Clear', done: 'Done', time: 'Time',
                hour: 'Hour', minute: 'Minute', clock: 'Clock',
                increaseHour: 'Increase hour', decreaseHour: 'Decrease hour',
                increaseMinute: 'Increase minute', decreaseMinute: 'Decrease minute',
            };
        }
        return {
            prev: 'ماه قبل', next: 'ماه بعد',
            chooseMonth: 'انتخاب ماه', today: 'امروز',
            now: this.dateOnly ? 'امروز' : 'اکنون',
            clear: 'پاک‌کردن', done: 'تأیید', time: 'زمان',
            hour: 'ساعت', minute: 'دقیقه', clock: 'ساعت',
            increaseHour: 'افزودن ساعت', decreaseHour: 'کاهش ساعت',
            increaseMinute: 'افزودن دقیقه', decreaseMinute: 'کاهش دقیقه',
        };
    };

    Picker.prototype.open = function () {
        if (openPicker && openPicker !== this) openPicker.close();
        openPicker = this;
        if (!this.el) this.build();
        /* اگر کاربر مقدار را دستی تایپ کرده باشد، تقویم را با آن هم‌گام کن */
        if (String(this.input.value || '').trim() === '') {
            this.hasDate = false;
            if (this.isGreg) { this.gy = 0; this.gm = 0; this.gd = 0; }
            else { this.jy = 0; this.jm = 0; this.jd = 0; }
        } else {
            syncFromInput(this, this.input);
        }
        this.el.style.display = 'block';
        this.render();
        this.position();
        if (this.input.setAttribute) this.input.setAttribute('aria-expanded', 'true');
    };

    Picker.prototype.close = function () {
        if (this.el) {
            if (this.el.contains(document.activeElement) && document.activeElement.blur) {
                document.activeElement.blur();
            }
            this.el.style.display = 'none';
        }
        if (openPicker === this) openPicker = null;
        if (this.input.setAttribute) this.input.setAttribute('aria-expanded', 'false');
        this.viewMode = 'days'; /* دفعهٔ بعد با تقویم روزها باز شود */
        if (this.dirty) {
            this.dirty = false;
            this.input.dispatchEvent(new Event('change', { bubbles: true }));
        }
    };

    Picker.prototype.position = function () {
        if (!this.el) return;
        var r = this.input.getBoundingClientRect();
        var scrollY = window.pageYOffset || document.documentElement.scrollTop || 0;
        var scrollX = window.pageXOffset || document.documentElement.scrollLeft || 0;
        var vw = window.innerWidth || document.documentElement.clientWidth;
        var vh = window.innerHeight || document.documentElement.clientHeight;
        var w = this.el.offsetWidth;
        var h = this.el.offsetHeight;

        var top = r.bottom + scrollY + 6;
        if (r.bottom + h + 12 > vh && r.top > h + 12) {
            top = r.top + scrollY - h - 6;
        }
        /* هرگز از کادر دید خارج نشود (در موبایل پنجره بلندتر است) */
        var maxTop = scrollY + vh - h - 8;
        if (top > maxTop) top = Math.max(scrollY + 8, maxTop);
        if (top < scrollY + 8) top = scrollY + 8;

        var left;
        if (this.el.dir === 'rtl') {
            left = r.right + scrollX - w;
        } else {
            left = r.left + scrollX;
        }
        var minLeft = scrollX + 8;
        var maxLeft = scrollX + vw - w - 8;
        if (left < minLeft) left = minLeft;
        if (left > maxLeft) left = maxLeft;

        this.el.style.top = Math.round(top) + 'px';
        this.el.style.left = Math.round(left) + 'px';
    };

    Picker.prototype.build = function () {
        var self = this;
        var L = this.labels();
        var el = document.createElement('div');
        el.className = 'hcdtp';
        el.dir = this.isGreg ? 'ltr' : 'rtl';
        el.setAttribute('role', 'dialog');
        el.setAttribute('aria-label', this.isGreg ? 'Choose date and time' : 'انتخاب تاریخ و زمان');

        var prevPath = this.isGreg ? 'M15 18l-6-6 6-6' : 'M9 18l6-6-6-6';
        var nextPath = this.isGreg ? 'M9 18l6-6-6-6' : 'M15 18l-6-6 6-6';
        var chevron = function (path) {
            return '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" '
                + 'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
                + 'stroke-linejoin="round" aria-hidden="true"><path d="' + path + '"/></svg>';
        };

        var timeHtml = '';
        if (!this.dateOnly) {
            timeHtml = ''
                + '<div class="hcdtp-time">'
                +   '<div class="hcdtp-time-caption">' + L.time + '</div>'
                +   '<div class="hcdtp-digital">'
                +     '<div class="hcdtp-digitwrap">'
                +       '<button type="button" class="hcdtp-step hcdtp-h-up" aria-label="' + L.increaseHour + '">&#9650;</button>'
                +       '<input type="text" class="hcdtp-h" inputmode="numeric" maxlength="2" aria-label="' + L.hour + '">'
                +       '<button type="button" class="hcdtp-step hcdtp-h-down" aria-label="' + L.decreaseHour + '">&#9660;</button>'
                +     '</div>'
                +     '<span class="hcdtp-colon">:</span>'
                +     '<div class="hcdtp-digitwrap">'
                +       '<button type="button" class="hcdtp-step hcdtp-m-up" aria-label="' + L.increaseMinute + '">&#9650;</button>'
                +       '<input type="text" class="hcdtp-m" inputmode="numeric" maxlength="2" aria-label="' + L.minute + '">'
                +       '<button type="button" class="hcdtp-step hcdtp-m-down" aria-label="' + L.decreaseMinute + '">&#9660;</button>'
                +     '</div>'
                +   '</div>'
                +   '<div class="hcdtp-dial" tabindex="0" role="group" aria-label="' + L.clock + '">'
                +     '<div class="hcdtp-dial-nums"></div>'
                +     '<div class="hcdtp-hand"></div>'
                +     '<div class="hcdtp-dial-center"></div>'
                +   '</div>'
                +   '<div class="hcdtp-clock-modes">'
                +     '<button type="button" class="hcdtp-mode hcdtp-mode-hour">' + L.hour + '</button>'
                +     '<button type="button" class="hcdtp-mode hcdtp-mode-minute">' + L.minute + '</button>'
                +   '</div>'
                + '</div>';
        }

        el.innerHTML = ''
            + '<div class="hcdtp-head">'
            +   '<button type="button" class="hcdtp-nav hcdtp-prev" aria-label="' + L.prev + '" title="' + L.prev + '">' + chevron(prevPath) + '</button>'
            +   '<button type="button" class="hcdtp-title" aria-label="' + L.chooseMonth + '">'
            +     '<span class="hcdtp-month-label"></span>'
            +     '<span class="hcdtp-year-label"></span>'
            +   '</button>'
            +   '<button type="button" class="hcdtp-nav hcdtp-next" aria-label="' + L.next + '" title="' + L.next + '">' + chevron(nextPath) + '</button>'
            + '</div>'
            + '<div class="hcdtp-body">'
            +   '<div class="hcdtp-cal">'
            +     '<div class="hcdtp-week"></div>'
            +     '<div class="hcdtp-days"></div>'
            +     '<div class="hcdtp-months" hidden></div>'
            +   '</div>'
            +   timeHtml
            + '</div>'
            + '<div class="hcdtp-foot">'
            +   '<button type="button" class="hcdtp-btn hcdtp-clear">' + L.clear + '</button>'
            +   '<button type="button" class="hcdtp-btn hcdtp-now">' + L.now + '</button>'
            +   (this.dateOnly ? '' : '<button type="button" class="hcdtp-btn hcdtp-done">' + L.done + '</button>')
            + '</div>';

        document.body.appendChild(el);
        this.el = el;

        this.$month = el.querySelector('.hcdtp-month-label');
        this.$year = el.querySelector('.hcdtp-year-label');
        this.$week = el.querySelector('.hcdtp-week');
        this.$days = el.querySelector('.hcdtp-days');
        this.$months = el.querySelector('.hcdtp-months');
        this.$dial = el.querySelector('.hcdtp-dial');
        this.$nums = el.querySelector('.hcdtp-dial-nums');
        this.$hand = el.querySelector('.hcdtp-hand');
        this.$h = el.querySelector('.hcdtp-h');
        this.$m = el.querySelector('.hcdtp-m');
        this.$modeHour = el.querySelector('.hcdtp-mode-hour');
        this.$modeMinute = el.querySelector('.hcdtp-mode-minute');

        var weekdays = this.isGreg ? EN_WEEKDAYS : FA_WEEKDAYS;
        var whtml = '';
        for (var i = 0; i < weekdays.length; i++) {
            whtml += '<span class="hcdtp-wd">' + weekdays[i] + '</span>';
        }
        this.$week.innerHTML = whtml;

        el.addEventListener('click', function (e) { e.stopPropagation(); });
        el.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') { e.preventDefault(); self.close(); }
        });

        el.querySelector('.hcdtp-prev').addEventListener('click', function () { self.shift(-1); });
        el.querySelector('.hcdtp-next').addEventListener('click', function () { self.shift(1); });
        el.querySelector('.hcdtp-title').addEventListener('click', function () { self.toggleView(); });
        el.querySelector('.hcdtp-clear').addEventListener('click', function () { self.clear(); });
        el.querySelector('.hcdtp-now').addEventListener('click', function () { self.pickNow(); });
        var done = el.querySelector('.hcdtp-done');
        if (done) done.addEventListener('click', function () { self.close(); });

        this.$days.addEventListener('click', function (e) {
            var btn = e.target.closest('.hcdtp-day');
            if (!btn || btn.classList.contains('is-empty')) return;
            self.selectDay(+btn.getAttribute('data-day'));
        });
        this.$months.addEventListener('click', function (e) {
            var btn = e.target.closest('.hcdtp-month-btn');
            if (!btn) return;
            self.selectMonth(+btn.getAttribute('data-month'));
        });

        if (!this.dateOnly) this.bindTimeEvents();
    };

    Picker.prototype.bindTimeEvents = function () {
        var self = this;
        function clamp(n, min, max) { return Math.min(max, Math.max(min, n)); }

        function read(which, input) {
            var raw = latinDigits(input.value).replace(/[^0-9]/g, '');
            if (!raw) return;
            var v = parseInt(raw, 10);
            if (isNaN(v)) return;
            if (which === 'hour') self.hour = clamp(v, 0, 23);
            else self.minute = clamp(v, 0, 59);
            self.apply();
            self.renderDial();
        }

        this.$h.addEventListener('focus', function () { self.setClockMode('hour'); });
        this.$m.addEventListener('focus', function () { self.setClockMode('minute'); });
        this.$h.addEventListener('input', function () { read('hour', self.$h); });
        this.$m.addEventListener('input', function () { read('minute', self.$m); });
        this.$h.addEventListener('blur', function () { self.$h.value = self.fmt(pad2(self.hour)); self.apply(); });
        this.$m.addEventListener('blur', function () { self.$m.value = self.fmt(pad2(self.minute)); self.apply(); });
        this.$h.addEventListener('keydown', function (e) { self.timeKey(e, 'hour'); });
        this.$m.addEventListener('keydown', function (e) { self.timeKey(e, 'minute'); });
        this.$h.addEventListener('click', function (e) { e.stopPropagation(); });
        this.$m.addEventListener('click', function (e) { e.stopPropagation(); });

        this.el.querySelector('.hcdtp-h-up').addEventListener('click', function () { self.stepHour(1); });
        this.el.querySelector('.hcdtp-h-down').addEventListener('click', function () { self.stepHour(-1); });
        this.el.querySelector('.hcdtp-m-up').addEventListener('click', function () { self.stepMinute(1); });
        this.el.querySelector('.hcdtp-m-down').addEventListener('click', function () { self.stepMinute(-1); });

        this.$modeHour.addEventListener('click', function () { self.setClockMode('hour'); });
        this.$modeMinute.addEventListener('click', function () { self.setClockMode('minute'); });

        this.$dial.addEventListener('click', function (e) { self.dialClick(e); });
        this.$dial.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowUp' || e.key === 'ArrowRight') {
                e.preventDefault(); self.stepClock(1);
            } else if (e.key === 'ArrowDown' || e.key === 'ArrowLeft') {
                e.preventDefault(); self.stepClock(-1);
            }
        });
    };

    Picker.prototype.timeKey = function (e, which) {
        if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (which === 'hour') this.stepHour(1); else this.stepMinute(1);
        } else if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (which === 'hour') this.stepHour(-1); else this.stepMinute(-1);
        } else if (e.key === 'Enter') {
            e.preventDefault();
            if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
            this.close();
        } else if (e.key === 'Escape') {
            if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
            this.close();
        }
    };

    Picker.prototype.setClockMode = function (mode) {
        if (this.dateOnly) return;
        this.clockMode = mode === 'minute' ? 'minute' : 'hour';
        this.renderDial();
    };

    Picker.prototype.stepClock = function (delta) {
        if (this.clockMode === 'hour') this.stepHour(delta);
        else this.stepMinute(delta);
    };

    Picker.prototype.stepHour = function (delta) {
        this.hour = (this.hour + delta + 24) % 24;
        this.apply();
        this.updateTime();
        this.renderDial();
    };

    Picker.prototype.stepMinute = function (delta) {
        this.minute = (this.minute + delta + 60) % 60;
        this.apply();
        this.updateTime();
        this.renderDial();
    };

    Picker.prototype.dialClick = function (e) {
        var rect = this.$dial.getBoundingClientRect();
        if (!rect.width) return;

        var num = e.target.closest ? e.target.closest('.hcdtp-num') : null;
        if (num) {
            if (this.clockMode === 'hour') {
                this.hour = +num.getAttribute('data-hour');
                this.apply();
                this.updateTime();
                this.setClockMode('minute');
            } else {
                this.minute = +num.getAttribute('data-minute');
                this.apply();
                this.updateTime();
                this.renderDial();
            }
            return;
        }

        var dx = e.clientX - (rect.left + rect.width / 2);
        var dy = e.clientY - (rect.top + rect.height / 2);
        var dist = Math.sqrt(dx * dx + dy * dy);
        if (dist > rect.width * 0.56) return;

        var angle = Math.atan2(dx, -dy) * 180 / Math.PI;
        if (angle < 0) angle += 360;

        if (this.clockMode === 'minute') {
            this.minute = Math.round(angle / 6) % 60;
            this.apply();
            this.updateTime();
            this.renderDial();
        } else {
            var base = Math.round(angle / 30) % 12;
            var inner = dist < rect.width * 0.30;
            this.hour = inner ? base : (base === 0 ? 12 : base + 12);
            this.apply();
            this.updateTime();
            this.setClockMode('minute'); /* سپس دقیقه را انتخاب کنید */
        }
    };

    Picker.prototype.updateTime = function () {
        if (this.dateOnly || !this.$h) return;
        if (document.activeElement !== this.$h) this.$h.value = this.fmt(pad2(this.hour));
        if (document.activeElement !== this.$m) this.$m.value = this.fmt(pad2(this.minute));
        this.updateClockModes();
    };

    Picker.prototype.updateClockModes = function () {
        if (!this.$modeHour || !this.$modeMinute) return;
        this.$modeHour.classList.toggle('is-active', this.clockMode === 'hour');
        this.$modeMinute.classList.toggle('is-active', this.clockMode === 'minute');
    };

    Picker.prototype.renderDial = function () {
        if (!this.$nums) return;
        var html = '';
        var i, angle, pos;
        if (this.clockMode === 'hour') {
            for (i = 0; i < 24; i += 1) {
                angle = (i % 12) * 30;
                pos = anglePos(angle, i < 12 ? 22 : 40);
                html += '<button type="button" class="hcdtp-num '
                    + (i < 12 ? 'is-inner' : 'is-outer')
                    + (i === this.hour ? ' is-active' : '') + '" data-hour="' + i + '"'
                    + ' style="left:' + pos.x.toFixed(2) + '%;top:' + pos.y.toFixed(2) + '%">'
                    + this.fmt(i) + '</button>';
            }
        } else {
            for (i = 0; i < 60; i += 5) {
                angle = i * 6;
                pos = anglePos(angle, 40);
                html += '<button type="button" class="hcdtp-num'
                    + (i === this.minute ? ' is-active' : '') + '" data-minute="' + i + '"'
                    + ' style="left:' + pos.x.toFixed(2) + '%;top:' + pos.y.toFixed(2) + '%">'
                    + this.fmt(pad2(i)) + '</button>';
            }
        }
        this.$nums.innerHTML = html;
        var handAngle = this.clockMode === 'hour' ? (this.hour % 12) * 30 : this.minute * 6;
        this.$hand.style.transform = 'rotate(' + handAngle + 'deg)';
        this.$dial.setAttribute('data-mode', this.clockMode);
        this.updateClockModes();
    };

    Picker.prototype.render = function () {
        if (!this.el) return;
        var monthsMode = this.viewMode === 'months';
        this.el.classList.toggle('is-months', monthsMode);

        if (this.isGreg) {
            this.$month.textContent = EN_MONTHS[this.viewGm - 1];
            this.$year.textContent = String(this.viewGy);
        } else {
            this.$month.textContent = FA_MONTHS[this.viewJm - 1];
            this.$year.textContent = this.fmt(this.viewJy);
        }

        this.$week.hidden = monthsMode;
        this.$days.hidden = monthsMode;
        this.$months.hidden = !monthsMode;

        if (monthsMode) this.renderMonths();
        else this.renderDays();

        if (!this.dateOnly) {
            this.updateTime();
            this.renderDial();
        }
    };

    Picker.prototype.renderDays = function () {
        var html = '';
        var d, lead, total, today, sel, cls;
        if (this.isGreg) {
            lead = new Date(this.viewGy, this.viewGm - 1, 1).getDay(); /* Sunday first */
            total = daysInGregorianMonth(this.viewGy, this.viewGm);
            for (var i = 0; i < lead; i++) {
                html += '<span class="hcdtp-day is-empty" aria-hidden="true"></span>';
            }
            for (d = 1; d <= total; d += 1) {
                today = this.nowG.gy === this.viewGy && this.nowG.gm === this.viewGm && this.nowG.gd === d;
                sel = this.hasDate && this.gd === d && this.gm === this.viewGm && this.gy === this.viewGy;
                cls = 'hcdtp-day' + (today ? ' is-today' : '') + (sel ? ' is-selected' : '');
                html += '<button type="button" class="' + cls + '" data-day="' + d + '">'
                    + d + '</button>';
            }
        } else {
            var first = toGregorian(this.viewJy, this.viewJm, 1);
            lead = weekdayIndexSatFirst(first.gy, first.gm, first.gd);
            total = daysInJalaliMonth(this.viewJy, this.viewJm);
            for (var k = 0; k < lead; k++) {
                html += '<span class="hcdtp-day is-empty" aria-hidden="true"></span>';
            }
            for (d = 1; d <= total; d += 1) {
                var g = toGregorian(this.viewJy, this.viewJm, d);
                today = this.nowJ.jy === this.viewJy && this.nowJ.jm === this.viewJm && this.nowJ.jd === d;
                sel = this.hasDate && this.jd === d && this.jm === this.viewJm && this.jy === this.viewJy;
                var isFri = weekdayIndexSatFirst(g.gy, g.gm, g.gd) === 6;
                cls = 'hcdtp-day' + (today ? ' is-today' : '') + (sel ? ' is-selected' : '')
                    + (isFri ? ' is-fri' : '');
                html += '<button type="button" class="' + cls + '" data-day="' + d + '">'
                    + this.fmt(d) + '</button>';
            }
        }
        this.$days.innerHTML = html;
    };

    Picker.prototype.renderMonths = function () {
        var html = '';
        var active = this.isGreg ? this.viewGm : this.viewJm;
        var months = this.isGreg ? EN_MONTHS : FA_MONTHS;
        for (var i = 1; i <= 12; i += 1) {
            html += '<button type="button" class="hcdtp-month-btn'
                + (i === active ? ' is-active' : '') + '" data-month="' + i + '">'
                + months[i - 1] + '</button>';
        }
        this.$months.innerHTML = html;
    };

    Picker.prototype.shift = function (delta) {
        if (this.viewMode === 'months') {
            if (this.isGreg) this.viewGy += delta;
            else this.viewJy += delta;
        } else {
            this.shiftMonth(delta);
        }
        this.render();
    };

    Picker.prototype.shiftMonth = function (delta) {
        if (this.isGreg) {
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

    Picker.prototype.toggleView = function () {
        this.viewMode = this.viewMode === 'months' ? 'days' : 'months';
        this.render();
    };

    Picker.prototype.selectMonth = function (month) {
        if (this.isGreg) this.viewGm = month;
        else this.viewJm = month;
        this.viewMode = 'days';
        this.render();
    };

    Picker.prototype.selectDay = function (day) {
        if (this.isGreg) {
            this.gy = this.viewGy; this.gm = this.viewGm; this.gd = day;
        } else {
            this.jy = this.viewJy; this.jm = this.viewJm; this.jd = day;
        }
        this.hasDate = true;
        this.apply();
        if (this.dateOnly) {
            this.close();
            return;
        }
        /* تاریخ+ساعت: پنجره باز می‌ماند تا ساعت هم تنظیم شود */
        this.render();
    };

    /* نوشتن مقدار در input — قالب دقیقاً همان قالبِ پارس سمت سرور */
    Picker.prototype.apply = function () {
        if (!this.hasDate || this._writing) return;
        var value;
        if (this.isGreg) {
            if (!this.gd) return;
            value = formatGregorian({
                gy: this.gy, gm: this.gm, gd: this.gd,
                hour: this.hour, minute: this.minute, hasTime: !this.dateOnly,
            });
        } else {
            if (!this.jd) return;
            value = formatJalali({
                jy: this.jy, jm: this.jm, jd: this.jd,
                hour: this.hour, minute: this.minute, hasTime: !this.dateOnly,
            });
        }
        this._writing = true;
        this.input.value = value;
        this.input.dispatchEvent(new Event('input', { bubbles: true }));
        this._writing = false;
        this.dirty = true;
    };

    Picker.prototype.pickNow = function () {
        var now = new Date();
        if (this.isGreg) {
            this.gy = now.getFullYear(); this.gm = now.getMonth() + 1; this.gd = now.getDate();
            this.viewGy = this.gy; this.viewGm = this.gm;
        } else {
            var j = toJalaali(now.getFullYear(), now.getMonth() + 1, now.getDate());
            this.jy = j.jy; this.jm = j.jm; this.jd = j.jd;
            this.viewJy = j.jy; this.viewJm = j.jm;
        }
        this.hour = now.getHours(); this.minute = now.getMinutes();
        this.hasDate = true;
        this.apply();
        this.close();
    };

    Picker.prototype.clear = function () {
        this.hasDate = false;
        if (this.isGreg) { this.gy = 0; this.gm = 0; this.gd = 0; }
        else { this.jy = 0; this.jm = 0; this.jd = 0; }
        this._writing = true;
        this.input.value = '';
        this.input.dispatchEvent(new Event('input', { bubbles: true }));
        this._writing = false;
        this.dirty = true;
        this.close();
    };

    /* ---------- اتصال به inputها ---------- */
    function syncFromInput(p, input) {
        if (p.isGreg) {
            var typedG = parseTypedGregorian(input.value, p.dateOnly);
            if (!typedG) return false;
            p.gy = typedG.gy; p.gm = typedG.gm; p.gd = typedG.gd;
            p.viewGy = typedG.gy; p.viewGm = typedG.gm;
            p.hour = typedG.hour; p.minute = typedG.minute;
            p.hasDate = true;
            return true;
        }
        var typed = parseTypedJalali(input.value, p.dateOnly);
        if (!typed) return false;
        p.jy = typed.jy; p.jm = typed.jm; p.jd = typed.jd;
        p.viewJy = typed.jy; p.viewJm = typed.jm;
        p.hour = typed.hour; p.minute = typed.minute;
        p.hasDate = true;
        return true;
    }

    function attach(input) {
        if (input._jalaliPicker) return;
        var p = new Picker(input);
        input._jalaliPicker = p;
        input.setAttribute('data-has-date-picker', '1');
        input.setAttribute('autocomplete', 'off');
        input.setAttribute('aria-haspopup', 'dialog');
        input.setAttribute('aria-expanded', 'false');

        input.addEventListener('focus', function () { p.open(); });
        input.addEventListener('click', function (e) {
            e.stopPropagation(); /* بسته‌نشدن تقویم با کلیک روی خود input */
            if (openPicker !== p) { p.open(); return; }
            if (syncFromInput(p, input)) p.render(); /* هم‌گام با مقدار تایپی */
        });
        input.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') p.close();
            if (e.key === 'Enter' && openPicker === p) {
                e.preventDefault();
                p.close();
            }
        });
        /* همگام‌سازی تقویم با تایپ دستی */
        input.addEventListener('input', function () {
            if (p._writing) return;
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
        document.addEventListener('htmx:beforeSwap', function () {
            if (openPicker) openPicker.close();
        });
        document.addEventListener('htmx:afterSwap', function (e) {
            window.JalaliPicker.init(e.target || document);
        });
        document.addEventListener('htmx:oobAfterSwap', function (e) {
            window.JalaliPicker.init(e.target || document);
        });
    }
})();
