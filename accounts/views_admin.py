"""Doctor verification (doctor side) and the administrator panel."""
import mimetypes

from django.contrib import messages
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from core.models import Disease, Story

from .decorators import admin_required, doctor_required
from .forms import CredentialForm, ReviewForm
from .models import User

S = User.VerificationStatus


# --------------------------------------------------------------------------
# Doctor onboarding: upload credentials, see the decision
# --------------------------------------------------------------------------
@doctor_required
def doctor_verification(request):
    doctor = User.objects.get(pk=request.user.pk)
    can_submit = doctor.verification_status != S.APPROVED
    form = CredentialForm()
    if request.method == "POST":
        if not can_submit:
            messages.info(request, "Your account is already verified.")
            return redirect("doctor_verification")
        form = CredentialForm(request.POST, request.FILES)
        if form.is_valid():
            if doctor.credential_document:
                doctor.credential_document.delete(save=False)  # drop the old file
            doctor.credential_document = form.cleaned_data["credential_document"]
            doctor.credential_submitted_at = timezone.now()
            doctor.verification_status = S.PENDING
            doctor.save()
            messages.success(request, "Credentials submitted. An administrator will review them shortly.")
            return redirect("doctor_verification")
    return render(request, "doctor/verification.html", {"doctor": doctor, "form": form, "can_submit": can_submit})


# --------------------------------------------------------------------------
# Administrator panel
# --------------------------------------------------------------------------
@admin_required
def dashboard(request):
    doctors = User.objects.filter(role=User.Role.DOCTOR)
    awaiting = doctors.filter(verification_status=S.PENDING).exclude(credential_document="")
    context = {
        "doctor_total": doctors.count(),
        "awaiting_review": awaiting.count(),
        "approved_total": doctors.filter(verification_status=S.APPROVED).count(),
        "rejected_total": doctors.filter(verification_status=S.REJECTED).count(),
        "no_documents": doctors.filter(verification_status=S.PENDING, credential_document="").count(),
        "patient_total": User.objects.filter(role=User.Role.USER).count(),
        "disease_total": Disease.objects.count(),
        "story_total": Story.objects.count(),
        "queue": awaiting.order_by("credential_submitted_at")[:8],
    }
    return render(request, "admin_panel/dashboard.html", context)


@admin_required
def doctors(request):
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()
    qs = User.objects.filter(role=User.Role.DOCTOR).annotate(
        disease_count=Count("diseases", distinct=True), story_count=Count("stories", distinct=True)
    )
    if status in S.values:
        qs = qs.filter(verification_status=status)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(email__icontains=q) | Q(specialization__icontains=q))
    return render(request, "admin_panel/doctors.html", {
        "doctors": qs.order_by("verification_status", "-credential_submitted_at", "name"),
        "status": status, "q": q, "statuses": S.choices,
    })


@admin_required
def doctor_detail(request, pk):
    doctor = get_object_or_404(User, pk=pk, role=User.Role.DOCTOR)
    form = ReviewForm()
    if request.method == "POST":
        form = ReviewForm(request.POST)
        action = request.POST.get("action")
        note = request.POST.get("note", "").strip()
        if form.is_valid():
            if action == "approve":
                if not doctor.credential_document:
                    messages.error(request, "This doctor has not uploaded credentials yet, so they cannot be approved.")
                else:
                    doctor.approve(note)
                    messages.success(request, f"{doctor.name} is now verified and can publish content.")
                    return redirect("admin_doctors")
            elif action == "reject":
                if not note:
                    form.add_error("note", "Please explain why, so the doctor knows what to fix.")
                else:
                    doctor.reject(note)
                    messages.success(request, f"{doctor.name} was rejected. Their content is hidden from patients.")
                    return redirect("admin_doctors")
            elif action == "revoke" and doctor.verification_status == S.APPROVED:
                doctor.reject(note or "Verification was revoked by an administrator.")
                messages.success(request, "Verification revoked.")
                return redirect("admin_doctors")
    context = {
        "doctor": doctor, "form": form,
        "disease_count": doctor.diseases.count(), "story_count": doctor.stories.count(),
    }
    return render(request, "admin_panel/doctor_detail.html", context)


# --------------------------------------------------------------------------
# Private credential download (administrators and the doctor who uploaded it)
# --------------------------------------------------------------------------
def credential_file(request, pk):
    if not request.user.is_authenticated:
        raise Http404
    doctor = get_object_or_404(User, pk=pk, role=User.Role.DOCTOR)
    if not (request.user.is_admin or request.user.pk == doctor.pk):
        raise Http404  # do not reveal that the file exists
    if not doctor.credential_document:
        raise Http404
    content_type = mimetypes.guess_type(doctor.credential_document.name)[0] or "application/octet-stream"
    response = FileResponse(doctor.credential_document.open("rb"), content_type=content_type)
    response["Content-Disposition"] = f'inline; filename="credential-{doctor.pk}.{doctor.credential_document.name.rsplit(".", 1)[-1]}"'
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; sandbox"
    return response
