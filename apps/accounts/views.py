"""ویوهای احراز هویت: ورود، خروج، تغییر گذرواژه، ویرایش پروفایل.

ثبت‌نام عمومی حذف شده است؛ حساب‌ها فقط توسط مدیر (پنل مدیریت یا دستور
`create_admin`) ساخته می‌شوند.
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeDoneView,
    PasswordChangeView,
)
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View

from .forms import (
    ProfileForm,
    ProfileInfoForm,
    SignInForm,
)


class AnonymousRedirectMixin:
    """کاربر واردشده را از صفحه ورود به داشبورد می‌بریم."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("dashboard:home")
        return super().dispatch(request, *args, **kwargs)


class SignInView(AnonymousRedirectMixin, LoginView):
    """ورود کاربر."""

    form_class = SignInForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, "خوش برگشتید!")
        return super().form_valid(form)


class SignOutView(LogoutView):
    """خروج — فقط با POST (امضای امن)."""

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and request.user.is_authenticated:
            messages.success(request, "با موفقیت خارج شدید. مراقب خودتان باشید!")
        return super().dispatch(request, *args, **kwargs)


class PasswordChangeScreenView(PasswordChangeView):
    """تغییر گذرواژه."""

    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:password_change_done")

    def form_valid(self, form):
        messages.success(self.request, "گذرواژه شما با موفقیت تغییر کرد.")
        return super().form_valid(form)


class PasswordChangeDoneScreenView(PasswordChangeDoneView):
    template_name = "accounts/password_change_done.html"


class ProfileEditView(LoginRequiredMixin, View):
    """ویرایش همزمان اطلاعات کاربر و پروفایل سلامت."""

    template_name = "accounts/profile.html"

    def get(self, request):
        return self._render(request)

    def post(self, request):
        user_form = ProfileInfoForm(request.POST, instance=request.user, prefix="user")
        profile_form = ProfileForm(request.POST, instance=getattr(request.user, "profile", None), prefix="profile")
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile = profile_form.save(commit=False)
            profile.user = request.user
            profile.save()
            messages.success(request, "پروفایل با موفقیت به‌روزرسانی شد.")
            return redirect("dashboard:home")
        return self._render(request, user_form, profile_form)

    def _render(self, request, user_form=None, profile_form=None):
        from django.shortcuts import render

        user_form = user_form or ProfileInfoForm(instance=request.user, prefix="user")
        profile_form = profile_form or ProfileForm(instance=getattr(request.user, "profile", None), prefix="profile")
        return render(
            request,
            self.template_name,
            {
                "user_form": user_form,
                "profile_form": profile_form,
                # برای کارت‌های «سن محاسبه‌شده» و نمایش تاریخ تولد شمسی
                "profile": getattr(request.user, "profile", None),
            },
        )
