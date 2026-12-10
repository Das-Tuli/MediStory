from django.conf import settings


def medistory(request):
    """Values every template needs: the Tailwind mode, saved-story count, doctor badge."""
    context = {"TAILWIND_CDN": settings.TAILWIND_CDN}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        from .models import Bookmark
        from .services import reputation, total_points

        if user.role in ("user", "doctor"):
            from .models import Message

            context["unread_messages"] = Message.objects.filter(recipient=user, read_at__isnull=True).count()
        if user.role == "user":
            context["saved_count"] = Bookmark.objects.filter(user=user).count()
        elif user.role == "doctor":
            context["reputation"] = reputation(total_points(user))
    return context
