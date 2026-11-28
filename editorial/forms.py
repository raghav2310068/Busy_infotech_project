"""Forms for section management and writer assignments."""

from django import forms
from django.core.exceptions import ValidationError

from accounts.forms import INPUT_CLASS
from accounts.models import User

from .models import Section


class SectionForm(forms.ModelForm):
    """Form for creating or editing a newsroom section."""

    owning_editor = forms.ModelChoiceField(
        queryset=User.objects.filter(role=User.Role.EDITOR).order_by("full_name"),
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
    )

    class Meta:
        model = Section
        fields = ("name", "description", "owning_editor")
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": "e.g., Politics", "class": INPUT_CLASS}
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Coverage scope and editorial notes...",
                    "class": INPUT_CLASS,
                }
            ),
        }

    def clean_owning_editor(self) -> User:
        editor = self.cleaned_data["owning_editor"]
        if not editor.is_editor:
            raise ValidationError("Owning editor must have the editor role.")
        return editor


class AssignWriterForm(forms.Form):
    """Form for assigning an unassigned writer to a section."""

    writer = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label="Assign writer",
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
    )

    def __init__(self, *args, section: Section, **kwargs):
        super().__init__(*args, **kwargs)
        assigned_ids = section.assignments.values_list("writer_id", flat=True)
        self.fields["writer"].queryset = (
            User.objects.filter(role=User.Role.WRITER)
            .exclude(id__in=assigned_ids)
            .order_by("full_name", "email")
        )
