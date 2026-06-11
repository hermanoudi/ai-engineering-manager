import hashlib
import secrets

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.config import get_settings
from app.logging_setup import get_logger
from app.observability import WEBHOOK_ERRORS_TOTAL, WEBHOOK_EVENTS_TOTAL
from app.services.rabbit import publish_gitlab_event

log = get_logger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

SUPPORTED_EVENT_KINDS = {"push", "merge_request", "note"}


@router.post("/gitlab", status_code=status.HTTP_202_ACCEPTED)
async def gitlab_webhook(request: Request) -> Response:
    settings = get_settings()

    token = request.headers.get("X-Gitlab-Token", "")
    if not token or not secrets.compare_digest(token, settings.gitlab_webhook_secret):
        WEBHOOK_ERRORS_TOTAL.labels(status_code="401").inc()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="X-Gitlab-Token inválido ou ausente"
        )

    try:
        payload = await request.json()
    except Exception as exc:
        WEBHOOK_ERRORS_TOTAL.labels(status_code="422").inc()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="JSON inválido"
        ) from exc

    if not isinstance(payload, dict) or "object_kind" not in payload:
        WEBHOOK_ERRORS_TOTAL.labels(status_code="422").inc()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Payload fora da especificação do GitLab (object_kind ausente)",
        )

    event_uuid = request.headers.get("X-Gitlab-Event-UUID", "")
    if not event_uuid:
        raw = await request.body()
        event_uuid = hashlib.sha256(raw).hexdigest()

    try:
        await publish_gitlab_event(payload, event_uuid)
    except Exception as exc:
        # Sinalizamos 503 para o GitLab acionar o retry nativo de webhooks
        log.error("webhook_enqueue_failed", error=str(exc))
        WEBHOOK_ERRORS_TOTAL.labels(status_code="503").inc()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Fila indisponível"
        ) from exc

    WEBHOOK_EVENTS_TOTAL.labels(object_kind=payload.get("object_kind", "unknown")).inc()
    log.info("webhook_accepted", object_kind=payload.get("object_kind"), event_uuid=event_uuid)
    return Response(status_code=status.HTTP_202_ACCEPTED)
