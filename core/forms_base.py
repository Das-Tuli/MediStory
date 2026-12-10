"""Shared Tailwind styling for Django form widgets."""
from django import forms

INPUT_CLASS = (
    "block w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm text-slate-800 "
    "placeholder-slate-500 shadow-sm focus:border-accent-400 focus:outline-none focus:ring-2 focus:ring-accent-200"
)
FILE_CLASS = (
    "block w-full rounded-xl border border-dashed border-slate-300 bg-white px-3 py-2 text-sm text-slate-600 "
    "file:mr-3 file:rounded-lg file:border-0 file:bg-accent-50 file:px-3 file:py-1.5 file:text-sm "
    "file:font-medium file:text-accent-600"
)


class TailwindFormMixin:
    """Put this BEFORE forms.Form / forms.ModelForm in the bases."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if field.help_text:
                widget.attrs["aria-describedby"] = f"id_{name}_help"
            if isinstance(widget, (forms.CheckboxInput, forms.HiddenInput)):
                continue
            css = FILE_CLASS if isinstance(widget, forms.FileInput) else INPUT_CLASS
            existing = widget.attrs.get("class", "")
            if css not in existing:
                widget.attrs["class"] = f"{existing} {css}".strip()

    def full_clean(self):
        """After validation, mark invalid fields for screen readers (aria-invalid + link to the error text).

        This runs after validation on purpose: reading `self.errors` inside __init__ would validate
        too early, before subclasses finish configuring their fields."""
        super().full_clean()
        if self.is_bound:
            for name in (self._errors or {}):
                field = self.fields.get(name)
                if field is None or isinstance(field.widget, forms.HiddenInput):
                    continue
                attrs = field.widget.attrs
                attrs["aria-invalid"] = "true"
                existing = attrs.get("aria-describedby", "")
                attrs["aria-describedby"] = f"{existing} id_{name}_error".strip()
