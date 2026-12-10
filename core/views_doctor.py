"""Doctor panel views."""
from django.contrib import messages
from django.db.models import Avg, Case, Count, IntegerField, Q, When
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse as _url
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import doctor_required, verified_doctor_required

from .forms import DiseaseForm, SceneForm, StoryForm
from .models import (
    Disease, DiseaseRequest, DoctorPoint, Feedback, Question, Scene, Story,
)
from .services import (
    POINTS_DISEASE, POINTS_SCENE, POINTS_STORY, leaderboard, record_points, reputation, total_points,
)


# --------------------------------------------------------------------------
# Dashboard
# --------------------------------------------------------------------------
@doctor_required
def dashboard(request):
    doctor = request.user
    context = {
        "disease_count": Disease.objects.filter(doctor=doctor).count(),
        "story_count": Story.objects.filter(doctor=doctor).count(),
        "scene_count": Scene.objects.filter(story__doctor=doctor).count(),
        "pending_requests": DiseaseRequest.objects.filter(
            status__in=[DiseaseRequest.Status.REQUESTED, DiseaseRequest.Status.IN_PROGRESS]
        ).count(),
        "pending_questions": _questions_for(doctor).filter(status=Question.Status.PENDING).count(),
        "top_doctors": leaderboard()[:5],
        "recent_feedback": Feedback.objects.filter(Q(disease__doctor=doctor) | Q(story__doctor=doctor))
        .select_related("user", "disease", "story")[:4],
    }
    return render(request, "doctor/dashboard.html", context)


# --------------------------------------------------------------------------
# Browse (read-only view of every doctor's content)
# --------------------------------------------------------------------------
@doctor_required
def browse_diseases(request):
    q = request.GET.get("q", "").strip()
    qs = Disease.objects.select_related("doctor").annotate(like_count=Count("likes", distinct=True))
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(symptoms__icontains=q) | Q(category__icontains=q))
    return render(request, "doctor/browse_diseases.html", {"diseases": qs.order_by("name"), "q": q})


@doctor_required
def browse_disease_detail(request, pk):
    disease = get_object_or_404(
        Disease.objects.select_related("doctor").annotate(like_count=Count("likes", distinct=True)), pk=pk
    )
    context = {
        "disease": disease,
        "stories": Story.objects.filter(disease=disease).select_related("doctor", "disease").annotate(
            like_count=Count("likes", distinct=True), scene_count=Count("scenes", distinct=True)
        ),
        "feedback_list": Feedback.objects.filter(disease=disease).select_related("user"),
    }
    return render(request, "doctor/browse_disease_detail.html", context)


@doctor_required
def browse_stories(request):
    q = request.GET.get("q", "").strip()
    qs = Story.objects.select_related("doctor", "disease").annotate(
        like_count=Count("likes", distinct=True), scene_count=Count("scenes", distinct=True)
    )
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(disease__name__icontains=q))
    return render(request, "doctor/browse_stories.html", {"stories": qs.order_by("-created_at"), "q": q})


@doctor_required
def browse_story_detail(request, pk):
    story = get_object_or_404(
        Story.objects.select_related("doctor", "disease").annotate(like_count=Count("likes", distinct=True)), pk=pk
    )
    context = {
        "story": story,
        "scenes": story.scenes.all(),
        "feedback_list": Feedback.objects.filter(story=story).select_related("user"),
    }
    return render(request, "doctor/browse_story_detail.html", context)


# --------------------------------------------------------------------------
# My diseases
# --------------------------------------------------------------------------
@doctor_required
def diseases(request):
    qs = (
        Disease.objects.filter(doctor=request.user)
        .annotate(story_count=Count("stories", distinct=True), like_count=Count("likes", distinct=True))
        .order_by("-created_at")
    )
    return render(request, "doctor/diseases.html", {"diseases": qs})


@verified_doctor_required
def disease_add(request):
    request_id = request.GET.get("request_id") or request.POST.get("request_id") or ""
    prefill = {}
    if request_id.isdigit():
        disease_request = DiseaseRequest.objects.filter(pk=int(request_id)).first()
        if disease_request:
            prefill = {"name": disease_request.disease_name}

    if request.method == "POST":
        form = DiseaseForm(request.POST, request.FILES)
        if form.is_valid():
            disease = form.save(commit=False)
            disease.doctor = request.user
            disease.save()
            record_points(request.user, disease.pk, "disease_created", POINTS_DISEASE)
            if request_id.isdigit():
                DiseaseRequest.objects.filter(pk=int(request_id)).update(status=DiseaseRequest.Status.ADDED)
            messages.success(request, "Disease added successfully! This counts toward your contributor badge.")
            return redirect("doctor_diseases")
    else:
        form = DiseaseForm(initial=prefill)
    return render(request, "doctor/disease_form.html", {"form": form, "request_id": request_id, "editing": False})


