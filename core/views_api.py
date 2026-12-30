"""Small HTMX endpoints: like and bookmark toggles. Each returns the updated button as HTML."""
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .models import Bookmark, Disease, Like, Story
from .services import POINTS_LIKE, record_points, remove_points


def _patients_only(request):
    user = request.user
    return user.is_authenticated and user.role == "user"


def _login_needed(request):
    response = HttpResponse("Please log in as a user to do this.", status=403)
    if not request.user.is_authenticated:
        response["HX-Redirect"] = "/#login"
    return response


@require_POST
def like_toggle(request, kind, pk):
    if not _patients_only(request):
        return _login_needed(request)
    if kind not in ("disease", "story"):
        raise Http404
    obj = get_object_or_404(Disease if kind == "disease" else Story, pk=pk, doctor__is_verified=True)

    like, created = Like.objects.get_or_create(user=request.user, **{kind: obj})
    if created:
        record_points(obj.doctor, obj.pk, f"{kind}_like", POINTS_LIKE)
    else:
        like.delete()
        remove_points(obj.doctor, obj.pk, f"{kind}_like")

    context = {
        "kind": kind,
        "pk": obj.pk,
        "liked": created,
        "count": Like.objects.filter(**{kind: obj}).count(),
    }
    return render(request, "components/_like_button.html", context)


@require_POST
def bookmark_toggle(request, pk):
    if not _patients_only(request):
        return _login_needed(request)
    story = get_object_or_404(Story, pk=pk, doctor__is_verified=True)

    bookmark, created = Bookmark.objects.get_or_create(user=request.user, story=story)
    if not created:
        bookmark.delete()

    # On the "Saved stories" page the whole card disappears once it is un-saved.
    if request.POST.get("mode") == "remove":
        return HttpResponse("")

    return render(
        request,
        "components/_bookmark_button.html",
        {"story": story, "bookmarked": created, "mode": request.POST.get("mode", "")},
    )
