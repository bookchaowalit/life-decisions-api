"""A write grant alone must not read decisions: writes answer {id, version} without :read."""

from __future__ import annotations

import uuid

from conftest import create_decision


def writer(platform, ws, *actions: str):
    actor = uuid.uuid4()
    platform.grants[actor] = set(actions)
    return actor, ws


def test_an_empty_patch_does_not_read_the_decision(client, token, owner, platform):
    decision = create_decision(client, token(*owner), rationale="private reasons")
    as_writer = token(*writer(platform, owner[1], "decisions.decision:write"))
    answer = client.patch(f"/v1/decisions/{decision['id']}", json={}, headers=as_writer)
    assert answer.status_code == 200, answer.text
    assert answer.json() == {"id": decision["id"], "version": decision["version"]}
    assert "private reasons" not in answer.text


def test_an_approver_without_read_gets_only_id_and_version(
    client, token, owner, platform
):
    decision = create_decision(client, token(*owner))
    as_approver = token(
        *writer(
            platform, owner[1], "decisions.decision:write", "decisions.decision:approve"
        )
    )
    answer = client.patch(
        f"/v1/decisions/{decision['id']}",
        json={"approval_status": "approved"},
        headers=as_approver,
    )
    assert answer.status_code == 200, answer.text
    assert set(answer.json()) == {"id", "version"}


def test_create_and_upsert_without_read_answer_a_receipt(
    client, token, owner, platform
):
    as_writer = token(*writer(platform, owner[1], "decisions.decision:write"))
    made = client.post(
        "/v1/decisions", json={"title": "t", "decision": "d"}, headers=as_writer
    )
    assert made.status_code == 201, made.text
    assert set(made.json()) == {"id", "version"}
    create_decision(client, token(*owner), dedupe_key="k1")
    upsert = client.put(
        "/v1/decisions/dedupe/k1",
        json={"title": "Pick a CRM", "decision": "Use the hosted agency CRM"},
        headers=as_writer,
    )
    assert upsert.status_code == 200, upsert.text
    assert set(upsert.json()["decision"]) == {"id", "version"}


def test_a_note_without_read_does_not_show_the_status(client, token, owner, platform):
    decision = create_decision(client, token(*owner))
    as_writer = token(*writer(platform, owner[1], "decisions.decision:write"))
    answer = client.post(
        f"/v1/decisions/{decision['id']}/events",
        json={"event_type": "signal_cleared", "actor": "api", "reason": "n"},
        headers=as_writer,
    )
    assert answer.status_code == 201, answer.text
    assert set(answer.json()) <= {"id", "version"}


def test_a_review_writer_without_read_gets_a_receipt(client, token, owner, platform):
    decision = create_decision(client, token(*owner))
    as_reviewer = token(*writer(platform, owner[1], "decisions.review:write"))
    put = client.put(
        f"/v1/decisions/{decision['id']}/reviews/2027-01-01",
        json={"notes": "secret review"},
        headers=as_reviewer,
    )
    assert put.status_code == 200, put.text
    review = put.json()["review"]
    assert set(review) == {"id", "version"}
    patched = client.patch(
        f"/v1/decision-reviews/{review['id']}", json={}, headers=as_reviewer
    )
    assert patched.status_code == 200, patched.text
    assert patched.json() == review
    assert "secret review" not in put.text + patched.text


def test_the_owner_still_gets_the_whole_decision(client, token, owner):
    decision = create_decision(client, token(*owner))
    answer = client.patch(
        f"/v1/decisions/{decision['id']}", json={"title": "New"}, headers=token(*owner)
    )
    assert answer.json()["title"] == "New"
