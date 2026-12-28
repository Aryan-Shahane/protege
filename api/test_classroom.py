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
    assert "rafa" not in [x["student"] for x in r["hands"]]
    for who, answer in [("juno", GOOD_SD[2]), ("sam", GOOD_SD[1]), ("wren", GOOD_SD[4])]:
        call(who)
        r = say(answer)
    assert r["sam_done"] is True and r["hands"] == [] and r["asked"] == 5

    client.post(f"/api/sessions/{s['id']}/end", headers=h)
    fb = client.get(f"/api/sessions/{s['id']}/feedback", headers=h).json()
    assert fb["marks"] == {"C": "shown", "A": "shown", "R": "shown", "T": "shown"}


def test_classroom_remembers_levels_up_and_renames(client):
    h, c, ids = setup(client)
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    assert [s["key"] for s in room["students"]] == ["sam", "juno", "rafa", "wren"]
    assert room["xp"] == 0 and room["level"] == 1 and room["max_xp"] == 9 * 40

    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    room = client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()
    sam = room["students"][0]
    assert sam["knows"] == 1 and sam["memories"][0]["concept"] == "Sampling distributions"
    assert "distribution" in sam["memories"][0]["quote"] and sam["memories"][0]["state"] == "solid"
    assert room["xp"] == 40

    # The next concept opens with what the class remembers from its prerequisite.
    s = client.post(f"/api/concepts/{ids['standard-error']}/sessions", json={}, headers=h).json()
    assert s["messages"][0]["text"].startswith("We remember Sampling distributions!")

    names = client.patch("/api/classroom/students/rafa", json={"name": "Rocco"}, headers=h).json()
    assert names[2]["name"] == "Rocco"
    assert client.get(f"/api/courses/{c['id']}/classroom", headers=h).json()["students"][2]["name"] == "Rocco"
    assert client.patch("/api/classroom/students/nobody", json={"name": "X"}, headers=h).status_code == 404
