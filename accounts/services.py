"""Account workflows requiring newsroom role checks."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import EditorPromotionApproval, EditorPromotionRequest, Notification, User


@transaction.atomic
def request_editor_promotion(*, actor: User, writer: User) -> EditorPromotionRequest:
    """Start a promotion request, recording the requesting editor as approval one."""
    if not actor.is_authenticated or not actor.is_editor:
        raise PermissionDenied("Only editors can request an editor promotion.")
    if not writer.is_writer:
        raise ValidationError("Only writer accounts can be promoted to editor.")
    try:
        promotion = EditorPromotionRequest.objects.create(writer=writer, requested_by=actor)
    except IntegrityError as exc:
        raise ValidationError("This writer already has a pending promotion request.") from exc
    EditorPromotionApproval.objects.create(promotion_request=promotion, editor=actor)
    Notification.objects.create(
        recipient=writer,
        message=f"An editor requested your promotion to editor. Two editors must approve it.",
        url="",
    )
    return promotion


@transaction.atomic
def approve_editor_promotion(*, actor: User, promotion: EditorPromotionRequest) -> bool:
    """Record a second distinct editor approval and promote the writer when quorum is met."""
    if not actor.is_authenticated or not actor.is_editor:
        raise PermissionDenied("Only editors can approve an editor promotion.")
    locked = EditorPromotionRequest.objects.select_for_update().select_related("writer", "requested_by").get(pk=promotion.pk)
    if locked.status != EditorPromotionRequest.Status.PENDING:
        raise ValidationError("This promotion request is no longer pending.")
    if locked.requested_by_id == actor.pk:
        raise ValidationError("A different editor must provide the second approval.")
    if EditorPromotionApproval.objects.filter(promotion_request=locked, editor=actor).exists():
        raise ValidationError("You have already approved this request.")
    if not locked.writer.is_writer:
        raise ValidationError("This account is no longer a writer.")

    EditorPromotionApproval.objects.create(promotion_request=locked, editor=actor)
    if locked.approvals.count() < 2:
        return False

    locked.writer.role = User.Role.EDITOR
    locked.writer.save(update_fields=["role"])
    locked.status = EditorPromotionRequest.Status.APPROVED
    locked.approved_at = timezone.now()
    locked.save(update_fields=["status", "approved_at"])
    notices = [
        Notification(
            recipient=locked.writer,
            message="Your account has been promoted to editor with approval from two editors.",
            url="/team/",
        )
    ]
    for editor_id in {locked.requested_by_id, actor.pk}:
        notices.append(
            Notification(
                recipient_id=editor_id,
                message=f"{locked.writer.full_name} has been promoted to editor with two approvals.",
                url="/team/",
            )
        )
    Notification.objects.bulk_create(notices)
    return True
