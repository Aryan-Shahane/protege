from datetime import date, timedelta

from studytools import streak
from test_feedback import GOOD_SD, setup, teach


def _limits(monkeypatch, on):
    monkeypatch.setenv("PROTEGE_PLAN_LIMITS", "on" if on else "off")


def test_calendar_shows_classes_reviews_and_the_exam(client, monkeypatch):
    h, c, ids = setup(client)
    exam = (date.today() + timedelta(days=5)).isoformat()
    client.patch(f"/api/courses/{c['id']}", json={"exam_name": "Midterm", "exam_date": exam}, headers=h)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    _limits(monkeypatch, True)  # free plan: no study plan on the calendar
    cal = client.get(f"/api/courses/{c['id']}/calendar", headers=h).json()
    kinds = {e["kind"] for e in cal["events"]}
    assert {"taught", "review", "forgetting", "exam"} <= kinds and "plan" not in kinds  # the plan is paid
    assert any(e["kind"] == "exam" and e["date"] == exam and e["title"] == "Midterm" for e in cal["events"])

    _limits(monkeypatch, False)
    cal = client.get(f"/api/courses/{c['id']}/calendar", headers=h).json()
    assert any(e["kind"] == "plan" and e["date"] == date.today().isoformat() for e in cal["events"])


def test_calendar_file_has_reminders(client):
    h, c, ids = setup(client)
    client.patch(f"/api/courses/{c['id']}", json={"exam_name": "Midterm", "exam_date": (date.today() + timedelta(days=9)).isoformat()}, headers=h)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    r = client.get(f"/api/courses/{c['id']}/calendar.ics", headers=h)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar")
    body = r.text
    assert body.startswith("BEGIN:VCALENDAR") and "SUMMARY:Midterm" in body and "Taught" not in body
    assert "SUMMARY:Review Sampling distributions with the class" in body and "SUMMARY:Teach " in body
    assert body.count("BEGIN:VALARM") == 2  # reminders on the review and the exam, not on plan days
    assert client.get(f"/api/courses/{c['id']}/calendar.ics").status_code == 401


def test_streak_counts_days_in_a_row():
    today = date(2027, 1, 10)
    d = lambda n: today - timedelta(days=n)  # noqa: E731
    assert streak(set(), today) == 0
    assert streak({d(0), d(1), d(2)}, today) == 3
    assert streak({d(1), d(2)}, today) == 2  # not studied yet today: still counts
    assert streak({d(0), d(2)}, today) == 1


def test_progress_and_achievements(client):
    h, c, ids = setup(client)
    p = client.get(f"/api/courses/{c['id']}/progress", headers=h).json()
    assert p["percent"] == 0 and p["unlocked"] == 0 and p["classes"] == 0
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    p = client.get(f"/api/courses/{c['id']}/progress", headers=h).json()
    got = {a["key"] for a in p["achievements"] if a["unlocked"]}
    assert {"first-class", "full-house"} <= got and "whole-map" not in got
    assert p["shown"] == 1 and p["checks"] == 4 and p["percent"] == round(100 * 4 / p["max_checks"])
    assert p["streak"] == 1 and len(p["students"]) == 4
    assert next(x for x in p["checklist"] if x["id"] == ids["sampling-distributions"])["status"] == "shown"


def test_exam_week_and_practice_exam(client, monkeypatch):
    h, c, ids = setup(client)
    client.patch(f"/api/courses/{c['id']}", json={"exam_date": (date.today() + timedelta(days=3)).isoformat()}, headers=h)
    _limits(monkeypatch, True)
    wk = client.get(f"/api/courses/{c['id']}/exam-week", headers=h).json()
    assert wk["active"] is True and wk["days_left"] == 3 and wk["practice"] == [] and wk["plan_locked"] is True
    _limits(monkeypatch, False)
    assert client.get(f"/api/courses/{c['id']}/exam-week", headers=h).json()["today"]  # today's plan items

    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    ex = client.post(f"/api/courses/{c['id']}/practice-exam", headers=h).json()
    sd = [i for i in ex["items"] if i["concept_id"] == ids["sampling-distributions"]]
    assert len(sd) == 4 and all(i["result"] == "right" for i in sd)
    assert {i["student"] for i in sd} == {"sam", "juno", "rafa", "wren"}
    assert 0 < ex["score"] < 100 and ex["weak"]  # untaught concepts are missed
    assert all(i["answer"] == "We never really covered that one…" for i in ex["items"] if i["result"] == "wrong")

    wk = client.get(f"/api/courses/{c['id']}/exam-week", headers=h).json()
    assert [p["score"] for p in wk["practice"]] == [ex["score"]]


def test_exam_week_is_off_far_from_the_exam(client):
    h, c, ids = setup(client)
    client.patch(f"/api/courses/{c['id']}", json={"exam_date": (date.today() + timedelta(days=30)).isoformat()}, headers=h)
    assert client.get(f"/api/courses/{c['id']}/exam-week", headers=h).json()["active"] is False
