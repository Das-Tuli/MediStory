"""Followers and private messages between patients and verified doctors (JSON / Fetch API)."""
import json

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.decorators import public_or_user, user_required

from .models import Follow, Message

User = get_user_model()
RATE_LIMIT_PER_MINUTE = 30


def _json_login_required(view):
    """Fetch endpoints answer 401/403 as JSON instead of redirecting to the login page."""

    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Please log in."}, status=401)
        if request.user.role not in ("user", "doctor"):
            return JsonResponse({"error": "Messaging is for patients and doctors."}, status=403)
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    return wrapper


def _partner_ok(me, other):
    """Exactly one patient and one VERIFIED doctor. Doctors may only reach patients who follow them
    or who already wrote to them, so a doctor cannot cold-message strangers."""
    if me.pk == other.pk or not other.is_active:
        return False
    patient, doctor = (me, other) if me.role == "user" else (other, me)
    if patient.role != "user" or doctor.role != "doctor" or not doctor.is_verified:
        return False
    if me.role == "user":
        return True
    return (
        Follow.objects.filter(user=other, doctor=me).exists()
        or Message.objects.filter(sender=other, recipient=me).exists()
    )


def _person(user):
    return {
        "id": user.pk,
        "name": user.name,
        "image": user.image_url,
        "subtitle": user.specialization if user.role == "doctor" else "Patient",
    }


# --------------------------------------------------------------------------
# Follow
# --------------------------------------------------------------------------
@_json_login_required
@require_POST
def follow_toggle(request, pk):
    if request.user.role != "user":
        return JsonResponse({"error": "Only patients can follow doctors."}, status=403)
    doctor = get_object_or_404(User, pk=pk, role="doctor", is_active=True)
    if not doctor.is_verified:
        return JsonResponse({"error": "This doctor is not verified yet."}, status=403)
    follow, created = Follow.objects.get_or_create(user=request.user, doctor=doctor)
    if not created:
        follow.delete()
    return JsonResponse({"following": created, "followers": Follow.objects.filter(doctor=doctor).count()})


# --------------------------------------------------------------------------
# Messages API
# --------------------------------------------------------------------------
@_json_login_required
@require_GET
def conversations(request):
    me = request.user
    rows = Message.objects.filter(Q(sender=me) | Q(recipient=me)).select_related("sender", "recipient").order_by("-id")[:500]
    seen = {}
    for m in rows:
        partner = m.recipient if m.sender_id == me.pk else m.sender
        entry = seen.setdefault(partner.pk, {
            **_person(partner),
            "last": m.body[:80],
            "last_at": m.created_at.isoformat(),
            "unread": 0,
        })
        if m.recipient_id == me.pk and m.read_at is None:
            entry["unread"] += 1
    return JsonResponse({"conversations": list(seen.values())})


@_json_login_required
@require_GET
def thread(request, pk):
    me = request.user
    other = get_object_or_404(User, pk=pk)
    has_history = Message.objects.filter(
        Q(sender=me, recipient=other) | Q(sender=other, recipient=me)
    ).exists()
    if not (has_history or _partner_ok(me, other)):
        return JsonResponse({"error": "You cannot message this person."}, status=403)

    after = request.GET.get("after", "")
    qs = Message.objects.filter(Q(sender=me, recipient=other) | Q(sender=other, recipient=me))
    if after.isdigit():
        qs = qs.filter(pk__gt=int(after))
    messages_list = list(qs.order_by("id")[:200])
    Message.objects.filter(sender=other, recipient=me, read_at__isnull=True).update(read_at=timezone.now())
    return JsonResponse({
        "partner": _person(other),
        "can_send": _partner_ok(me, other),
        "messages": [
            {"id": m.pk, "mine": m.sender_id == me.pk, "body": m.body, "created_at": m.created_at.isoformat()}
            for m in messages_list
        ],
    })


@_json_login_required
@require_POST
def send_message(request, pk):
    me = request.user
    other = get_object_or_404(User, pk=pk)
    if not _partner_ok(me, other):
        return JsonResponse({"error": "You cannot message this person."}, status=403)
    try:
        payload = json.loads(request.body or b"{}")
    except ValueError:
        return JsonResponse({"error": "Invalid request."}, status=400)
    body = str(payload.get("body", "")).strip()
    if not body:
        return JsonResponse({"error": "Write a message first."}, status=400)
    if len(body) > Message.MAX_LENGTH:
        return JsonResponse({"error": f"Messages can be up to {Message.MAX_LENGTH} characters."}, status=400)
    recent = Message.objects.filter(sender=me, created_at__gte=timezone.now() - timezone.timedelta(minutes=1)).count()
    if recent >= RATE_LIMIT_PER_MINUTE:
        return JsonResponse({"error": "You are sending messages too quickly. Please wait a moment."}, status=429)
    m = Message.objects.create(sender=me, recipient=other, body=body)
    return JsonResponse({"id": m.pk, "mine": True, "body": m.body, "created_at": m.created_at.isoformat()}, status=201)


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def messages_page(request):
    from django.shortcuts import redirect

    if not request.user.is_authenticated or request.user.role not in ("user", "doctor"):
        return redirect("home")
    me = request.user
    start = request.GET.get("with", "")
    initial = int(start) if start.isdigit() else ""
    suggestions = []
    if me.role == "doctor":
        suggestions = [f.user for f in Follow.objects.filter(doctor=me).select_related("user")]
    context = {
        "base_template": "doctor/base.html" if me.role == "doctor" else "user/base.html",
        "initial_partner": initial,
        "suggestions": suggestions,
        "follower_count": Follow.objects.filter(doctor=me).count() if me.role == "doctor" else None,
    }
    return render(request, "social/messages.html", context)


@public_or_user
def doctors_directory(request):
    q = request.GET.get("q", "").strip()
    qs = User.objects.filter(role="doctor", is_verified=True, is_active=True).annotate(
        follower_count=Count("followers", distinct=True)
    )
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(specialization__icontains=q))
    followed = set(Follow.objects.filter(user_id=request.user.pk).values_list("doctor_id", flat=True))
    doctors = list(qs.order_by("name"))
    for d in doctors:
        d.is_followed = d.pk in followed
    return render(request, "user/doctors.html", {"doctors": doctors, "q": q})
