from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.templatetags.static import static

CATEGORIES = [
    "Cardiovascular",
    "Endocrine",
    "Respiratory",
    "Neurological",
    "Infectious",
    "Digestive",
    "Mental Health",
    "Other",
]


class Disease(models.Model):
    doctor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="diseases")
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=50)
    description = models.TextField()
    symptoms = models.TextField()
    causes = models.TextField()
    risk_factors = models.TextField(blank=True)
    prevention = models.TextField()
    treatment = models.TextField()
    image = models.FileField(upload_to="diseases/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def image_url(self):
        return self.image.url if self.image else static("images/default_disease.png")


class Story(models.Model):
    doctor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stories")
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE, related_name="stories")
    title = models.CharField(max_length=200)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "stories"

    def __str__(self):
        return self.title


class Scene(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name="scenes")
    scene_number = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=200)
    # Legacy text: no longer on the scene form, kept so older scenes lose nothing.
    narration = models.TextField(blank=True)
    medical_explanation = models.TextField(blank=True)
    image = models.FileField(upload_to="scenes/", blank=True)
    video = models.FileField(upload_to="scenes/", blank=True)
    image_alt = models.CharField(max_length=250, blank=True, help_text="Describe the picture for people who cannot see it.")
    captions = models.FileField(upload_to="scenes/", blank=True)
    scene_order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scene_order", "scene_number", "id"]

    def __str__(self):
        return f"{self.story.title} / Scene {self.scene_order}: {self.title}"

    @property
    def image_url(self):
        return self.image.url if self.image else ""


class Like(models.Model):
    """A patient likes a disease OR a story (exactly one of the two is set)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes")
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE, null=True, blank=True, related_name="likes")
    story = models.ForeignKey(Story, on_delete=models.CASCADE, null=True, blank=True, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "disease"], name="unique_disease_like"),
            models.UniqueConstraint(fields=["user", "story"], name="unique_story_like"),
        ]


class Feedback(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feedback")
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE, null=True, blank=True, related_name="feedback")
    story = models.ForeignKey(Story, on_delete=models.CASCADE, null=True, blank=True, related_name="feedback")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "feedback"
        constraints = [
            models.UniqueConstraint(fields=["user", "disease"], name="unique_disease_feedback"),
            models.UniqueConstraint(fields=["user", "story"], name="unique_story_feedback"),
        ]


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookmarks")
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name="bookmarks")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "story"], name="unique_bookmark")]


class DiseaseRequest(models.Model):
    class Status(models.TextChoices):
        REQUESTED = "Requested", "Requested"
        IN_PROGRESS = "In Progress", "In Progress"
        ADDED = "Added", "Added"
        REJECTED = "Rejected", "Rejected"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="disease_requests")
    disease_name = models.CharField(max_length=150)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.disease_name


class Question(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        ANSWERED = "Answered", "Answered"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="questions")
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="answered_questions",
    )
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE, null=True, blank=True, related_name="questions")
    question = models.TextField()
    answer = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.question[:60]


class DoctorPoint(models.Model):
    """Internal contribution points. Doctors only ever see their badge, not the numbers."""

    ACTION_LABELS = {
        "disease_created": "Added a disease",
        "story_created": "Created a story",
        "scene_created": "Added a scene",
        "disease_like": "A user liked your disease",
        "story_like": "A user liked your story",
        "five_star_feedback": "Received 5-star feedback",
    }

    doctor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="point_events")
    related_content_id = models.PositiveIntegerField(null=True, blank=True)
    action_type = models.CharField(max_length=40)
    points = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    @property
    def label(self):
        return self.ACTION_LABELS.get(self.action_type, self.action_type.replace("_", " ").capitalize())


class Follow(models.Model):
    """A patient follows a doctor. The (user, doctor) pair is unique, like a composite key."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="following")
    doctor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="followers")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "doctor"], name="unique_follow_pair")]


class Message(models.Model):
    """A private message between one patient and one doctor."""

    MAX_LENGTH = 2000

    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="received_messages")
    body = models.TextField(max_length=MAX_LENGTH)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["id"]
        indexes = [
            models.Index(fields=["sender", "recipient", "id"]),
            models.Index(fields=["recipient", "read_at"]),
        ]
