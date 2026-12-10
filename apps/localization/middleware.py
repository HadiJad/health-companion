"""ترجمهٔ خودکار پاسخ‌های HTML در حالت انگلیسی.

چرا middleware؟ متن‌های رابط کاربری در ده‌ها قالب و کلاس پایتون پخش شده‌اند.
این لایه فقط در پاسخ HTML و فقط وقتی زبان فعال `en` است، متن text-nodeها و
چند attribute رایج (title/aria-label/placeholder/alt) را از دیکشنری
`apps.localization.translations` ترجمه می‌کند.

نکات مهم:
- محتوای `<script>` و `<style>` هرگز دست نمی‌خورد.
- فاصله‌ها و قالب HTML به‌طور کامل حفظ می‌شوند.
- داده‌های کاربر (نام غذا، یادداشت و…) فقط اگر دقیقاً برابر یک کلید رابط
  باشند ترجمه می‌شوند؛ در غیر این صورت دست‌نخورده می‌مانند.
- رشته‌های پویا (شامل عدد/تاریخ) در سمت پایتون با tr() و dates.py ساخته
  می‌شوند، نه با این middleware.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

from django.utils import translation

from .translations import EN

TRANSLATABLE_ATTRS = re.compile(
    r"(\s(?:title|aria-label|placeholder|alt|data-placeholder)\s*=\s*)([\"'])(.*?)\2",
    re.IGNORECASE | re.DOTALL,
)
SKIP_TAGS = {"script", "style"}


def _translate_value(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        return value
    translated = EN.get(stripped)
    if translated is None:
        collapsed = re.sub(r"\s+", " ", stripped)
        translated = EN.get(collapsed)
    if translated is None:
        translated = _translate_pattern(stripped)
    if translated is None:
        return value
    start = value.find(stripped)
    return value[:start] + translated + value[start + len(stripped):]


# الگوهای مرکب جنگو (پنل مدیریت) و شمارنده‌ها؛ فقط جزء فارسی ترجمه می‌شود.
_COMPOSITE_PATTERNS = [
    (re.compile(r"^Select (.+) to change$"), "Select {} to change"),
    (re.compile(r"^Select (.+) to view$"), "Select {} to view"),
    (re.compile(r"^Add (.+)$"), "Add {}"),
    (re.compile(r"^Delete selected (.+)$"), "Delete selected {}"),
    (re.compile(r"^By (.+)$"), "By {}"),
    (re.compile(r"^Models in the (.+) application$"), "Models in the {} application"),
    (re.compile(r"^(\d+) (.+)$"), "{} {}"),
]


def _translate_pattern(text: str) -> str | None:
    for pattern, template in _COMPOSITE_PATTERNS:
        match = pattern.match(text)
        if not match:
            continue
        groups = [EN.get(part) for part in match.groups()]
        # اگر هیچ بخشی ترجمه نشد، متن اصلی را دست نمی‌زنیم
        if not any(groups):
            return None
        rendered = [
            (groups[index] if groups[index] is not None else part)
            for index, part in enumerate(match.groups())
        ]
        if len(rendered) == 2 and pattern.pattern.startswith(r"^(\d+)"):
            return f"{rendered[0]} {rendered[1]}"
        return template.format(*rendered)


def _translate_start_tag(raw: str) -> str:
    def replace(match: re.Match) -> str:
        return f"{match.group(1)}{match.group(2)}{_translate_value(match.group(3))}{match.group(2)}"

    return TRANSLATABLE_ATTRS.sub(replace, raw)


class _HTMLTranslator(HTMLParser):
    """بازسازی HTML با ترجمهٔ text-nodeها و attributeهای مجاز."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.parts: list[str] = []
        self._skip_depth = 0

    # -- تگ‌ها -------------------------------------------------------------
    def handle_starttag(self, tag, attrs):
        raw = self.get_starttag_text() or f"<{tag}>"
        if tag.lower() in SKIP_TAGS:
            self._skip_depth += 1
        elif self._skip_depth == 0:
            raw = _translate_start_tag(raw)
        self.parts.append(raw)

    def handle_startendtag(self, tag, attrs):
        raw = self.get_starttag_text() or f"<{tag}/>"
        if self._skip_depth == 0:
            raw = _translate_start_tag(raw)
        self.parts.append(raw)

    def handle_endtag(self, tag):
        if tag.lower() in SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
        self.parts.append(f"</{tag}>")

    # -- متن ---------------------------------------------------------------
    def handle_data(self, data):
        if self._skip_depth == 0:
            data = _translate_value(data)
        self.parts.append(data)

    # -- بقیهٔ اجزا ---------------------------------------------------------
    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")

    def handle_comment(self, data):
        self.parts.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.parts.append(f"<!{decl}>")

    def handle_pi(self, data):
        self.parts.append(f"<?{data}>")

    def unknown_decl(self, data):
        self.parts.append(f"<![{data}]>")

    def result(self) -> str:
        return "".join(self.parts)


def translate_html(html: str) -> str:
    parser = _HTMLTranslator()
    parser.feed(html)
    parser.close()
    return parser.result()


class LocalizationMiddleware:
    """ترجمهٔ HTML خروجی در حالت انگلیسی. باید بعد از LocaleMiddleware باشد."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        language = (translation.get_language() or "fa").lower()
        if not language.startswith("en"):
            return response
        if getattr(response, "streaming", False):
            return response
        content_type = response.get("Content-Type", "")
        if "text/html" not in content_type:
            return response
        # بعضی پاسخ‌ها (مثل فایل استاتیک) بدنه ندارند
        if not getattr(response, "content", None):
            return response
        try:
            charset = response.charset or "utf-8"
            html = response.content.decode(charset)
            translated = translate_html(html)
            response.content = translated.encode(charset)
            response["Content-Length"] = str(len(response.content))
        except (UnicodeDecodeError, AttributeError):  # pragma: no cover - حالت دفاعی
            return response
        return response
