from datetime import timedelta

from sqlmodel import Session, select

import db as dbmod
from models import Recheck
from test_feedback import GOOD_SD, setup, teach


def test_students_raise_hands_and_teacher_calls_on_them(client):
    h, c, ids = setup(client)
    s = client.post(f"/api/concepts/{ids['sampling-distributions']}/sessions", json={}, headers=h).json()
    assert s["current"] == "sam" and s["messages"][0]["speaker"] == "sam" and s["hands"] == []

    say = lambda t: client.post(f"/api/sessions/{s['id']}/messages", json={"text": t}, headers=h).json()
    call = lambda who: client.post(f"/api/sessions/{s['id']}/call", json={"student": who}, headers=h)

    r = say(GOOD_SD[0])
    assert r["current"] is None
    assert [x["student"] for x in r["hands"]] == ["sam", "juno", "rafa", "wren"]
    assert r["messages"][-1]["speaker"] == "sam"  # the asker thanks you

    # Call on the skeptic out of order.
    r = call("rafa").json()
    assert r["current"] == "rafa" and r["messages"][-1]["speaker"] == "rafa"
    assert r["progress"][3]["status"] == "current" and r["progress"][1]["status"] == "todo"
    assert call("juno").status_code == 409  # someone already has the floor

    r = say(GOOD_SD[3])
    # Rafa's hand stays up: he and Wren disagree about something.
    assert {"student": "rafa", "question": "debate"} in r["hands"]
    for who, answer in [("juno", GOOD_SD[2]), ("sam", GOOD_SD[1]), ("rafa", "No, that's wrong. One sample is just data; the sampling distribution comes from repeating the sampling many times."), ("wren", GOOD_SD[4])]:
        call(who)
        r = say(answer)
    assert r["sam_done"] is True and r["hands"] == [] and r["asked"] == 6

    client.post(f"/api/sessions/{s['id']}/end", headers=h)
    fb = client.get(f"/api/sessions/{s['id']}/feedback", headers=h).json()
    assert fb["marks"] == {"C": "shown", "A": "shown", "R": "shown", "T": "shown"}


def test_classroom_remembers_levels_up_and_renames(client):
    h, c, ids = setup(client)
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    assert [s["key"] for s in room["students"]] == ["sam", "juno", "rafa", "wren"]
    assert room["xp"] == 0 and room["grade"] == "D" and room["max_xp"] == 9 * 40

    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    sam = room["students"][0]
    assert sam["knows"] == 1 and sam["memories"][0]["concept"] == "Sampling distributions"
    assert "distribution" in sam["memories"][0]["quote"] and sam["memories"][0]["state"] == "solid"
    assert room["xp"] == 40 and room["grade"] == "D+" and room["next_grade"] == "C-"
    # Each student has their own grade; the class grade is their average.
    assert [st["grade"] for st in room["students"]] == ["D+", "D+", "D+", "D+"]
    assert sam["xp"] == 10 and sam["max_xp"] == 90

    # The next concept opens with what the class remembers from its prerequisite.
    s = client.post(f"/api/concepts/{ids['standard-error']}/sessions", json={}, headers=h).json()
    assert s["messages"][0]["text"].startswith("We remember Sampling distributions!")

    names = client.patch("/api/classroom/students/rafa", json={"name": "Rocco"}, headers=h).json()
    assert names[2]["name"] == "Rocco"
    assert client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()["students"][2]["name"] == "Rocco"
    assert client.patch("/api/classroom/students/nobody", json={"name": "X"}, headers=h).status_code == 404


NOTES_SD = "A sampling distribution is the distribution of a statistic, such as the sample mean, over all possible samples of the same size n from a population."
MIXUP_SD = [
    GOOD_SD[0],
    "Yes, it is: one sample is a sampling distribution, since it already shows how the data are spread.",
    "Yes, it is, I'm sure one sample is a sampling distribution of the values.",
    *GOOD_SD[2:],
]
SE_DEF = "The standard error is the standard deviation of a statistic's sampling distribution, and it depends on n."


def _start(client, h, concept_id, kind="teach"):
    s = client.post(f"/api/concepts/{concept_id}/sessions", json={"kind": kind}, headers=h).json()
    say = lambda t: client.post(f"/api/sessions/{s['id']}/messages", json={"text": t}, headers=h).json()
    call = lambda who: client.post(f"/api/sessions/{s['id']}/call", json={"student": who}, headers=h).json()
    return s, say, call


def _finish(client, h, s):
    client.post(f"/api/sessions/{s['id']}/end", headers=h)
    return client.get(f"/api/sessions/{s['id']}/feedback", headers=h).json()


