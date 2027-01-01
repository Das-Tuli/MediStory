from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.templatetags.static import static
from django.utils import timezone


def private_storage():
    import os
    from django.conf import settings
    from django.core.files.storage import FileSystemStorage

    if os.environ.get("CLOUDINARY_URL"):
        from core.storage import HybridCloudinaryStorage

        return HybridCloudinaryStorage()
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """One account table for patients ("user") and doctors, told apart by `role`.

    This replaces the PHP app's separate `users` and `doctors` tables.
    """

    class Role(models.TextChoices):
        USER = "user", "Patient / User"
        DOCTOR = "doctor", "Doctor"
        ADMIN = "admin", "Administrator"

    username = None
    email = models.EmailField("email address", max_length=150, unique=True)
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER, db_index=True)
    profile_image = models.FileField(upload_to="profiles/", blank=True)

    # Doctor-only fields (blank for patients)
    specialization = models.CharField(max_length=100, blank=True)
    qualification = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)

    # Doctor verification (admin reviews credentials before content is visible to patients)
    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    verification_status = models.CharField(
        max_length=10, choices=VerificationStatus.choices, default=VerificationStatus.PENDING, db_index=True
    )
    is_verified = models.BooleanField(default=False, editable=False, db_index=True)
    credential_document = models.FileField(upload_to="credentials/", storage=private_storage, blank=True)
    credential_submitted_at = models.DateTimeField(null=True, blank=True)
    verification_note = models.TextField(blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    objects = UserManager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} <{self.email}>"

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        # is_verified always mirrors the status, and only doctors can be verified.
        self.is_verified = self.role == self.Role.DOCTOR and self.verification_status == self.VerificationStatus.APPROVED
        super().save(*args, **kwargs)

    def approve(self, note=""):
        self.verification_status = self.VerificationStatus.APPROVED
        self.verification_note = note
        self.verified_at = timezone.now()
        self.save()

    def reject(self, note):
        self.verification_status = self.VerificationStatus.REJECTED
        self.verification_note = note
        self.verified_at = None
        self.save()

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_doctor(self):
        return self.role == self.Role.DOCTOR

    @property
    def is_patient(self):
        return self.role == self.Role.USER

    @property
    def initials(self):
        return (self.name or "?")[:2].upper()

    @property
    def image_url(self):
        if self.profile_image:
            return self.profile_image.url
        return static("images/default_doctor.png" if self.is_doctor else "images/default_user.png")
