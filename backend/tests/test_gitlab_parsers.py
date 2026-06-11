from app.workers.parsers import parse_gitlab_payload

PUSH_PAYLOAD = {
    "object_kind": "push",
    "ref": "refs/heads/main",
    "commits": [
        {"id": "abc123", "message": "feat: x", "author": {"email": "Ana@corp.com"}},
        {"id": "def456", "message": "fix: y", "author": {"email": "bob@corp.com"}},
    ],
}

MR_OPEN_PAYLOAD = {
    "object_kind": "merge_request",
    "user": {"email": "ana@corp.com"},
    "object_attributes": {"action": "open", "iid": 42, "title": "MR", "target_branch": "main"},
}

NOTE_PAYLOAD = {
    "object_kind": "note",
    "user": {"email": "bob@corp.com"},
    "object_attributes": {"noteable_type": "MergeRequest", "note": "approved"},
    "merge_request": {"iid": 42, "target_branch": "main"},
}


def test_push_gera_acao_por_commit():
    actions = parse_gitlab_payload(PUSH_PAYLOAD, "uuid-1")
    assert len(actions) == 2
    assert actions[0].dedup_key == "commit:abc123"
    assert actions[0].author_email == "ana@corp.com"
    assert actions[0].branch == "main"
    assert all(a.counter_field == "commits" for a in actions)


def test_mr_open_incrementa_mrs_opened():
    actions = parse_gitlab_payload(MR_OPEN_PAYLOAD, "uuid-2")
    assert len(actions) == 1
    assert actions[0].counter_field == "mrs_opened"
    assert actions[0].branch == "main"


def test_mr_merge_incrementa_mrs_merged():
    payload = {
        **MR_OPEN_PAYLOAD,
        "object_attributes": {**MR_OPEN_PAYLOAD["object_attributes"], "action": "merge"},
    }
    actions = parse_gitlab_payload(payload, "uuid-3")
    assert actions[0].counter_field == "mrs_merged"


def test_mr_update_ignorado():
    payload = {
        **MR_OPEN_PAYLOAD,
        "object_attributes": {**MR_OPEN_PAYLOAD["object_attributes"], "action": "update"},
    }
    assert parse_gitlab_payload(payload, "uuid-4") == []


def test_note_em_mr_incrementa_approvals():
    actions = parse_gitlab_payload(NOTE_PAYLOAD, "uuid-5")
    assert len(actions) == 1
    assert actions[0].counter_field == "approvals"
    assert actions[0].author_email == "bob@corp.com"


def test_note_fora_de_mr_ignorado():
    payload = {**NOTE_PAYLOAD, "object_attributes": {"noteable_type": "Issue", "note": "x"}}
    assert parse_gitlab_payload(payload, "uuid-6") == []


def test_object_kind_desconhecido():
    assert parse_gitlab_payload({"object_kind": "pipeline"}, "uuid-7") == []
