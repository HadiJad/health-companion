"""تشخیص خودکار زبان از روی کشور IP کاربر.

هدف:
- کاربرانی که با IP ایران متصل می‌شوند به‌طور خودکار فارسی ببینند.
- کاربرانی که IP غیرایرانی دارند به‌طور خودکار انگلیسی ببینند.

منابع تشخیص (به ترتیب اولویت):
1) هدرهای کشور از CDN/پروکسی (مثلاً CF-IPCountry کلادفلر)
2) IP کاربر در برابر فهرست آفلاین بازه‌های IP ایران (داخل همین پوشه)
3) IPهای محلی/خصوصی و موارد نامشخص → فارسی (پیش‌فرض پروژه)

هیچ درخواست شبکه‌ای برای تشخیص کشور ارسال نمی‌شود؛ فهرست بازه‌های ایران
به‌صورت آفلاین در `data/iran_ip_ranges.txt` قرار دارد.
"""
from __future__ import annotations

import ipaddress
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

from django.conf import settings

_DATA_FILE = Path(__file__).resolve().parent / "data" / "iran_ip_ranges.txt"

COUNTRY_HEADERS = (
    "HTTP_CF_IPCOUNTRY",
    "HTTP_X_VERCEL_IP_COUNTRY",
    "HTTP_X_APPENGINE_COUNTRY",
    "HTTP_X_COUNTRY_CODE",
    "HTTP_X_GEO_COUNTRY",
)

# کدهای نامعتبر/نامشخص که باید نادیده گرفته شوند
UNKNOWN_COUNTRY_CODES = {"", "XX", "T1", "A1", "A2", "O1"}


def _parse_ip(value: str | None):
    """تبدیل رشته IP (با پشتیبانی از پورت و IPv4-mapped IPv6) به آبجکت ipaddress."""
    if not value:
        return None
    text = str(value).strip().strip('"')
    if not text:
        return None
    if text.startswith("["):
        # [2001:db8::1]:8000
        text = text[1:].split("]", 1)[0]
    elif text.count(":") == 1 and "." in text:
        # 203.0.113.5:57822
        text = text.split(":", 1)[0]
    try:
        parsed = ipaddress.ip_address(text)
    except ValueError:
        return None
    if isinstance(parsed, ipaddress.IPv6Address) and parsed.ipv4_mapped:
        parsed = parsed.ipv4_mapped
    return parsed


def _merge_ranges(ranges: list[tuple[int, int]]) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """ادغام بازه‌های عددی IP برای جست‌وجوی سریع با binary search."""
    ranges.sort()
    merged: list[list[int]] = []
    for start, end in ranges:
        if merged and start <= merged[-1][1] + 1:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    return tuple(item[0] for item in merged), tuple(item[1] for item in merged)


@lru_cache(maxsize=1)
def _iran_ranges() -> tuple[tuple[tuple[int, ...], tuple[int, ...]], tuple[tuple[int, ...], tuple[int, ...]]]:
    """بارگذاری و ادغام بازه‌های IPv4 و IPv6 ایران (فقط یک بار در هر پروسه)."""
    v4: list[tuple[int, int]] = []
    v6: list[tuple[int, int]] = []
    for raw_line in _DATA_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            network = ipaddress.ip_network(line, strict=False)
        except ValueError:
            continue
        item = (int(network.network_address), int(network.broadcast_address))
        if network.version == 4:
            v4.append(item)
        else:
            v6.append(item)
    return _merge_ranges(v4), _merge_ranges(v6)


def _in_ranges(value: int, ranges: tuple[tuple[int, ...], tuple[int, ...]]) -> bool:
    starts, ends = ranges
    index = bisect_right(starts, value) - 1
    return index >= 0 and value <= ends[index]


def _is_local_ip(ip) -> bool:
    """IPهای محلی/خصوصی/غیرقابل‌مسیریابی مثل شبکهٔ داخلی یا CGNAT."""
    return not ip.is_global


def is_iran_ip(ip_value: str | None) -> bool:
    """آیا IP داده‌شده متعلق به ایران (یا شبکهٔ محلی) است؟"""
    ip = _parse_ip(ip_value)
    if ip is None:
        return False
    if _is_local_ip(ip):
        return True
    v4_ranges, v6_ranges = _iran_ranges()
    ranges = v4_ranges if ip.version == 4 else v6_ranges
    return _in_ranges(int(ip), ranges)


def extract_client_ip(request) -> str | None:
    """استخراج IP واقعی کاربر با در نظر گرفتن هدرهای پروکسی/CDN."""
    candidates: list[str] = []
    for header in ("HTTP_CF_CONNECTING_IP", "HTTP_X_REAL_IP"):
        value = request.META.get(header)
        if value:
            candidates.append(value)
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        candidates.extend(part.strip() for part in forwarded.split(","))
    remote = request.META.get("REMOTE_ADDR")
    if remote:
        candidates.append(remote)
    for candidate in candidates:
        parsed = _parse_ip(candidate)
        if parsed is not None:
            return str(parsed)
    return None


def country_code_from_headers(request) -> str | None:
    """کد دوحرفی کشور از هدرهای CDN/پروکسی (در صورت وجود)."""
    for header in COUNTRY_HEADERS:
        value = (request.META.get(header) or "").strip().upper()
        if value in UNKNOWN_COUNTRY_CODES:
            continue
        if len(value) == 2 and value.isalpha():
            return value
    return None


def language_for_request(request) -> str:
    """زبان پیشنهادی بر اساس کشور IP: فارسی برای ایران، انگلیسی برای غیرایران."""
    iran_language = getattr(settings, "GEO_LANGUAGE_IRAN", "fa")
    other_language = getattr(settings, "GEO_LANGUAGE_OTHER", "en")
    default_language = getattr(settings, "GEO_LANGUAGE_DEFAULT", settings.LANGUAGE_CODE)

    country = country_code_from_headers(request)
    if country is not None:
        return iran_language if country == "IR" else other_language

    client_ip = extract_client_ip(request)
    if not client_ip:
        return default_language
    parsed_ip = _parse_ip(client_ip)
    if parsed_ip is None or _is_local_ip(parsed_ip):
        return default_language
    return iran_language if is_iran_ip(client_ip) else other_language


class GeoLanguageMiddleware:
    """
    انتخاب خودکار زبان بر اساس کشور IP در صورت نبود انتخاب دستی کاربر.

    اگر کاربر قبلاً از منوی زبان انتخاب کرده باشد، کوکی `django_language`
    موجود است و دست‌نخورده می‌ماند؛ این middleware فقط در نبود کوکی معتبر،
    زبان تشخیص‌داده‌شده را قبل از LocaleMiddleware در request قرار می‌دهد.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not getattr(settings, "GEO_LANGUAGE_ENABLED", True):
            return self.get_response(request)

        cookie_name = settings.LANGUAGE_COOKIE_NAME
        current = request.COOKIES.get(cookie_name)
        valid_languages = {code for code, _ in settings.LANGUAGES}
        if current not in valid_languages:
            language = language_for_request(request)
            if language in valid_languages:
                cookies = request.COOKIES.copy()
                cookies[cookie_name] = language
                request.COOKIES = cookies
        return self.get_response(request)
