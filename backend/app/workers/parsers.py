from dataclasses import dataclass, field

from app.logging_setup import get_logger

log = get_logger(__name__)


@dataclass
class EventAction:
    """Ação atômica derivada de um payload do GitLab.

    dedup_key é a chave de idempotência (UUID do evento ou hash do commit) e
    counter_field é o campo de GitlabCounters a incrementar no colaborador.
    """

    event_type: str  # push | merge_request | note
    dedup_key: str
    author_email: str
    branch: str
    counter_field: str
    summary: dict = field(default_factory=dict)


def _branch_from_ref(ref: str) -> str:
    return ref.removeprefix("refs/heads/")


def parse_push_event(payload: dict) -> list[EventAction]:
    branch = _branch_from_ref(payload.get("ref", ""))
    actions = []
    for commit in payload.get("commits", []):
        sha = commit.get("id", "")
        email = (commit.get("author") or {}).get("email", "").lower()
        if not sha:
            continue
        actions.append(
            EventAction(
                event_type="push",
                dedup_key=f"commit:{sha}",
                author_email=email,
                branch=branch,
                counter_field="commits",
                summary={"sha": sha, "message": commit.get("message", "")[:200]},
            )
        )
    return actions


def parse_merge_request_event(payload: dict, event_uuid: str) -> list[EventAction]:
    attrs = payload.get("object_attributes", {})
    action = attrs.get("action", "")
    counter = {"open": "mrs_opened", "merge": "mrs_merged"}.get(action)
    if counter is None:
        return []
    email = (payload.get("user") or {}).get("email", "").lower()
    return [
        EventAction(
            event_type="merge_request",
            dedup_key=f"{event_uuid}:{action}",
            author_email=email,
            branch=attrs.get("target_branch", ""),
            counter_field=counter,
            summary={
                "iid": attrs.get("iid"),
                "title": attrs.get("title", "")[:200],
                "action": action,
            },
        )
    ]


def parse_note_event(payload: dict, event_uuid: str) -> list[EventAction]:
    attrs = payload.get("object_attributes", {})
    if attrs.get("noteable_type") != "MergeRequest":
        return []
    email = (payload.get("user") or {}).get("email", "").lower()
    mr = payload.get("merge_request", {})
    return [
        EventAction(
            event_type="note",
            dedup_key=event_uuid,
            author_email=email,
            branch=mr.get("target_branch", ""),
            counter_field="approvals",
            summary={"note": attrs.get("note", "")[:200], "mr_iid": mr.get("iid")},
        )
    ]


def parse_gitlab_payload(payload: dict, event_uuid: str) -> list[EventAction]:
    kind = payload.get("object_kind", "")
    if kind == "push":
        return parse_push_event(payload)
    if kind == "merge_request":
        return parse_merge_request_event(payload, event_uuid)
    if kind == "note":
        return parse_note_event(payload, event_uuid)
    log.info("gitlab_event_ignored", object_kind=kind)
    return []
