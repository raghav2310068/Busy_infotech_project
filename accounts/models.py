"""Custom User model with email login and editorial roles."""

from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q


class UserManager(BaseUserManager):
    """Manager for email-authenticated User accounts."""

    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        """Create and save a standard user (defaults to writer role)."""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("role", User.Role.WRITER)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        """Create and save a superuser (defaults to admin role)."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Newsroom user authenticating by email with an explicit editor, writer, or admin role."""

    class Role(models.TextChoices):
        EDITOR = "editor", "Editor"
        WRITER = "writer", "Writer"
        ADMIN = "admin", "Admin"

    username = None
    first_name = None
    last_name = None

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.WRITER,
        db_index=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    class Meta:
        ordering = ["full_name", "email"]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.get_role_display()})"

    @property
    def is_editor(self) -> bool:
        """Return True when this user holds the editor role."""
        return self.role == self.Role.EDITOR

    @property
    def is_writer(self) -> bool:
        """Return True when this user holds the writer role."""
        return self.role == self.Role.WRITER

    @property
    def is_admin(self) -> bool:
        """Return True when this user holds the admin role."""
        return self.role == self.Role.ADMIN


class EditorPromotionRequest(models.Model):
    """A writer promotion requiring approval from two distinct editors."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"

    writer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="promotion_requests")
    requested_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="promotion_requests_created")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["writer"], condition=Q(status="pending"), name="one_pending_editor_promotion_per_writer"
            )
        ]

    def __str__(self) -> str:
        return f"Promote {self.writer} ({self.status})"


class EditorPromotionApproval(models.Model):
    """One distinct editor's approval for a promotion request."""

    promotion_request = models.ForeignKey(EditorPromotionRequest, on_delete=models.CASCADE, related_name="approvals")
    editor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="editor_promotion_approvals")
    approved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["promotion_request", "editor"], name="unique_editor_promotion_approval")
        ]


class Notification(models.Model):
    """Persistent in-app notification for a newsroom user."""

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    url = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
