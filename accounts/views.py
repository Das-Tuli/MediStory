from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.models import Bookmark, Feedback, Question

from .decorators import doctor_required, user_required
from .forms import ChangePasswordForm, DoctorProfileForm, RegisterForm, UserProfileForm
from .models import User

LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 300


def _login_rate_key(request, email):
    ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")
    return f"login_fail:{ip}:{email}"


def role_home(user):
    """Send an account to the panel that matches its role."""
    if user.role == User.Role.DOCTOR:
        return redirect("doctor_dashboard")
    if user.role == User.Role.ADMIN:
        return redirect("admin_dashboard")
    return redirect("user_dashboard")


def home(request):
    """Public landing page + login for patients, doctors and administrators."""
    if request.user.is_authenticated:
        return role_home(request.user)

    error = ""
    active_role = "user"
    if request.method == "POST":
        active_role = request.POST.get("role")
        if active_role not in User.Role.values:
            active_role = "user"
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        if not email or not password:
            error = "Please enter both email and password."
        else:
            key = _login_rate_key(request, email)
            attempts = cache.get(key, 0)
            if attempts >= LOGIN_MAX_ATTEMPTS:
                error = "Too many failed login attempts. Please wait 5 minutes before trying again."
            else:
                account = authenticate(request, email=email, password=password)
                if account is not None and (account.role == active_role or account.role == User.Role.ADMIN):
                    cache.delete(key)
                    login(request, account)
                    target = request.GET.get("next", "")
                    if account.role == User.Role.USER and url_has_allowed_host_and_scheme(target, {request.get_host()}):
                        return redirect(target)
                    return role_home(account)
                cache.set(key, attempts + 1, LOGIN_LOCKOUT_SECONDS)
                remaining = LOGIN_MAX_ATTEMPTS - (attempts + 1)
                if remaining <= 0:
                    error = "Too many failed login attempts. Please wait 5 minutes before trying again."
                else:
                    error = "Invalid email or password. Please try again."

    return render(request, "accounts/home.html", {"error": error, "active_role": active_role})


def register(request):
    if request.user.is_authenticated:
        return role_home(request.user)

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created successfully! Please log in to continue.")
            return redirect("home")
        active_role = "doctor" if request.POST.get("role") == "doctor" else "user"
    else:
        form = RegisterForm()
        active_role = "user"

    return render(request, "accounts/register.html", {"form": form, "active_role": active_role})


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("home")


def _profile_view(request, form_class, template, extra_context=None):
    user = User.objects.get(pk=request.user.pk)
    profile_form = form_class(instance=user)
    password_form = ChangePasswordForm(user)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            profile_form = form_class(request.POST, request.FILES, instance=user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profile updated successfully.")
                return redirect(request.path)
        elif action == "change_password":
            password_form = ChangePasswordForm(user, request.POST)
            if password_form.is_valid():
                user.set_password(password_form.cleaned_data["new_password"])
                user.save()
                update_session_auth_hash(request, user)  # keep the person logged in
                messages.success(request, "Password changed successfully.")
                return redirect(request.path)

    context = {"profile_form": profile_form, "password_form": password_form, "profile": user}
    context.update(extra_context or {})
    return render(request, template, context)


@user_required
def user_profile(request):
    stats = {
        "bookmark_count": Bookmark.objects.filter(user=request.user).count(),
        "question_count": Question.objects.filter(user=request.user).count(),
        "feedback_count": Feedback.objects.filter(user=request.user).count(),
    }
    return _profile_view(request, UserProfileForm, "accounts/user_profile.html", stats)


@doctor_required
def doctor_profile(request):
    return _profile_view(request, DoctorProfileForm, "accounts/doctor_profile.html")
