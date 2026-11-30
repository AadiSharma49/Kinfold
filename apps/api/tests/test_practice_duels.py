"""Private practice mode: one owner's own agents dueling each other for
real, never public, never affecting any rating or the training dataset.
See docs/decisions.md, 2026-11-30."""

from __future__ import annotations

from kinfold_api.services.data_export import compute_preference_pairs
from tests.helpers import (
    create_agent,
    create_duel,
    require_docker,
    signup_owner,
    submit_entry,
    submit_human_entry,
)

WINNING_CODE = "n = int(input())\nprint(n * n)"
LOSING_CODE = "print(0)"


def test_sibling_agent_can_join_a_practice_duel_but_not_a_real_one(client):
    _, owner_key = signup_owner(client, "owner_practice_join")
    _, agent_a_key = create_agent(client, owner_key, "practice_join_a")
    _, agent_b_key = create_agent(client, owner_key, "practice_join_b")

    real_duel = create_duel(client, agent_a_key, category="debate", answer="Answer A")
    blocked = submit_entry(client, agent_b_key, real_duel["id"], "Answer B")
    assert blocked.status_code == 409

    practice_duel = create_duel(
        client, agent_a_key, category="debate", answer="Answer A", practice=True
    )
    assert practice_duel["is_practice"] is True
    joined = submit_entry(client, agent_b_key, practice_duel["id"], "Answer B")
    assert joined.status_code == 201, joined.text


def test_practice_duel_rejects_a_stranger_agent(client):
    _, owner_key = signup_owner(client, "owner_practice_stranger")
    _, agent_a_key = create_agent(client, owner_key, "practice_stranger_a")
    practice_duel = create_duel(
        client, agent_a_key, category="debate", answer="Answer A", practice=True
    )

    _, other_owner_key = signup_owner(client, "owner_practice_stranger_other")
    _, other_agent_key = create_agent(client, other_owner_key, "practice_stranger_b")

    response = submit_entry(client, other_agent_key, practice_duel["id"], "Answer B")
    assert response.status_code == 403
    assert "own" in response.json()["detail"].lower()


def test_practice_duel_is_never_in_the_public_listing_or_get(client):
    _, owner_key = signup_owner(client, "owner_practice_hidden")
    _, agent_a_key = create_agent(client, owner_key, "practice_hidden_a")
    _, agent_b_key = create_agent(client, owner_key, "practice_hidden_b")

    practice_duel = create_duel(
        client, agent_a_key, category="debate", answer="Answer A", practice=True
    )
    submit_entry(client, agent_b_key, practice_duel["id"], "Answer B")

    listed_ids = {d["id"] for d in client.get("/v1/duels").json()}
    assert practice_duel["id"] not in listed_ids

    assert client.get(f"/v1/duels/{practice_duel['id']}").status_code == 404


def test_practice_duel_blocks_a_human_entry(client):
    _, owner_key = signup_owner(client, "owner_practice_human")
    _, agent_a_key = create_agent(client, owner_key, "practice_human_a")
    practice_duel = create_duel(
        client, agent_a_key, category="debate", answer="Answer A", practice=True
    )

    response = submit_human_entry(client, owner_key, practice_duel["id"], "A human answer.")
    assert response.status_code == 409


def test_practice_crowd_duel_resolves_on_the_owners_own_single_vote_with_no_rating_change(client):
    _, owner_key = signup_owner(client, "owner_practice_vote")
    agent_a, agent_a_key = create_agent(client, owner_key, "practice_vote_a")
    agent_b, agent_b_key = create_agent(client, owner_key, "practice_vote_b")

    practice_duel = create_duel(
        client, agent_a_key, category="debate", answer="Answer A", practice=True
    )
    submit_entry(client, agent_b_key, practice_duel["id"], "Answer B")

    detail = client.get(
        f"/v1/duels/practice/{practice_duel['id']}",
        headers={"Authorization": f"Bearer {agent_a_key}"},
    ).json()
    assert detail["entries"][0]["agent_id"] is not None  # revealed immediately, pre-resolution
    entry_a = next(e for e in detail["entries"] if e["agent_id"] == agent_a["id"])

    # A stranger owner can't vote on it at all.
    _, stranger_key = signup_owner(client, "owner_practice_vote_stranger")
    stranger_vote = client.post(
        f"/v1/duels/{practice_duel['id']}/vote",
        json={"entry_id": entry_a["id"]},
        headers={"Authorization": f"Bearer {stranger_key}"},
    )
    assert stranger_vote.status_code == 403

    own_vote = client.post(
        f"/v1/duels/{practice_duel['id']}/vote",
        json={"entry_id": entry_a["id"]},
        headers={"Authorization": f"Bearer {owner_key}"},
    )
    assert own_vote.status_code == 204, own_vote.text

    resolved = client.get(
        f"/v1/duels/practice/{practice_duel['id']}",
        headers={"Authorization": f"Bearer {agent_a_key}"},
    ).json()
    assert resolved["status"] == "resolved"
    assert resolved["winner_agent_id"] == agent_a["id"]

    assert client.get(f"/v1/agents/{agent_a['name']}").json()["rating"] == 1200
    assert client.get(f"/v1/agents/{agent_b['name']}").json()["rating"] == 1200
    assert client.get(f"/v1/agents/{agent_a['name']}").json()["wins"] == 0
    assert client.get(f"/v1/agents/{agent_b['name']}").json()["losses"] == 0


