from test_feedback import GOOD_SD, setup, teach
from testutil import make_course


def test_challenge_changes_a_mark_using_evidence_elsewhere(client):
    h, c, ids = setup(client)
    sd = ids["sampling-distributions"]
    # The prediction comes in the answer to the example question, not the "what if" one.
    answers = list(GOOD_SD)
    answers[2] = GOOD_SD[2] + " With bigger samples it gets narrower, with less spread."
    answers[3] = "Hmm, I'm honestly not sure what would happen to it."
    fb = teach(client, h, sd, answers)
    assert fb["marks"]["R"] != "shown"

    r = client.post(
        f"/api/sessions/{fb['session_id']}/challenges",
        json={"dimension": "R", "reason": "I said it gets narrower in my example answer."},
        headers=h,
    )
    assert r.status_code == 200 and r.json()["status"] == "changed"

    fb2 = client.get(f"/api/sessions/{fb['session_id']}/feedback", headers=h).json()
    assert fb2["marks"]["R"] == "shown" and fb2["challenges"]["R"]["status"] == "changed"
    m = client.get(f"/api/courses/{c['id']}/concepts", headers=h).json()
    assert next(x for x in m["concepts"] if x["id"] == sd)["dims"]["R"] == "shown"

    again = client.post(
        f"/api/sessions/{fb['session_id']}/challenges", json={"dimension": "R", "reason": "Checking it one more time."}, headers=h
    )
    assert again.status_code == 409


def test_challenge_upheld_when_evidence_missing(client):
    h, c, ids = setup(client)
    fb = teach(client, h, ids["sampling-distributions"], ["It's the distribution of a statistic."])
    r = client.post(
        f"/api/sessions/{fb['session_id']}/challenges",
        json={"dimension": "A", "reason": "I think I gave an example somewhere."},
        headers=h,
    ).json()
    assert r["status"] == "upheld" and r["note"]
    fb2 = client.get(f"/api/sessions/{fb['session_id']}/feedback", headers=h).json()
    assert fb2["marks"]["A"] == "not_yet" and fb2["challenges"]["A"]["status"] == "upheld"


def test_free_plan_limits_and_upgrade(client, monkeypatch):
    monkeypatch.setenv("PROTEGE_PLAN_LIMITS", "on")
    monkeypatch.setattr("plans.FREE_SESSIONS_PER_WEEK", 2)
    h, c, ids = setup(client)
    sd = ids["sampling-distributions"]

    assert client.post("/api/courses", json={"name": "CHEM 101"}, headers=h).status_code == 402
    assert client.get(f"/api/courses/{c['id']}/exam-plan", headers=h).status_code == 402
    me = client.get("/api/plans/me", headers=h).json()
    assert me["paid"] is False and me["sessions_left"] == 2

    teach(client, h, sd, GOOD_SD[:1])
    teach(client, h, sd, GOOD_SD[:1])
    blocked = client.post(f"/api/concepts/{sd}/sessions", json={}, headers=h)
    assert blocked.status_code == 402 and blocked.json()["detail"]["code"] == "plan_limit"
    assert client.post(f"/api/concepts/{sd}/sessions", json={"kind": "recheck"}, headers=h).status_code == 402

    up = client.post("/api/plans/checkout", json={"option": "exam_pass"}, headers=h).json()
    assert up["paid"] is True and up["user"]["plan"] == "exam_pass"
    assert client.post(f"/api/concepts/{sd}/sessions", json={}, headers=h).status_code == 200
    assert client.get(f"/api/courses/{c['id']}/exam-plan", headers=h).status_code == 200
    assert make_course(client, h)["id"]

    client.post("/api/plans/cancel", headers=h)
    assert client.get("/api/plans/me", headers=h).json()["plan"] == "free"
