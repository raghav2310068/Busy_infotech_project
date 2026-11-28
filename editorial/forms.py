"""Forms for section management, writer assignments, articles, revisions, and comments."""

from django import forms
from django.core.exceptions import ValidationError

from accounts.forms import INPUT_CLASS
from accounts.models import User

from .models import Article, ArticleComment, ArticleRevision, Section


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


class AssignArticleWriterForm(forms.Form):
    """Choose an existing section writer for one of an article's two writer slots."""

    writer = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label="Assign writer",
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
    )

    def __init__(self, *args, article: Article, **kwargs):
        super().__init__(*args, **kwargs)
        assigned_ids = article.writer_assignments.values_list("writer_id", flat=True)
        eligible_ids = article.section.assignments.values_list("writer_id", flat=True)
        self.fields["writer"].queryset = (
            User.objects.filter(role=User.Role.WRITER, id__in=eligible_ids)
            .exclude(id__in=assigned_ids)
            .exclude(id=article.author_id)
            .order_by("full_name", "email")
        )


class ArticleCreateForm(forms.ModelForm):
    """Form for drafting a new article inside an allowed section."""

    class Meta:
        model = Article
        fields = ("section", "title", "body")
        widgets = {
            "section": forms.Select(attrs={"class": INPUT_CLASS}),
            "title": forms.TextInput(
                attrs={"placeholder": "Headline for your piece", "class": INPUT_CLASS}
            ),
            "body": forms.Textarea(
                attrs={
                    "rows": 12,
                    "placeholder": "Write the article body here...",
                    "class": f"{INPUT_CLASS} leading-relaxed",
                }
            ),
        }

    def __init__(self, *args, allowed_sections, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["section"].queryset = allowed_sections


class ArticleEditForm(forms.ModelForm):
    """Form for editing an article's title and body."""

    class Meta:
        model = Article
        fields = ("title", "body")
        widgets = {
            "title": forms.TextInput(
                attrs={"placeholder": "Headline for your piece", "class": INPUT_CLASS}
            ),
            "body": forms.Textarea(
                attrs={
                    "rows": 12,
                    "placeholder": "Write the article body here...",
                    "class": f"{INPUT_CLASS} leading-relaxed",
                }
            ),
        }


class RevisionForm(forms.ModelForm):
    """Form for opening or editing a post-publish revision."""

    class Meta:
        model = ArticleRevision
        fields = ("title", "body")
        widgets = {
            "title": forms.TextInput(attrs={"class": INPUT_CLASS}),
            "body": forms.Textarea(
                attrs={"rows": 12, "class": f"{INPUT_CLASS} leading-relaxed"}
            ),
        }


class ScheduleForm(forms.Form):
    """Form for scheduling an Approved article or revision."""

    scheduled_for = forms.DateTimeField(
        label="Publish date & time",
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local", "class": INPUT_CLASS},
            format="%Y-%m-%dT%H:%M",
        ),
    )


class ArticleCommentForm(forms.ModelForm):
    """Form for appending a comment to an article's immutable timeline."""

    class Meta:
        model = ArticleComment
        fields = ("body",)
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Leave an editorial note or response...",
                    "class": INPUT_CLASS,
                }
            )
        }
        labels = {"body": "Add comment"}
