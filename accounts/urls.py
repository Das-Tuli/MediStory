from django.contrib.auth import views as auth_views
from django.urls import path

from . import views, views_admin

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("password-reset/", auth_views.PasswordResetView.as_view(
        template_name="accounts/password_reset_form.html",
    ), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="accounts/password_reset_done.html",
    ), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="accounts/password_reset_confirm.html",
    ), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(
        template_name="accounts/password_reset_complete.html",
    ), name="password_reset_complete"),
    path("user/profile/", views.user_profile, name="user_profile"),
    path("doctor/profile/", views.doctor_profile, name="doctor_profile"),
    # --- doctor verification & administrator panel ---------------------------
    path("doctor/verification/", views_admin.doctor_verification, name="doctor_verification"),
    path("admin-panel/", views_admin.dashboard, name="admin_dashboard"),
    path("admin-panel/doctors/", views_admin.doctors, name="admin_doctors"),
    path("admin-panel/doctors/<int:pk>/", views_admin.doctor_detail, name="admin_doctor_detail"),
    path("credentials/<int:pk>/", views_admin.credential_file, name="credential_file"),
]
