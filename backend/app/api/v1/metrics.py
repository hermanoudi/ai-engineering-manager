from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import get_current_user_email
from app.db import get_db
from app.models import COLLABORATORS, GITLAB_EVENTS, KANBAN_CARDS, SYNC_RUNS, KanbanCard
from app.services.aggregates import compute_kanban_aggregates

router = APIRouter(tags=["metrics"], dependencies=[Depends(get_current_user_email)])


async def _load_cards(db, email: str | None = None) -> list[KanbanCard]:
    query: dict = {"email": email} if email else {}
    docs = await db[KANBAN_CARDS].find(query).to_list(length=None)
    return [KanbanCard(**{k: v for k, v in d.items() if k != "_id"}) for d in docs]


async def _last_sync(db) -> dict:
    last = await db[SYNC_RUNS].find_one({"status": "success"}, sort=[("started_at", -1)])
    if last is None:
        return {"last_sync_at": None, "last_sync_status": None}
    last_any = await db[SYNC_RUNS].find_one({}, sort=[("started_at", -1)])
    return {
        "last_sync_at": last["started_at"].isoformat(),
        "last_sync_status": last_any["status"] if last_any else "success",
    }


@router.get("/squad/metrics")
async def squad_metrics() -> dict:
    db = get_db()
    cards = await _load_cards(db)
    kanban = compute_kanban_aggregates(cards)

    gitlab_totals = {"commits": 0, "mrs_opened": 0, "mrs_merged": 0, "approvals": 0}
    async for collab in db[COLLABORATORS].find({}):
        for key in gitlab_totals:
            gitlab_totals[key] += collab.get("gitlab", {}).get(key, 0)

    return {"kanban": kanban, "gitlab": gitlab_totals, **(await _last_sync(db))}


@router.get("/collaborators")
async def list_collaborators() -> list[dict]:
    db = get_db()
    result = []
    async for collab in db[COLLABORATORS].find({}).sort("email", 1):
        collab.pop("_id", None)
        result.append(collab)
    return result


@router.get("/collaborators/{email}")
async def get_collaborator(email: str) -> dict:
    db = get_db()
    collab = await db[COLLABORATORS].find_one({"email": email.lower()})
    if collab is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Colaborador não encontrado"
        )
    collab.pop("_id", None)
    cards = await _load_cards(db, email=email.lower())
    collab["cards"] = [c.model_dump(mode="json") for c in cards]
    return collab


@router.get("/flow/metrics")
async def flow_metrics(
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    email: str | None = Query(default=None),
) -> dict:
    db = get_db()
    cards = await _load_cards(db, email=email.lower() if email else None)

    def _in_period(card: KanbanCard) -> bool:
        if card.done_date is None:
            return False
        done = card.done_date if card.done_date.tzinfo else card.done_date.replace(tzinfo=UTC)
        if start and done < (start if start.tzinfo else start.replace(tzinfo=UTC)):
            return False
        if end and done > (end if end.tzinfo else end.replace(tzinfo=UTC)):
            return False
        return True

    finished = [c for c in cards if c.finished and _in_period(c)]

    lead_times = []
    for card in finished:
        if card.created_at and card.done_date:
            lead_times.append((card.done_date - card.created_at).days)

    cycle_times = [c.execution_time for c in finished if c.execution_time > 0]

    def _avg(values: list) -> float:
        return round(sum(values) / len(values), 2) if values else 0.0

    return {
        "finished_cards": len(finished),
        "avg_lead_time_days": _avg(lead_times),
        "avg_cycle_time": _avg(cycle_times),
        "cards": [
            {
                "cod_card": c.cod_card,
                "type": c.type,
                "owner": c.owner,
                "email": c.email,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "done_date": c.done_date.isoformat() if c.done_date else None,
                "execution_time": c.execution_time,
            }
            for c in finished
        ],
    }


@router.get("/ingestion/status")
async def ingestion_status() -> dict:
    db = get_db()
    runs = []
    async for run in db[SYNC_RUNS].find({}).sort("started_at", -1).limit(20):
        run.pop("_id", None)
        run["started_at"] = run["started_at"].isoformat()
        if run.get("finished_at"):
            run["finished_at"] = run["finished_at"].isoformat()
        runs.append(run)

    last_event = await db[GITLAB_EVENTS].find_one({}, sort=[("received_at", -1)])

    return {
        "sync_runs": runs,
        "last_webhook_event_at": (
            last_event["received_at"].isoformat() if last_event else None
        ),
        **(await _last_sync(db)),
    }