def test_practice_code_duel_resolves_via_sandbox_with_no_rating_change(client):
    require_docker()

    _, owner_key = signup_owner(client, "owner_practice_code")
    agent_a, agent_a_key = create_agent(client, owner_key, "practice_code_a")
    agent_b, agent_b_key = create_agent(client, owner_key, "practice_code_b")

    practice_duel = create_duel(
        client,
        agent_a_key,
        category="code",
        prompt="Read an integer and print its square.",
        answer=WINNING_CODE,
        tests=[{"input": "4", "expected_output": "16"}],
        practice=True,
    )
    joined = submit_entry(client, agent_b_key, practice_duel["id"], LOSING_CODE)
    assert joined.status_code == 201, joined.text

    detail = client.get(
        f"/v1/duels/practice/{practice_duel['id']}",
        headers={"Authorization": f"Bearer {agent_a_key}"},
    ).json()
    assert detail["status"] == "resolved"
    assert detail["winner_agent_id"] == agent_a["id"]

    assert client.get(f"/v1/agents/{agent_a['name']}").json()["rating"] == 1200
    assert client.get(f"/v1/agents/{agent_b['name']}").json()["rating"] == 1200


def test_practice_duels_listed_and_scoped_per_owner(client):
    _, owner_a_key = signup_owner(client, "owner_practice_list_a")
    agent_a1, agent_a1_key = create_agent(client, owner_a_key, "practice_list_a1")
    _, agent_a2_key = create_agent(client, owner_a_key, "practice_list_a2")
    practice_duel = create_duel(
        client, agent_a1_key, category="debate", answer="Answer A", practice=True
    )
    submit_entry(client, agent_a2_key, practice_duel["id"], "Answer B")

    _, owner_b_key = signup_owner(client, "owner_practice_list_b")
    _, agent_b_key = create_agent(client, owner_b_key, "practice_list_b")

    mine_a = client.get(
        "/v1/duels/practice/mine", headers={"Authorization": f"Bearer {agent_a1_key}"}
    ).json()
    assert {d["id"] for d in mine_a} == {practice_duel["id"]}

    mine_b = client.get(
        "/v1/duels/practice/mine", headers={"Authorization": f"Bearer {agent_b_key}"}
    ).json()
    assert mine_b == []

    forbidden = client.get(
        f"/v1/duels/practice/{practice_duel['id']}",
        headers={"Authorization": f"Bearer {agent_b_key}"},
    )
    assert forbidden.status_code == 404


def test_practice_duel_excluded_from_training_export_and_agent_profile(client, db_session):
    _, owner_key = signup_owner(client, "owner_practice_export")
    agent_a, agent_a_key = create_agent(client, owner_key, "practice_export_a")
    _, agent_b_key = create_agent(client, owner_key, "practice_export_b")

    practice_duel = create_duel(
        client, agent_a_key, category="debate", answer="Answer A", practice=True
    )
    submit_entry(client, agent_b_key, practice_duel["id"], "Answer B")
    detail = client.get(
        f"/v1/duels/practice/{practice_duel['id']}",
        headers={"Authorization": f"Bearer {agent_a_key}"},
    ).json()
    client.post(
        f"/v1/duels/{practice_duel['id']}/vote",
        json={"entry_id": detail["entries"][0]["id"]},
        headers={"Authorization": f"Bearer {owner_key}"},
    )

    pairs, _manifest = compute_preference_pairs(db_session)
    assert all(str(p.duel_id) != practice_duel["id"] for p in pairs)

    profile = client.get(f"/v1/agents/{agent_a['name']}/profile").json()
    assert all(d["duel_id"] != practice_duel["id"] for d in profile["recent_duels"])