def test_grade_climbs_from_d_to_a_plus():
    from classroom import grade_for

    assert grade_for(0, 360)["grade"] == "D"
    assert grade_for(180, 360)["grade"] == "B-"
    assert grade_for(359, 360)["grade"] == "A"
    top = grade_for(360, 360)
    assert top["grade"] == "A+" and top["next_grade"] is None and top["title"] == "Top of the school"


def test_called_student_builds_on_your_earlier_answer(client):
    h, c, ids = setup(client)
    s, say, call = _start(client, h, ids["sampling-distributions"])
    say(GOOD_SD[0])
    r = call("juno")
    assert r["messages"][-1]["text"].startswith("So if it's \u201cIt's the distribution of a statistic")
    say(GOOD_SD[2])
    r = call("rafa")
    assert r["messages"][-1]["text"].startswith("Okay, take your example: \u201cAverage commute times")


def test_class_reads_back_a_mixup_and_you_correct_it(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], MIXUP_SD)
    mix = client.get(f"/api/courses/{c['id']}/misconceptions", headers=h).json()
    assert [(m["key"], m["status"]) for m in mix] == [("one-sample-is-sampling-dist", "open")]

    # The next concept builds on it, so Juno reads the mix-up back from their notes.
    s, say, call = _start(client, h, ids["standard-error"])
    assert any(p["key"] == "settle" and p["student"] == "juno" for p in s["progress"])
    say(SE_DEF)
    r = call("juno")
    assert "when we did Sampling distributions" in r["messages"][-1]["text"]
    assert "One sample is a sampling distribution" in r["messages"][-1]["text"]
    r = say("No, that's wrong.")  # pushing back without the right idea isn't enough
    assert r["messages"][-1]["text"].startswith("Hm, so is my note right or wrong?")
    r = say("No, that's wrong. One sample is just data; the sampling distribution comes from repeating the sampling.")
    assert r["messages"][-1]["text"].startswith("Oh! Good thing I asked")
    _finish(client, h, s)

    mix = client.get(f"/api/courses/{c['id']}/misconceptions", headers=h).json()
    assert mix[0]["status"] == "fixed"


def test_agreeing_with_the_mixup_keeps_it(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], MIXUP_SD)
    s, say, call = _start(client, h, ids["standard-error"])
    say(SE_DEF)
    call("juno")
    r = say("Yes, that's right, a single sample already gives you the sampling distribution.")
    assert r["messages"][-1]["text"].startswith("Okay, I'll keep it")
    _finish(client, h, s)
    mix = client.get(f"/api/courses/{c['id']}/misconceptions", headers=h).json()
    assert mix[0]["status"] == "open"


def test_copied_answer_is_flagged_and_capped(client):
    h, c, ids = setup(client)
    s, say, call = _start(client, h, ids["sampling-distributions"])
    r = say(NOTES_SD)
    assert r["messages"][-1]["text"].startswith("That sounds word for word like the notes")
    say(NOTES_SD)  # paste it again: the class moves on, but the evaluator notices
    fb = _finish(client, h, s)
    c_dim = next(d for d in fb["dimensions"] if d["key"] == "C")
    assert c_dim["mark"] != "shown" and "copied word for word" in c_dim["rationale"]


def test_only_your_own_words_count(client):
    h, c, ids = setup(client)
    s, say, call = _start(client, h, ids["sampling-distributions"])
    # Your own explanation, with a copied sentence tacked on: the copied part is dropped, your part still counts.
    say("It's how a statistic like the mean would vary across many samples of the same size. " + NOTES_SD)
    fb = _finish(client, h, s)
    c_dim = next(d for d in fb["dimensions"] if d["key"] == "C")
    assert c_dim["mark"] == "shown"


