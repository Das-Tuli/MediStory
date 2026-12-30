from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


def role_required(role, login_message, wrong_role_message):
    """Allow a view only for logged-in accounts with the given role.

    Wrong-role visitors are sent to "home", which forwards them to the panel that
    matches their own role (so two guards can never bounce a user back and forth).
    """

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, login_message)
                return redirect("home")
            if request.user.role != role:
                messages.error(request, wrong_role_message)
                return redirect("home")
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


user_required = role_required(
    "user",
    "Please login to access the User Panel.",
    "Doctors should access the Doctor Dashboard.",
)

doctor_required = role_required(
    "doctor",
    "Please login to access the Doctor Panel.",
    "Unauthorized access. Normal users cannot access Doctor Panel functions.",
)


admin_required = role_required(
    "admin",
    "Please login to access the Administrator Panel.",
    "Unauthorized access. Only administrators can open the Administrator Panel.",
)


def verified_doctor_required(view):
    """Doctors may only publish or edit medical content once an administrator has approved them."""

    @doctor_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_verified:
            messages.error(
                request,
                "Your doctor account is not verified yet. Submit your credentials and wait for an administrator's approval before publishing.",
            )
            return redirect("doctor_verification")
        return view(request, *args, **kwargs)

    return wrapper


def public_or_user(view):
    """Guests may read. Any action (POST) needs a user account."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            if request.method == "POST":
                return redirect(f"/?next={request.path}#login")
        elif request.user.role != "user":
            return redirect("home")
        return view(request, *args, **kwargs)

    return wrapper
