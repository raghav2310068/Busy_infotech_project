"""Admin configuration for email-based newsroom users."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import EditorPromotionApproval, EditorPromotionRequest, Notification, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("email",)
    list_display = ("email", "full_name", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("email", "full_name")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile & Role", {"fields": ("full_name", "role")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "full_name", "role", "password1", "password2"),
            },
        ),
    )


@admin.register(EditorPromotionRequest)
class EditorPromotionRequestAdmin(admin.ModelAdmin):
    list_display = ("writer", "requested_by", "status", "created_at", "approved_at")
    list_filter = ("status",)
    readonly_fields = ("created_at", "approved_at")


@admin.register(EditorPromotionApproval)
class EditorPromotionApprovalAdmin(admin.ModelAdmin):
    list_display = ("promotion_request", "editor", "approved_at")
    readonly_fields = ("approved_at",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "message", "created_at", "read_at")
    readonly_fields = ("created_at", "read_at")
