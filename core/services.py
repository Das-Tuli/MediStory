"""Business logic ported from includes/functions.php."""
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.db.models.functions import Coalesce

from .models import Bookmark, DoctorPoint, Like

POINTS_DISEASE = 10
POINTS_STORY = 5
POINTS_SCENE = 2
POINTS_LIKE = 2
POINTS_FIVE_STAR = 5


# --- doctor points & badges -------------------------------------------------
def total_points(doctor):
    return DoctorPoint.objects.filter(doctor=doctor).aggregate(total=Coalesce(Sum("points"), 0))["total"]


def reputation(points):
    """Badge for a points total. Raw points are internal; doctors only see the badge."""
    if points >= 700:
        return {"level": "Expert Contributor", "badge": "🏆", "next_tier": "Highest badge reached", "progress": 100}
    if points >= 300:
        progress = min(100, round((points - 300) / (699 - 300 + 1) * 100))
        return {"level": "Intermediate Contributor", "badge": "⭐", "next_tier": "Expert Contributor", "progress": progress}
    progress = min(100, round(points / 300 * 100))
    return {"level": "Junior Contributor", "badge": "🌱", "next_tier": "Intermediate Contributor", "progress": progress}


def record_points(doctor, content_id, action_type, points):
    return DoctorPoint.objects.create(
        doctor=doctor, related_content_id=content_id, action_type=action_type, points=points
    )


def remove_points(doctor, content_id, action_type):
    """Take back one earlier point transaction (e.g. when a like is removed)."""
    row = DoctorPoint.objects.filter(
        doctor=doctor, related_content_id=content_id, action_type=action_type
    ).first()
    if row:
        row.delete()


def leaderboard():
    """Doctors ordered by total points (highest first)."""
    User = get_user_model()
    return (
        User.objects.filter(role=User.Role.DOCTOR)
        .annotate(total_points=Coalesce(Sum("point_events__points"), 0))
        .order_by("-total_points", "name")
    )


# --- likes & bookmarks ------------------------------------------------------
def attach_like_state(objects, user, kind):
    """Add an `is_liked` flag to each disease/story for the given patient."""
    objects = list(objects)
    field = "disease_id" if kind == "disease" else "story_id"
    liked = set() if not user.is_authenticated else set(
        Like.objects.filter(user=user, **{f"{field}__in": [o.pk for o in objects]}).values_list(field, flat=True)
    )
    for obj in objects:
        obj.is_liked = obj.pk in liked
    return objects


def bookmarked_story_ids(user):
    return set(Bookmark.objects.filter(user=user).values_list("story_id", flat=True))
