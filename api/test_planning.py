from datetime import date, timedelta

from sqlmodel import Session, select

import db as dbmod
from models import Recheck
from test_feedback import GOOD_SD, call_next, setup, teach


def test_next_step_targets_weakest_dimension_then_moves_on(client):
    h, c, ids = setup(client)
    fb = teach(client, h, ids["sampling-distributions"], GOOD_SD[:3])
    assert fb["next"]["kind"] == "retry" and fb["next"]["targets"] == "Reasoning"

    fb = teach(client, h, ids["sampling-distributions"], GOOD_SD)
    assert fb["next"]["kind"] == "teach" and fb["next"]["title"] == "Standard error"

    nxt = client.get(f"/api/courses/{c['id']}/next", headers=h).json()
    assert nxt["next"]["title"] == "Standard error" and nxt["rechecks_due"] == []


def test_recheck_scheduled_due_and_passed(client):
    h, c, ids = setup(client)
    sd = ids["sampling-distributions"]
    teach(client, h, sd, GOOD_SD)

    with Session(dbmod.engine) as s:
        r = s.exec(select(Recheck)).one()
        assert r.concept_id == sd and r.done_at is None
        r.due_at = r.due_at - timedelta(days=8)  # pretend a week went by
        s.add(r)
        s.commit()

    nxt = client.get(f"/api/courses/{c['id']}/next", headers=h).json()
    assert nxt["next"]["kind"] == "recheck" and nxt["rechecks_due"][0]["concept_id"] == sd

    s = client.post(f"/api/concepts/{sd}/sessions", json={"kind": "recheck"}, headers=h).json()
    assert len(s["progress"]) == 2  # a recheck is short
    for a in [GOOD_SD[0], GOOD_SD[2]]:
        r = client.post(f"/api/sessions/{s['id']}/messages", json={"text": a}, headers=h).json()
        call_next(client, h, r)
    client.post(f"/api/sessions/{s['id']}/end", headers=h)
    client.get(f"/api/sessions/{s['id']}/feedback", headers=h)

    nxt = client.get(f"/api/courses/{c['id']}/next", headers=h).json()
    assert nxt["retained"] == 1 and nxt["rechecks_due"] == []
    m = client.get(f"/api/courses/{c['id']}/concepts", headers=h).json()
    by = {x["key"]: x for x in m["concepts"]}
    assert by["sampling-distributions"]["dims"]["R"] == "shown"  # a short recheck keeps earlier marks


def test_exam_plan_orders_and_fits(client):
    h, c, ids = setup(client)
    client.patch(
        f"/api/courses/{c['id']}",
        json={"exam_date": (date.today() + timedelta(days=5)).isoformat(), "hours_per_day": 0.25},
        headers=h,
    )
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    plan = client.get(f"/api/courses/{c['id']}/exam-plan", headers=h).json()
    assert plan["total"] == 9 and plan["shown"] == 1 and plan["days_left"] == 5
    first = plan["days"][0]["items"]
    assert first[0]["concept"] == "Standard error"
    assert all(d["minutes"] <= 15 for d in plan["days"])
    assert plan["total_minutes"] == 8 * 15 and plan["fits"] is False and plan["unscheduled"]
