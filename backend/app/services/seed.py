from datetime import UTC, datetime

from app.config import get_settings
from app.core.security import hash_password
from app.logging_setup import get_logger
from app.models import USERS

log = get_logger(__name__)


async def seed_admin_user(db) -> bool:
    """Cria o usuário administrador inicial se a coleção users estiver vazia."""
    settings = get_settings()
    if await db[USERS].count_documents({}) > 0:
        return False
    if not settings.admin_email or not settings.admin_password:
        log.warning("seed_admin_skipped", reason="ADMIN_EMAIL/ADMIN_PASSWORD não definidos")
        return False
    await db[USERS].insert_one(
        {
            "email": settings.admin_email.lower(),
            "name": "Engineering Manager",
            "password_hash": hash_password(settings.admin_password),
            "created_at": datetime.now(UTC),
        }
    )
    log.info("seed_admin_created", email=settings.admin_email)
    return True
