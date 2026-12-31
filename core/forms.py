from django import forms

from .forms_base import TailwindFormMixin
from .models import CATEGORIES, Disease, DiseaseRequest, Question, Scene, Story
from .sniff import IMAGE_MAX_BYTES, VIDEO_MAX_BYTES
from .uploads import SafeImageField, SafeVideoField


class DiseaseForm(TailwindFormMixin, forms.ModelForm):
    category = forms.ChoiceField(choices=[("", "Select a category")] + [(c, c) for c in CATEGORIES])
    image = SafeImageField(required=False, prefix="disease", label="Disease image")

    class Meta:
        model = Disease
        fields = [
            "name", "category", "description", "symptoms", "causes",
            "risk_factors", "prevention", "treatment", "image",
        ]
        labels = {"risk_factors": "Risk factors"}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "symptoms": forms.Textarea(attrs={"rows": 3}),
            "causes": forms.Textarea(attrs={"rows": 3}),
            "risk_factors": forms.Textarea(attrs={"rows": 3}),
            "prevention": forms.Textarea(attrs={"rows": 3}),
            "treatment": forms.Textarea(attrs={"rows": 3}),
        }


class StoryForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = Story
        fields = ["disease", "title", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, doctor=None, **kwargs):
        super().__init__(*args, **kwargs)
        # A doctor can only attach a story to a disease they added themselves.
        diseases = Disease.objects.filter(doctor=doctor) if doctor is not None else Disease.objects.none()
        self.fields["disease"].queryset = diseases
        self.fields["disease"].empty_label = "Select a disease"


class SceneForm(TailwindFormMixin, forms.ModelForm):
    image = SafeImageField(required=False, prefix="scene", label="Image (optional)",
                           help_text="Up to 5 MB. JPG, PNG, WEBP, GIF, BMP or AVIF.")
    video = SafeVideoField(required=False, prefix="scene_video", label="Video (optional)",
                           help_text="Up to 100 MB. MP4, WebM, OGG or MOV.")
    remove_image = forms.BooleanField(required=False, label="Remove the current image")
    remove_video = forms.BooleanField(required=False, label="Remove the current video")

    class Meta:
        model = Scene
        fields = ["title", "narration", "medical_explanation", "image", "video"]
        labels = {
            "title": "Scene title",
            "narration": "Full story (optional)",
            "medical_explanation": "Medical explanation (optional)",
        }
        widgets = {
            "narration": forms.Textarea(attrs={"rows": 4, "placeholder": "Tell this scene in plain, everyday language..."}),
            "medical_explanation": forms.Textarea(attrs={"rows": 3, "placeholder": "Explain the medical meaning behind this scene..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The browser checks the same limits before uploading (see doctor/scene_form.html).
        self.fields["image"].widget.attrs["data-max-bytes"] = IMAGE_MAX_BYTES
        self.fields["video"].widget.attrs["data-max-bytes"] = VIDEO_MAX_BYTES
        for name in ("image", "video"):
            if not getattr(self.instance, name):
                del self.fields[f"remove_{name}"]


class DiseaseRequestForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = DiseaseRequest
        fields = ["disease_name", "reason"]
        labels = {"disease_name": "Disease name", "reason": "Why would this help you? (optional)"}
        widgets = {"reason": forms.Textarea(attrs={"rows": 3})}


class QuestionForm(TailwindFormMixin, forms.ModelForm):
    class Meta:
        model = Question
        fields = ["disease", "question"]
        labels = {"disease": "Related disease (optional)", "question": "Your question"}
        widgets = {"question": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["disease"].queryset = Disease.objects.filter(doctor__is_verified=True).order_by("name")
        self.fields["disease"].required = False
        self.fields["disease"].empty_label = "Not about a specific disease"


class AnswerForm(TailwindFormMixin, forms.Form):
    question_id = forms.IntegerField(widget=forms.HiddenInput)
    answer = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), label="Your answer")
