"""تگ‌های کمکی قالب برای صفحه‌بندی و پشتیبانی HTMX."""

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def page_url(context, number: int) -> str:
    """ساخت لینک صفحه با حفظ پارامترهای جستجوی فعلی."""
    request = context["request"]
    params = request.GET.copy()
    params["page"] = number
    return f"?{params.urlencode()}"
