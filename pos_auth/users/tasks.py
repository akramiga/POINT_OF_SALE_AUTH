from celery import shared_task
from django.contrib.auth import get_user_model
from django.conf import settings
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_invite_task(self, user_id, initial_password=None):
    """
    invite task. In production send an email with a secure setpassword link or temporary password.
    for now it logs or prints since we might not have email configured.
    """
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        logger.error("Invite task: user %s not found", user_id)
        return {"status": "user_not_found", "user_id": user_id}

    # NOTE: Do NOT send plaintext passwords in production.
    message = f"Account created for {user.email}. Login: {user.email}"
    if initial_password:
        message += f" Temp password: {initial_password} (use password-reset to change)"
    # not yet  configured email backend, for now we just log.
    logger.info("INVITE: %s", message)
    return {"status": "queued", "email": user.email}
