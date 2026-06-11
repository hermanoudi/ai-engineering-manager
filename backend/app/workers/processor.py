from datetime import UTC, datetime

from pymongo.errors import DuplicateKeyError

from app.config import get_settings
from app.logging_setup import get_logger
from app.models import COLLABORATORS, GITLAB_EVENTS
from app.workers.parsers import EventAction, parse_gitlab_payload

log = get_logger(__name__)


async def _is_duplicate(redis, action: EventAction) -> bool:
    settings = get_settings()
    key = f"gitlab:event:{action.dedup_key}"
    acquired = await redis.set(key, "1", nx=True, ex=settings.idempotency_ttl_seconds)
    return not acquired


async def _apply_action(db, action: EventAction) -> None:
    try:
        await db[GITLAB_EVENTS].insert_one(
            {
                "event_uuid": action.dedup_key,
                "event_type": action.event_type,
                "author_email": action.author_email,
                "branch": action.branch,
                "payload_summary": action.summary,
                "received_at": datetime.now(UTC),
            }
        )
    except DuplicateKeyError:
        # Segunda linha de defesa de idempotência (índice único no Mongo)
        log.info("gitlab_event_duplicate_mongo", dedup_key=action.dedup_key)
        return

    if action.author_email:
        await db[COLLABORATORS].update_one(
            {"email": action.author_email},
            {
                "$inc": {f"gitlab.{action.counter_field}": 1},
                "$set": {"updated_at": datetime.now(UTC)},
                "$setOnInsert": {
                    "name": "",
                    "squad": "",
                    "kanban": {
                        "active_cards": 0,
                        "blocked_cards": 0,
                        "done_this_week": 0,
                        "avg_execution_time": 0.0,
                        "total_cards": 0,
                    },
                },
            },
            upsert=True,
        )


async def process_gitlab_event(db, redis, payload: dict, event_uuid: str) -> dict:
    """Processa um payload da fila. Retorna contadores do que foi aplicado/descartado."""
    settings = get_settings()
    monitored = settings.monitored_branches_list
    applied = 0
    discarded_branch = 0
    discarded_duplicate = 0

    for action in parse_gitlab_payload(payload, event_uuid):
        if action.branch and action.branch not in monitored:
            discarded_branch += 1
            log.info(
                "gitlab_event_discarded_branch",
                branch=action.branch,
                dedup_key=action.dedup_key,
            )
            continue
        if await _is_duplicate(redis, action):
            discarded_duplicate += 1
            log.info("gitlab_event_duplicate_redis", dedup_key=action.dedup_key)
            continue
        await _apply_action(db, action)
        applied += 1

    log.info(
        "gitlab_event_processed",
        object_kind=payload.get("object_kind"),
        applied=applied,
        discarded_branch=discarded_branch,
        discarded_duplicate=discarded_duplicate,
    )
    return {
        "applied": applied,
        "discarded_branch": discarded_branch,
        "discarded_duplicate": discarded_duplicate,
    }
