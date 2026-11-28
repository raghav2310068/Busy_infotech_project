"""Admin registrations for editorial models."""

from django.contrib import admin

from .models import Article, ArticleComment, ArticleEvent, ArticleRevision, Section, SectionAssignment


class SectionAssignmentInline(admin.TabularInline):
    model = SectionAssignment
    fk_name = "section"
    extra = 0


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("name", "owning_editor", "is_archived", "updated_at")
    list_filter = ("is_archived",)
    search_fields = ("name", "description")
    inlines = [SectionAssignmentInline]


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "section", "author", "status", "scheduled_for", "published_at", "updated_at")
    list_filter = ("status", "section")
    search_fields = ("title", "body", "author__full_name", "author__email")


@admin.register(ArticleRevision)
class ArticleRevisionAdmin(admin.ModelAdmin):
    list_display = ("article", "revision_number", "created_by", "status", "updated_at")
    list_filter = ("status",)


class ReadOnlyTimelineAdmin(admin.ModelAdmin):
    """Ensure append-only history records cannot be edited or deleted via Django Admin."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ArticleEvent)
class ArticleEventAdmin(ReadOnlyTimelineAdmin):
    list_display = ("article", "event_type", "actor", "old_status", "new_status", "created_at")
    list_filter = ("event_type",)


@admin.register(ArticleComment)
class ArticleCommentAdmin(ReadOnlyTimelineAdmin):
    list_display = ("article", "author", "created_at")