@verified_doctor_required
def disease_edit(request, pk):
    disease = get_object_or_404(Disease, pk=pk, doctor=request.user)
    if request.method == "POST":
        form = DiseaseForm(request.POST, request.FILES, instance=disease)
        if form.is_valid():
            form.save()
            messages.success(request, "Disease updated successfully.")
            return redirect("doctor_diseases")
    else:
        form = DiseaseForm(instance=disease)
    return render(request, "doctor/disease_form.html", {"form": form, "disease": disease, "editing": True})


@doctor_required
@require_POST
def disease_delete(request, pk):
    disease = get_object_or_404(Disease, pk=pk, doctor=request.user)
    disease.delete()
    messages.success(request, "Disease deleted. Its stories and scenes were removed too.")
    return redirect("doctor_diseases")


# --------------------------------------------------------------------------
# My stories
# --------------------------------------------------------------------------
@doctor_required
def stories(request):
    qs = (
        Story.objects.filter(doctor=request.user)
        .select_related("disease")
        .annotate(scene_count=Count("scenes", distinct=True), like_count=Count("likes", distinct=True))
        .order_by("-created_at")
    )
    return render(request, "doctor/stories.html", {"stories": qs})


@verified_doctor_required
def story_add(request):
    if not Disease.objects.filter(doctor=request.user).exists():
        messages.error(request, "Add a disease first. Every story belongs to one of your diseases.")
        return redirect("doctor_disease_add")

    if request.method == "POST":
        form = StoryForm(request.POST, doctor=request.user)
        if form.is_valid():
            story = form.save(commit=False)
            story.doctor = request.user
            story.save()
            record_points(request.user, story.pk, "story_created", POINTS_STORY)
            messages.success(request, "Story created! Now add its scenes.")
            return redirect(f"{_url('doctor_scenes')}?story_id={story.pk}")
    else:
        initial = {}
        if request.GET.get("disease", "").isdigit():
            initial["disease"] = int(request.GET["disease"])
        form = StoryForm(doctor=request.user, initial=initial)
    return render(request, "doctor/story_form.html", {"form": form, "editing": False})


