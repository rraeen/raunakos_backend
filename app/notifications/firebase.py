from pathlib import Path

from app.config.settings import settings
from app.db.repositories.device_tokens import device_tokens_repo
from app.notifications.event_models import OutboundEvent
from app.utils.logging import get_logger

logger = get_logger(__name__)

_firebase_ready = False
_firebase_error: str | None = None


def init_firebase() -> None:
    global _firebase_ready, _firebase_error
    if _firebase_ready:
        return
    if not settings.firebase_enabled:
        _firebase_error = "Firebase disabled by settings"
        return

    cred_path = Path(settings.firebase_credentials_path)
    if not cred_path.is_file():
        _firebase_error = f"Firebase credentials not found: {cred_path}"
        logger.warning("firebase_credentials_missing", path=str(cred_path))
        return

    try:
        import firebase_admin
        from firebase_admin import credentials

        if not firebase_admin._apps:
            cred = credentials.Certificate(str(cred_path))
            firebase_admin.initialize_app(cred)
        _firebase_ready = True
        _firebase_error = None
        logger.info("firebase_initialized", path=str(cred_path))
    except Exception as exc:
        _firebase_error = str(exc)
        logger.exception("firebase_init_failed", error=str(exc))


class FirebaseChannel:
    async def send(self, user_id: str, event: OutboundEvent) -> tuple[bool, str | None]:
        init_firebase()
        if not _firebase_ready:
            return False, _firebase_error or "firebase_not_ready"

        tokens = await device_tokens_repo.list_for_user(user_id)
        if not tokens:
            return False, "no_device_tokens"

        try:
            from firebase_admin import messaging
        except ImportError:
            return False, "firebase-admin not installed"

        data = event.to_fcm_data()
        title = "RaunakOS"
        if event.event_type.value == "reminder":
            title = "Reminder"
        body = event.message[:200]

        success_count = 0
        last_error: str | None = None

        for doc in tokens:
            token = doc.get("fcm_token")
            if not token:
                continue
            message = messaging.Message(
                token=token,
                data=data,
                notification=messaging.Notification(title=title, body=body),
                android=messaging.AndroidConfig(
                    priority="high",
                    notification=messaging.AndroidNotification(
                        sound="default",
                        channel_id="raunakos_default",
                    ),
                ),
            )
            try:
                messaging.send(message)
                success_count += 1
            except Exception as exc:
                last_error = str(exc)
                logger.warning("fcm_send_failed", user_id=user_id, error=last_error)
                err_lower = last_error.lower()
                if "unregistered" in err_lower or "not found" in err_lower:
                    await device_tokens_repo.disable_token(token)

        if success_count == 0:
            return False, last_error or "fcm_send_failed"
        logger.info("fcm_channel_sent", user_id=user_id, count=success_count)
        return True, None
