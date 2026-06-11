from datetime import UTC, datetime, timedelta

from app.logging_setup import get_logger
from app.models import COLLABORATORS, KANBAN_CARDS, KanbanCard

log = get_logger(__name__)

_BLOCKED_TYPES = {"blocked", "bloqueado"}


def _week_start(now: datetime) -> datetime:
    """Início da semana corrente (segunda-feira 00:00), conforme design."""
    monday = now - timedelta(days=now.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def _is_done_this_week(card: KanbanCard, now: datetime) -> bool:
    if not card.finished or card.done_date is None:
        return False
    done = card.done_date
    if done.tzinfo is None:
        done = done.replace(tzinfo=UTC)
    return done >= _week_start(now)


def compute_kanban_aggregates(cards: list[KanbanCard], now: datetime | None = None) -> dict:
    """Volumetria de um conjunto de cards (squad inteira ou de um colaborador)."""
    now = now or datetime.now(UTC)
    active = sum(1 for c in cards if not c.finished)
    blocked = sum(1 for c in cards if c.type.lower() in _BLOCKED_TYPES and not c.finished)
    done_this_week = sum(1 for c in cards if _is_done_this_week(c, now))
    times = [c.execution_time for c in cards if c.execution_time > 0]
    avg_execution = round(sum(times) / len(times), 2) if times else 0.0
    return {
        "active_cards": active,
        "blocked_cards": blocked,
        "done_this_week": done_this_week,
        "avg_execution_time": avg_execution,
        "total_cards": len(cards),
    }


async def upsert_cards(db, cards: list[KanbanCard], synced_at: datetime) -> None:
    for card in cards:
        doc = card.model_dump()
        doc["synced_at"] = synced_at
        await db[KANBAN_CARDS].update_one(
            {"cod_card": card.cod_card}, {"$set": doc}, upsert=True
        )


async def recompute_collaborators(db, cards: list[KanbanCard], synced_at: datetime) -> None:
    """Recalcula os agregados de Kanban de cada colaborador a partir dos cards com e-mail."""
    by_email: dict[str, list[KanbanCard]] = {}
    for card in cards:
        if card.email:
            by_email.setdefault(card.email, []).append(card)

    for email, own_cards in by_email.items():
        owner = next((c.owner for c in own_cards if c.owner), "")
        await db[COLLABORATORS].update_one(
            {"email": email},
            {
                "$set": {
                    "kanban": compute_kanban_aggregates(own_cards),
                    "updated_at": synced_at,
                },
                "$setOnInsert": {
                    "name": owner,
                    "squad": "",
                    "gitlab": {
                        "commits": 0,
                        "mrs_opened": 0,
                        "mrs_merged": 0,
                        "approvals": 0,
                    },
                },
            },
            upsert=True,
        )
    log.info("collaborators_recomputed", collaborators=len(by_email), cards=len(cards))
