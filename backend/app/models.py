from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

# Nomes das coleções (fonte única)
COLLABORATORS = "collaborators"
KANBAN_CARDS = "kanban_cards"
GITLAB_EVENTS = "gitlab_events"
SYNC_RUNS = "sync_runs"
USERS = "users"


class KanbanAggregates(BaseModel):
    active_cards: int = 0
    blocked_cards: int = 0
    done_this_week: int = 0
    avg_execution_time: float = 0.0
    total_cards: int = 0


class GitlabCounters(BaseModel):
    commits: int = 0
    mrs_opened: int = 0
    mrs_merged: int = 0
    approvals: int = 0


class Collaborator(BaseModel):
    email: EmailStr
    name: str = ""
    squad: str = ""
    kanban: KanbanAggregates = Field(default_factory=KanbanAggregates)
    gitlab: GitlabCounters = Field(default_factory=GitlabCounters)
    updated_at: datetime | None = None


class KanbanCard(BaseModel):
    cod_card: str
    type: str = ""
    created_at: datetime | None = None
    owner: str = ""
    email: str = ""
    deadline: datetime | None = None
    finished: bool = False
    done_date: datetime | None = None
    execution_time: float = 0.0
    synced_at: datetime | None = None


class GitlabEvent(BaseModel):
    event_uuid: str
    event_type: Literal["push", "merge_request", "note"]
    author_email: str = ""
    branch: str = ""
    payload_summary: dict = Field(default_factory=dict)
    received_at: datetime | None = None


class SyncRun(BaseModel):
    status: Literal["success", "failure"]
    rows_processed: int = 0
    error: str = ""
    started_at: datetime
    finished_at: datetime | None = None


class User(BaseModel):
    email: EmailStr
    name: str = ""
    password_hash: str
    created_at: datetime | None = None


async def ensure_indexes(db) -> None:
    await db[COLLABORATORS].create_index("email", unique=True)
    await db[KANBAN_CARDS].create_index("cod_card", unique=True)
    await db[KANBAN_CARDS].create_index("email")
    await db[GITLAB_EVENTS].create_index("event_uuid", unique=True)
    await db[GITLAB_EVENTS].create_index("author_email")
    await db[SYNC_RUNS].create_index("started_at")
    await db[USERS].create_index("email", unique=True)
