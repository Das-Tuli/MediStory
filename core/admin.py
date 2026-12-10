from django.contrib import admin

from .models import (
    Bookmark, Disease, Follow, Message, DiseaseRequest, DoctorPoint, Feedback, Like, Question, Scene, Story,
)


@admin.register(Disease)
class DiseaseAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "doctor", "created_at")
    list_filter = ("category",)
    search_fields = ("name", "symptoms")


class SceneInline(admin.TabularInline):
    model = Scene
    extra = 0


@admin.register(Story)
class StoryAdmin(admin.ModelAdmin):
    list_display = ("title", "disease", "doctor", "created_at")
    inlines = [SceneInline]


admin.site.register([Follow, Message, Like, Feedback, Bookmark, DiseaseRequest, Question, DoctorPoint])