@verified_doctor_required
def story_edit(request, pk):
    story = get_object_or_404(Story, pk=pk, doctor=request.user)
    if request.method == "POST":
        form = StoryForm(request.POST, instance=story, doctor=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Story updated successfully.")
            return redirect("doctor_stories")
    else:
        form = StoryForm(instance=story, doctor=request.user)
    return render(request, "doctor/story_form.html", {"form": form, "story": story, "editing": True})


@doctor_required
@require_POST
def story_delete(request, pk):
    story = get_object_or_404(Story, pk=pk, doctor=request.user)
    story.delete()
    messages.success(request, "Story deleted along with its scenes.")
    return redirect("doctor_stories")


# --------------------------------------------------------------------------
# Scenes
# --------------------------------------------------------------------------
@doctor_required
def scenes(request):
    my_stories = Story.objects.filter(doctor=request.user).select_related("disease").order_by("-created_at")
    story_id = request.GET.get("story_id", "")
    story = None
    if story_id.isdigit():
        story = my_stories.filter(pk=int(story_id)).first()
    if story is None:
        story = my_stories.first()
    context = {
        "my_stories": my_stories,
        "story": story,
        "scenes": story.scenes.all() if story else [],
    }
    return render(request, "doctor/scenes.html", context)


@verified_doctor_required
def scene_add(request):
    raw_id = request.GET.get("story_id") or request.POST.get("story_id") or ""
    story = get_object_or_404(Story, pk=int(raw_id) if raw_id.isdigit() else 0, doctor=request.user)
    next_order = (story.scenes.order_by("-scene_order").values_list("scene_order", flat=True).first() or 0) + 1

    if request.method == "POST":
        form = SceneForm(request.POST, request.FILES)
        if form.is_valid():
            scene = form.save(commit=False)
            scene.story = story
            scene.scene_number = scene.scene_order
            scene.save()
            record_points(request.user, scene.pk, "scene_created", POINTS_SCENE)
            messages.success(request, "Scene added successfully.")
            return redirect(f"{_url('doctor_scenes')}?story_id={story.pk}")
    else:
        form = SceneForm(initial={"scene_order": next_order})
    return render(request, "doctor/scene_form.html", {"form": form, "story": story, "editing": False})


@verified_doctor_required
def scene_edit(request, pk):
    scene = get_object_or_404(Scene.objects.select_related("story"), pk=pk, story__doctor=request.user)
    if request.method == "POST":
        form = SceneForm(request.POST, request.FILES, instance=scene)
        if form.is_valid():
            updated = form.save(commit=False)
            if form.cleaned_data.get("remove_video") and not request.FILES.get("video"):
                updated.video = ""
            updated.scene_number = updated.scene_order
            updated.save()
            messages.success(request, "Scene updated successfully.")
            return redirect(f"{_url('doctor_scenes')}?story_id={scene.story_id}")
    else:
        form = SceneForm(instance=scene)
    return render(request, "doctor/scene_form.html", {"form": form, "story": scene.story, "scene": scene, "editing": True})


@doctor_required
@require_POST
def scene_delete(request, pk):
    scene = get_object_or_404(Scene, pk=pk, story__doctor=request.user)
    story_id = scene.story_id
    scene.delete()
    messages.success(request, "Scene deleted.")
    return redirect(f"{_url('doctor_scenes')}?story_id={story_id}")


# --------------------------------------------------------------------------
# Requests from patients
# --------------------------------------------------------------------------
@doctor_required
def requests_page(request):
    if request.method == "POST":
        action = request.POST.get("action")
        pk = request.POST.get("request_id", "")
        if pk.isdigit():
            if action == "start":
                DiseaseRequest.objects.filter(pk=int(pk), status=DiseaseRequest.Status.REQUESTED).update(
                    status=DiseaseRequest.Status.IN_PROGRESS
                )
                messages.success(request, "Marked as In Progress.")
            elif action == "reject":
                DiseaseRequest.objects.filter(
                    pk=int(pk),
                    status__in=[DiseaseRequest.Status.REQUESTED, DiseaseRequest.Status.IN_PROGRESS],
                ).update(status=DiseaseRequest.Status.REJECTED)
                messages.success(request, "Request rejected.")
        return redirect("doctor_requests")

    priority = Case(
        When(status=DiseaseRequest.Status.REQUESTED, then=0),
        When(status=DiseaseRequest.Status.IN_PROGRESS, then=1),
        When(status=DiseaseRequest.Status.ADDED, then=2),
        default=3,
        output_field=IntegerField(),
    )
    qs = DiseaseRequest.objects.select_related("user").annotate(priority=priority).order_by("priority", "-created_at")
    return render(request, "doctor/requests.html", {"requests": qs})


# --------------------------------------------------------------------------
# Patient questions
# --------------------------------------------------------------------------
def _questions_for(doctor):
    """Questions addressed to this doctor, or open questions about their diseases / no disease."""
    return Question.objects.filter(
        Q(doctor=doctor)
        | (Q(doctor__isnull=True) & (Q(disease__isnull=True) | Q(disease__doctor=doctor)))
    )


@doctor_required
def questions(request):
    if request.method == "POST":
        if not request.user.is_verified:
            messages.error(request, "Only verified doctors can answer patient questions.")
            return redirect("doctor_verification")
        pk = request.POST.get("question_id", "")
        answer = request.POST.get("answer", "").strip()
        if pk.isdigit() and answer:
            question = _questions_for(request.user).filter(pk=int(pk)).first()
            if question:
                question.answer = answer
                question.status = Question.Status.ANSWERED
                question.answered_at = timezone.now()
                question.doctor = request.user
                question.save()
                messages.success(request, "Your answer was sent to the patient.")
        else:
            messages.error(request, "Please write an answer before sending.")
        return redirect("doctor_questions")

    order = Case(When(status=Question.Status.PENDING, then=0), default=1, output_field=IntegerField())
    qs = _questions_for(request.user).select_related("user", "disease").annotate(prio=order).order_by("prio", "-created_at")
    return render(request, "doctor/questions.html", {"questions": qs})


# --------------------------------------------------------------------------
# Feedback & contributions
# --------------------------------------------------------------------------
@doctor_required
def feedback(request):
    qs = Feedback.objects.filter(Q(disease__doctor=request.user) | Q(story__doctor=request.user)).select_related(
        "user", "disease", "story"
    )
    summary = qs.aggregate(average=Avg("rating"), total=Count("pk"))
    return render(request, "doctor/feedback.html", {"feedback_list": qs, "summary": summary})


@doctor_required
def contributions(request):
    points = total_points(request.user)
    context = {
        "reputation": reputation(points),
        "history": DoctorPoint.objects.filter(doctor=request.user)[:30],
        "top_doctors": leaderboard()[:10],
    }
    return render(request, "doctor/contributions.html", context)
