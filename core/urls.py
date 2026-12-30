from django.urls import path

from . import views_api, views_doctor, views_social, views_user

urlpatterns = [
    # --- patient panel ---------------------------------------------------
    path("user/dashboard/", views_user.dashboard, name="user_dashboard"),
    path("user/diseases/", views_user.diseases, name="user_diseases"),
    path("user/diseases/<int:pk>/", views_user.disease_detail, name="user_disease_detail"),
    path("user/stories/", views_user.stories, name="user_stories"),
    path("user/stories/<int:pk>/", views_user.story_detail, name="user_story_detail"),
    path("user/saved/", views_user.saved, name="user_saved"),
    path("user/requests/", views_user.requests_page, name="user_requests"),
    path("user/questions/", views_user.questions, name="user_questions"),
    # --- doctor panel ----------------------------------------------------
    path("doctor/dashboard/", views_doctor.dashboard, name="doctor_dashboard"),
    path("doctor/browse/diseases/", views_doctor.browse_diseases, name="doctor_browse_diseases"),
    path("doctor/browse/diseases/<int:pk>/", views_doctor.browse_disease_detail, name="doctor_browse_disease_detail"),
    path("doctor/browse/stories/", views_doctor.browse_stories, name="doctor_browse_stories"),
    path("doctor/browse/stories/<int:pk>/", views_doctor.browse_story_detail, name="doctor_browse_story_detail"),
    path("doctor/diseases/", views_doctor.diseases, name="doctor_diseases"),
    path("doctor/diseases/add/", views_doctor.disease_add, name="doctor_disease_add"),
    path("doctor/diseases/<int:pk>/edit/", views_doctor.disease_edit, name="doctor_disease_edit"),
    path("doctor/diseases/<int:pk>/delete/", views_doctor.disease_delete, name="doctor_disease_delete"),
    path("doctor/stories/", views_doctor.stories, name="doctor_stories"),
    path("doctor/stories/add/", views_doctor.story_add, name="doctor_story_add"),
    path("doctor/stories/<int:pk>/edit/", views_doctor.story_edit, name="doctor_story_edit"),
    path("doctor/stories/<int:pk>/delete/", views_doctor.story_delete, name="doctor_story_delete"),
    path("doctor/scenes/", views_doctor.scenes, name="doctor_scenes"),
    path("doctor/scenes/add/", views_doctor.scene_add, name="doctor_scene_add"),
    path("doctor/scenes/<int:pk>/edit/", views_doctor.scene_edit, name="doctor_scene_edit"),
    path("doctor/scenes/<int:pk>/move/", views_doctor.scene_move, name="doctor_scene_move"),
    path("doctor/scenes/<int:pk>/delete/", views_doctor.scene_delete, name="doctor_scene_delete"),
    path("doctor/requests/", views_doctor.requests_page, name="doctor_requests"),
    path("doctor/questions/", views_doctor.questions, name="doctor_questions"),
    path("doctor/feedback/", views_doctor.feedback, name="doctor_feedback"),
    path("doctor/contributions/", views_doctor.contributions, name="doctor_contributions"),
    path("doctor/api/assist/", views_doctor.assist_sources, name="doctor_assist"),
    # --- followers & private messages -------------------------------------
    path("user/doctors/", views_social.doctors_directory, name="user_doctors"),
    path("messages/", views_social.messages_page, name="messages"),
    path("api/follow/<int:pk>/", views_social.follow_toggle, name="api_follow"),
    path("api/messages/", views_social.conversations, name="api_conversations"),
    path("api/messages/<int:pk>/", views_social.thread, name="api_thread"),
    path("api/messages/<int:pk>/send/", views_social.send_message, name="api_send_message"),
    # --- HTMX endpoints --------------------------------------------------
    path("api/like/<str:kind>/<int:pk>/", views_api.like_toggle, name="api_like"),
    path("api/bookmark/<int:pk>/", views_api.bookmark_toggle, name="api_bookmark"),
]
