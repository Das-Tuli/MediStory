from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.core.exceptions import ValidationError

from core.forms_base import TailwindFormMixin
from core.uploads import SafeDocumentField, SafeImageField

from .models import User


PASSWORD_HELP = "Use at least 8 characters with 1 uppercase letter, 1 lowercase letter, and 1 number."


def _validate_strong_password(password):
    errors = []
    if len(password) < 8:
        errors.append("at least 8 characters")
    if not any(c.isupper() for c in password):
        errors.append("an uppercase letter")
    if not any(c.islower() for c in password):
        errors.append("a lowercase letter")
    if not any(c.isdigit() for c in password):
        errors.append("a number")
    if errors:
        raise ValidationError("Password must include " + ", ".join(errors) + ".")


class RegisterForm(TailwindFormMixin, forms.Form):
    role = forms.ChoiceField(
        choices=[("user", "User"), ("doctor", "Doctor")],
        widget=forms.HiddenInput,
        initial="user",
    )
    name = forms.CharField(max_length=100, label="Full name")
    email = forms.EmailField(max_length=150, label="Email address")
    password = forms.CharField(
        min_length=8,
        strip=False,
        widget=forms.PasswordInput,
        help_text=PASSWORD_HELP,
        error_messages={"min_length": "Password must be at least 8 characters long."},
    )
    confirm_password = forms.CharField(strip=False, widget=forms.PasswordInput, label="Confirm password")
    specialization = forms.CharField(max_length=100, required=False)
    qualification = forms.CharField(max_length=100, required=False)
    bio = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def clean_password(self):
        pw = self.cleaned_data["password"]
        _validate_strong_password(pw)
        return pw

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        local, _, domain = email.partition("@")
        domain_name = domain.split(".")[0] if domain else ""
        if local.isdigit() or len(domain_name) < 2 or domain in {"test.com", "fake.com", "invalid.com"}:
            raise ValidationError("Please enter a real email address (e.g., name@gmail.com).")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        data = super().clean()
        if data.get("password") and data.get("confirm_password") and data["password"] != data["confirm_password"]:
            self.add_error("confirm_password", "Passwords do not match.")
        if data.get("role") == "doctor":
            for field, label in (("specialization", "Specialization"), ("qualification", "Qualification")):
                if not data.get(field, "").strip():
                    self.add_error(field, f"{label} is required for doctor accounts.")
        return data

    def save(self):
        d = self.cleaned_data
        is_doctor = d["role"] == "doctor"
        return User.objects.create_user(
            email=d["email"],
            password=d["password"],
            name=d["name"].strip(),
            role=User.Role.DOCTOR if is_doctor else User.Role.USER,
            specialization=d.get("specialization", "").strip() if is_doctor else "",
            qualification=d.get("qualification", "").strip() if is_doctor else "",
            bio=d.get("bio", "").strip() if is_doctor else "",
        )


class UserProfileForm(TailwindFormMixin, forms.ModelForm):
    profile_image = SafeImageField(required=False, prefix="user", label="Profile photo")

    class Meta:
        model = User
        fields = ["name", "profile_image"]
        labels = {"name": "Full name"}


class DoctorProfileForm(TailwindFormMixin, forms.ModelForm):
    profile_image = SafeImageField(required=False, prefix="doctor", label="Profile photo")

    class Meta:
        model = User
        fields = ["name", "specialization", "qualification", "bio", "profile_image"]
        labels = {"name": "Full name"}
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["specialization"].required = True
        self.fields["qualification"].required = True


class ChangePasswordForm(TailwindFormMixin, forms.Form):
    current_password = forms.CharField(strip=False, widget=forms.PasswordInput)
    new_password = forms.CharField(
        min_length=8,
        strip=False,
        widget=forms.PasswordInput,
        help_text=PASSWORD_HELP,
        error_messages={"min_length": "New password must be at least 8 characters."},
    )
    confirm_password = forms.CharField(strip=False, widget=forms.PasswordInput, label="Confirm new password")

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        value = self.cleaned_data["current_password"]
        if not self.user.check_password(value):
            raise ValidationError("Current password is incorrect.")
        return value

    def clean_new_password(self):
        pw = self.cleaned_data["new_password"]
        _validate_strong_password(pw)
        return pw

    def clean(self):
        data = super().clean()
        if data.get("new_password") and data.get("confirm_password") and data["new_password"] != data["confirm_password"]:
            self.add_error("confirm_password", "New passwords do not match.")
        return data


# --- Django admin forms (the default ones assume a `username` field) --------
class AdminUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "name", "role")


class AdminUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


class CredentialForm(TailwindFormMixin, forms.Form):
    credential_document = SafeDocumentField(
        label="Medical licence or degree certificate",
        help_text="PDF, JPG, PNG or WEBP, up to 8 MB. Only you and the administrators can open it.",
    )


class ReviewForm(TailwindFormMixin, forms.Form):
    note = forms.CharField(
        required=False, label="Note to the doctor",
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Required when rejecting. The doctor will see this message.",
    )
