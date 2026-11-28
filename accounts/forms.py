"""Forms for email authentication and writer registration."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User

INPUT_CLASS = (
    "w-full rounded-lg border border-stone-300 bg-white px-4 py-2.5 text-base "
    "text-stone-900 placeholder-stone-400 shadow-sm focus:border-stone-900 "
    "focus:outline-none focus:ring-2 focus:ring-stone-900/10"
)


class EmailLoginForm(AuthenticationForm):
    """Login form using email address and password."""

    username = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={
                "autofocus": True,
                "autocomplete": "email",
                "placeholder": "editor@newsroom.test",
                "class": INPUT_CLASS,
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "placeholder": "Enter your password",
                "class": INPUT_CLASS,
            }
        ),
    )


class WriterSignupForm(UserCreationForm):
    """Self-registration form that strictly assigns the Writer role on the server."""

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={"placeholder": "Alex Rivera", "class": INPUT_CLASS}
        ),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={"placeholder": "alex@newsroom.test", "class": INPUT_CLASS}
        )
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"placeholder": "At least 8 characters", "class": INPUT_CLASS}
        ),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={"placeholder": "Repeat password", "class": INPUT_CLASS}
        ),
    )

    class Meta:
        model = User
        fields = ("full_name", "email")

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=False)
        # Never trust client-supplied roles on self-registration.
        user.role = User.Role.WRITER
        if commit:
            user.save()
        return user
