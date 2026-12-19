/* =========================================================
   Health Companion — بیوریتم (کاملاً آفلاین، بدون CDN)
   - نمودار چرخه‌های کاربر + روشن/خاموش کردن هر چرخه
   - نمودار مقایسه با شخص دیگر (شما، شخص مقابل، میله‌های تفاوت)
   - چاپ / خروجی PDF از طریق پنجرهٔ چاپ مرورگر
   ========================================================= */
(function () {
    'use strict';

    function readJson(id) {
        var el = document.getElementById(id);
        if (!el) return null;
        try {
            return JSON.parse(el.textContent);
        } catch (err) {
            return null;
        }
    }

    function numberText(value, digits) {
        if (typeof window.faNumber === 'function') {
            return window.faNumber(value, digits === undefined ? 1 : digits);
        }
        return Number(value).toFixed(digits === undefined ? 1 : digits);
    }

    function signedPercent(value, suffix) {
        var rounded = Math.round(Number(value) * 10) / 10;
        var sign = rounded > 0 ? '+' : (rounded < 0 ? '−' : '');
        return sign + numberText(Math.abs(rounded), 1) + suffix;
    }

    function cssColor(name, fallback) {
        try {
            var value = getComputedStyle(document.documentElement)
                .getPropertyValue(name).trim();
            return value || fallback;
        } catch (err) {
            return fallback;
        }
    }

    function chartTheme() {
        var dark = document.documentElement.dataset.theme === 'dark';
        return {
            ink: cssColor('--ink-soft', dark ? '#94a3b8' : '#64748b'),
            grid: dark ? 'rgba(148,163,184,.14)' : 'rgba(148,163,184,.18)',
        };
    }

    function applyChartTheme(chart) {
        if (!chart) return;
        var theme = chartTheme();
        var options = chart.options || {};
        if (options.plugins && options.plugins.legend && options.plugins.legend.labels) {
            options.plugins.legend.labels.color = theme.ink;
        }
        ['x', 'y', 'y1'].forEach(function (axisName) {
            var axis = options.scales && options.scales[axisName];
            if (!axis) return;
            if (axis.ticks) axis.ticks.color = theme.ink;
            if (axisName === 'y') axis.grid = {color: theme.grid};
        });
        chart.update('none');
    }

    function watchChartTheme(charts) {
        if (!window.MutationObserver || !document.documentElement) return;
        var observer = new MutationObserver(function () {
            charts.forEach(applyChartTheme);
        });
        observer.observe(document.documentElement, {
            attributes: true,
            attributeFilter: ['data-theme'],
        });
    }

    function initUserChart(suffix) {
        var data = readJson('user-chart-data');
        var canvas = document.getElementById('user-biorhythm-chart');
        if (!canvas || !data || !window.Chart) return null;

        var cycleKeys = (data.datasets || []).map(function (ds) {
            return ds.key;
        });
        var datasets = (data.datasets || []).map(function (ds) {
            return {
                label: (ds.icon ? ds.icon + ' ' : '') + ds.label,
                data: ds.data,
                borderColor: ds.color,
                backgroundColor: ds.color,
                fill: false,
                tension: 0.32,
                borderWidth: 2.2,
                pointRadius: 1.5,
                pointHoverRadius: 4,
                spanGaps: true,
            };
        });

        var theme = chartTheme();
        var chart = new Chart(canvas, {
            type: 'line',
            data: {labels: data.labels, datasets: datasets},
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {mode: 'index', intersect: false},
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {usePointStyle: true, boxWidth: 10, padding: 14, color: theme.ink},
                    },
                    tooltip: {
                        callbacks: {
                            label: function (ctx) {
                                return ctx.dataset.label + ': ' + signedPercent(ctx.parsed.y, suffix);
                            },
                        },
                    },
                },
                scales: {
                    x: {
                        grid: {display: false},
                        ticks: {maxRotation: 0, autoSkip: true, maxTicksLimit: 12, color: theme.ink},
                    },
                    y: {
                        min: -100,
                        max: 100,
                        grid: {color: theme.grid},
                        ticks: {
                            stepSize: 50,
                            color: theme.ink,
                            callback: function (value) {
                                return numberText(value, 0) + suffix;
                            },
                        },
                    },
                },
            },
        });
        initCycleToggles(chart, cycleKeys);
        return chart;
    }

    function initCycleToggles(chart, cycleKeys) {
        var toggles = Array.prototype.slice.call(
            document.querySelectorAll('[data-biorhythm-toggle]')
        );
        if (!toggles.length) return;
        var storageKey = 'health-companion-biorhythm-hidden';

        function setVisible(key, visible) {
            var datasetIndex = cycleKeys.indexOf(key);
            if (datasetIndex === -1) return;
            chart.setDatasetVisibility(datasetIndex, visible);
            chart.update();
        }

        function saveHidden() {
            var hidden = [];
            toggles.forEach(function (toggle) {
                if (!toggle.checked) hidden.push(toggle.getAttribute('data-biorhythm-toggle'));
            });
            try {
                localStorage.setItem(storageKey, JSON.stringify(hidden));
            } catch (err) { /* بی‌خطر */ }
        }

        function applyVisibility(toggle) {
            setVisible(toggle.getAttribute('data-biorhythm-toggle'), toggle.checked);
        }

        var restored = false;
        try {
            var raw = localStorage.getItem(storageKey);
            if (raw) {
                var hiddenKeys = JSON.parse(raw);
                if (Array.isArray(hiddenKeys)) {
                    toggles.forEach(function (toggle) {
                        var key = toggle.getAttribute('data-biorhythm-toggle');
                        toggle.checked = hiddenKeys.indexOf(key) === -1;
                        applyVisibility(toggle);
                    });
                    restored = true;
                }
            }
        } catch (err) { /* بی‌خطر */ }

        if (!restored) {
            toggles.forEach(applyVisibility);
        }

        toggles.forEach(function (toggle) {
            toggle.addEventListener('change', function () {
                applyVisibility(toggle);
                saveHidden();
            });
        });

        var primaryKeys = ['physical', 'emotional', 'intellectual'];
        document.querySelectorAll('[data-biorhythm-preset]').forEach(function (button) {
            button.addEventListener('click', function () {
                var preset = button.getAttribute('data-biorhythm-preset');
                toggles.forEach(function (toggle) {
                    var key = toggle.getAttribute('data-biorhythm-toggle');
                    if (preset === 'physical') {
                        toggle.checked = key === 'physical';
                    } else if (preset === 'primary') {
                        toggle.checked = primaryKeys.indexOf(key) !== -1;
                    } else {
                        toggle.checked = true;
                    }
                    applyVisibility(toggle);
                });
                saveHidden();
            });
        });
    }

    function initComparisonChart(suffix) {
        var data = readJson('comparison-chart-data');
        var canvas = document.getElementById('comparison-biorhythm-chart');
        if (!canvas || !data || !window.Chart) return null;

        var theme = chartTheme();
        var chart = new Chart(canvas, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [
                    {
                        type: 'line',
                        label: data.user.label,
                        data: data.user.data,
                        borderColor: data.user.color,
                        backgroundColor: data.user.color,
                        fill: false,
                        tension: 0.32,
                        borderWidth: 2.2,
                        pointRadius: 1.5,
                        pointHoverRadius: 4,
                        order: 1,
                        yAxisID: 'y',
                    },
                    {
                        type: 'line',
                        label: data.other.label,
                        data: data.other.data,
                        borderColor: data.other.color,
                        backgroundColor: data.other.color,
                        fill: false,
                        tension: 0.32,
                        borderWidth: 2.2,
                        borderDash: [6, 4],
                        pointRadius: 1.5,
                        pointHoverRadius: 4,
                        order: 1,
                        yAxisID: 'y',
                    },
                    {
                        type: 'bar',
                        label: data.difference.label,
                        data: data.difference.data,
                        backgroundColor: data.difference.colors,
                        borderRadius: 3,
                        barPercentage: 0.82,
                        categoryPercentage: 0.82,
                        order: 2,
                        yAxisID: 'y1',
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {mode: 'index', intersect: false},
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {usePointStyle: true, boxWidth: 10, padding: 14, color: theme.ink},
                    },
                    tooltip: {
                        callbacks: {
                            label: function (ctx) {
                                return ctx.dataset.label + ': ' + signedPercent(ctx.parsed.y, suffix);
                            },
                        },
                    },
                },
                scales: {
                    x: {
                        grid: {display: false},
                        ticks: {maxRotation: 0, autoSkip: true, maxTicksLimit: 12, color: theme.ink},
                    },
                    y: {
                        min: -100,
                        max: 100,
                        grid: {color: theme.grid},
                        ticks: {
                            stepSize: 50,
                            color: theme.ink,
                            callback: function (value) {
                                return numberText(value, 0) + suffix;
                            },
                        },
                    },
                    y1: {
                        position: 'right',
                        min: -200,
                        max: 200,
                        grid: {display: false},
                        ticks: {
                            stepSize: 100,
                            color: theme.ink,
                            callback: function (value) {
                                return numberText(value, 0) + suffix;
                            },
                        },
                    },
                },
            },
        });
        return chart;
    }

    function initFilterForm() {
        document.querySelectorAll('.biorhythm-filter-form select').forEach(function (select) {
            select.addEventListener('change', function () {
                if (select.form) select.form.submit();
            });
        });
    }

    function bindPrintButtons() {
        document.querySelectorAll('[data-biorhythm-print], [data-biorhythm-pdf]').forEach(function (button) {
            button.addEventListener('click', function () {
                window.print();
            });
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        var i18n = readJson('biorhythm-i18n') || {};
        var suffix = i18n.percent_suffix || '٪';
        var charts = [
            initUserChart(suffix),
            initComparisonChart(suffix),
        ].filter(Boolean);
        watchChartTheme(charts);
        initFilterForm();
        bindPrintButtons();
    });
})();
