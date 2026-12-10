from django.urls import path

from . import views, views_admin

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("user/profile/", views.user_profile, name="user_profile"),
    path("doctor/profile/", views.doctor_profile, name="doctor_profile"),
    # --- doctor verification & administrator panel ---------------------------
    path("doctor/verification/", views_admin.doctor_verification, name="doctor_verification"),
    path("admin-panel/", views_admin.dashboard, name="admin_dashboard"),
    path("admin-panel/doctors/", views_admin.doctors, name="admin_doctors"),
    path("admin-panel/doctors/<int:pk>/", views_admin.doctor_detail, name="admin_doctor_detail"),
    path("credentials/<int:pk>/", views_admin.credential_file, name="credential_file"),
]