def test_overdue_review_makes_the_class_forget(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    with Session(dbmod.engine) as db:
        r = db.exec(select(Recheck)).one()
        r.due_at = r.due_at - timedelta(days=8)  # due a day ago
        db.add(r)
        db.commit()
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    assert room["xp"] == 40 and room["students"][0]["memories"][0]["state"] == "fuzzy"
    assert room["fuzzy"][0]["forgetting"] is False

    with Session(dbmod.engine) as db:
        r = db.exec(select(Recheck)).one()
        r.due_at = r.due_at - timedelta(days=7)  # left a week past due
        db.add(r)
        db.commit()
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    assert room["students"][0]["memories"][0]["state"] == "forgetting"
    assert room["fuzzy"][0]["forgetting"] is True and room["xp"] == 0  # stops counting until reviewed


def test_reteaching_the_same_concept_does_not_farm_xp(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    assert room["xp"] == 40


def test_students_get_their_own_grades(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], GOOD_SD[:3])  # Rafa's and Wren's questions go unanswered
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    by = {st["key"]: st for st in room["students"]}
    assert by["sam"]["xp"] == 10 and by["juno"]["xp"] == 10 and by["rafa"]["xp"] == 0
    assert by["sam"]["grade"] == "D+" and by["rafa"]["grade"] == "D"
    assert room["xp"] == sum(st["xp"] for st in room["students"])


def _to_debate(client, h, ids):
    s, say, call = _start(client, h, ids["sampling-distributions"])
    say(GOOD_SD[0])
    for who, answer in [("rafa", GOOD_SD[3])]:
        call(who)
        say(answer)
    r = call("rafa")
    return s, say, call, r


def test_students_debate_and_you_settle_it(client):
    h, c, ids = setup(client)
    s, say, call, r = _to_debate(client, h, ids)
    assert r["current"] == "rafa" and r["debate"] == {"claimer": "wren", "doubter": "rafa"}
    assert r["messages"][-1]["text"].startswith("Wren thinks \u201cOne sample is a sampling distribution")
    r = say("Wren is right, yes.")
    assert r["messages"][-1]["text"].startswith("Huh. Okay, Wren wins")
    _finish(client, h, s)
    # Siding with the wrong classmate teaches the class that mix-up.
    mix = client.get(f"/api/courses/{c['id']}/misconceptions", headers=h).json()
    assert [(m["key"], m["status"]) for m in mix] == [("one-sample-is-sampling-dist", "open")]


def test_debate_won_with_a_reason_and_uses_new_names(client):
    h, c, ids = setup(client)
    client.patch("/api/classroom/students/wren", json={"name": "Wally"}, headers=h)
    s, say, call, r = _to_debate(client, h, ids)
    assert r["messages"][-1]["text"].startswith("Wally thinks")
    r = say("No.")
    assert "won't buy it without a reason" in r["messages"][-1]["text"]
    r = say("No, that's wrong. One sample is just data; the sampling distribution comes from repeating the sampling many times.")
    assert r["messages"][-1]["text"].startswith("Ha, told you, Wally!")
    _finish(client, h, s)
    assert client.get(f"/api/courses/{c['id']}/misconceptions", headers=h).json() == []


def test_reviews_have_no_debate(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    with Session(dbmod.engine) as db:
        r = db.exec(select(Recheck)).one()
        r.due_at = r.due_at - timedelta(days=8)
        db.add(r)
        db.commit()
    s = client.post(f"/api/concepts/{ids['sampling-distributions']}/sessions", json={"kind": "recheck"}, headers=h).json()
    assert [p["key"] for p in s["progress"]] == ["define", "apply"] and s["debate"] is None


def _board(r):
    return [(e["key"], e["student"], e["source"], e["status"]) for e in r["board"]]


def test_mixup_board_pins_what_students_say(client):
    h, c, ids = setup(client)
    s, say, call = _start(client, h, ids["sampling-distributions"])
    assert s["board"] == [] and [w["key"] for w in s["watch"]] == ["one-sample-is-sampling-dist"]
    say(GOOD_SD[0])
    call("sam")
    # Your answer has the mix-up in it: Sam asks about it and it goes up on the board.
    r = say("Yes, one sample is a sampling distribution of the data.")
    assert _board(r) == [("one-sample-is-sampling-dist", "sam", "answer", "open")] and r["watch"] == []
    r = say(GOOD_SD[1])  # you explain what's right
    assert _board(r) == [("one-sample-is-sampling-dist", "sam", "answer", "cleared")]


def test_mixup_board_debate_and_kept(client):
    h, c, ids = setup(client)
    s, say, call, r = _to_debate(client, h, ids)
    assert _board(r) == [("one-sample-is-sampling-dist", "wren", "debate", "open")]
    r = say("Wren is right, yes.")
    assert _board(r)[0][3] == "kept"


def test_mixup_board_read_back_goes_up_when_juno_says_it(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], MIXUP_SD)
    s, say, call = _start(client, h, ids["sampling-distributions"])
    assert s["board"] == []  # not said yet
    r = say(GOOD_SD[0])
    r = call("juno")
    assert _board(r) == [("one-sample-is-sampling-dist", "juno", "notes", "open")]
    r = say("Yes, that's right.")
    assert _board(r)[0][3] == "kept"
