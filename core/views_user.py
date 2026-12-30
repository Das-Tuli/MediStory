"""Patient ("user") panel views."""
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import public_or_user, user_required

from .forms import DiseaseRequestForm, QuestionForm
from .models import Bookmark, Disease, DiseaseRequest, Feedback, Question, Story
from .services import POINTS_FIVE_STAR, attach_like_state, record_points


def _disease_qs():
    return Disease.objects.filter(doctor__is_verified=True).select_related("doctor").annotate(like_count=Count("likes", distinct=True))


def _story_qs():
    return Story.objects.filter(doctor__is_verified=True).select_related("doctor", "disease").annotate(
        like_count=Count("likes", distinct=True), scene_count=Count("scenes", distinct=True)
    )


def submit_feedback(request, obj, kind):
    """Shared feedback handler for disease and story detail pages (one review per person)."""
    lookup = {"user": request.user, kind: obj}
    if Feedback.objects.filter(**lookup).exists():
        messages.error(request, "You have already submitted feedback for this item.")
        return
    try:
        rating = max(1, min(5, int(request.POST.get("rating", 0))))
    except ValueError:
        rating = 1
    Feedback.objects.create(rating=rating, comment=request.POST.get("comment", "").strip(), **lookup)
    if rating == 5:
        record_points(obj.doctor, obj.pk, "five_star_feedback", POINTS_FIVE_STAR)
    messages.success(request, "Thank you for your feedback!")


@user_required
def dashboard(request):
    user = request.user
    popular = attach_like_state(_disease_qs().order_by("-like_count", "-created_at")[:3], user, "disease")
    context = {
        "disease_total": Disease.objects.filter(doctor__is_verified=True).count(),
        "story_total": Story.objects.filter(doctor__is_verified=True).count(),
        "bookmark_count": Bookmark.objects.filter(user=user).count(),
        "question_count": Question.objects.filter(user=user).count(),
        "request_count": DiseaseRequest.objects.filter(user=user).count(),
        "popular": popular,
        "recent_questions": Question.objects.filter(user=user).select_related("disease")[:3],
    }
    return render(request, "user/dashboard.html", context)


@public_or_user
def diseases(request):
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    qs = _disease_qs()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(symptoms__icontains=q) | Q(description__icontains=q))
    if category:
        qs = qs.filter(category=category)
    categories = Disease.objects.filter(doctor__is_verified=True).order_by("category").values_list("category", flat=True).distinct()
    context = {
        "diseases": attach_like_state(qs.order_by("name"), request.user, "disease"),
        "categories": categories,
        "q": q,
        "category": category,
    }
    return render(request, "user/diseases.html", context)


@public_or_user
def disease_detail(request, pk):
    disease = get_object_or_404(_disease_qs(), pk=pk)
    if request.method == "POST":
        submit_feedback(request, disease, "disease")
        return redirect(request.path)

    context = {
        "disease": disease,
        "is_liked": request.user.is_authenticated and disease.likes.filter(user=request.user).exists(),
        "stories": _story_qs().filter(disease=disease),
        "feedback_list": Feedback.objects.filter(disease=disease).select_related("user"),
        "already_reviewed": request.user.is_authenticated and Feedback.objects.filter(disease=disease, user=request.user).exists(),
    }
    return render(request, "user/disease_detail.html", context)


@public_or_user
def stories(request):
    q = request.GET.get("q", "").strip()
    disease_id = request.GET.get("disease", "").strip()
    qs = _story_qs()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(disease__name__icontains=q))
    if disease_id.isdigit():
        qs = qs.filter(disease_id=int(disease_id))
    context = {
        "stories": attach_like_state(qs.order_by("-created_at"), request.user, "story"),
        "disease_options": Disease.objects.filter(doctor__is_verified=True, stories__isnull=False).distinct().order_by("name"),
        "q": q,
        "disease_id": disease_id,
    }
    return render(request, "user/stories.html", context)


@public_or_user
def story_detail(request, pk):
    story = get_object_or_404(_story_qs(), pk=pk)
    if request.method == "POST":
        submit_feedback(request, story, "story")
        return redirect(request.path)

    context = {
        "story": story,
        "scenes": story.scenes.all(),
        "is_liked": request.user.is_authenticated and story.likes.filter(user=request.user).exists(),
        "is_bookmarked": request.user.is_authenticated and Bookmark.objects.filter(user=request.user, story=story).exists(),
        "feedback_list": Feedback.objects.filter(story=story).select_related("user"),
        "already_reviewed": request.user.is_authenticated and Feedback.objects.filter(story=story, user=request.user).exists(),
    }
    return render(request, "user/story_detail.html", context)


@user_required
def saved(request):
    bookmarks = Bookmark.objects.filter(user=request.user, story__doctor__is_verified=True).select_related("story__disease", "story__doctor")
    return render(request, "user/saved.html", {"bookmarks": bookmarks})


@user_required
def requests_page(request):
    if request.method == "POST":
        form = DiseaseRequestForm(request.POST)
        if form.is_valid():
            disease_request = form.save(commit=False)
            disease_request.user = request.user
            disease_request.save()
            messages.success(request, "Your request was sent to our doctors. Thank you!")
            return redirect("user_requests")
    else:
        form = DiseaseRequestForm()
    context = {
        "form": form,
        "my_requests": DiseaseRequest.objects.filter(user=request.user),
    }
    return render(request, "user/requests.html", context)


@user_required
def questions(request):
    if request.method == "POST":
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.user = request.user
            question.save()
            messages.success(request, "Your question was sent. A doctor will answer soon.")
            return redirect("user_questions")
    else:
        form = QuestionForm()
    context = {
        "form": form,
        "my_questions": Question.objects.filter(user=request.user).select_related("disease", "doctor"),
    }
    return render(request, "user/questions.html", context)
