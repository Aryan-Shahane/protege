from testutil import make_course, signup


def stats_course(client):
    h = signup(client)
    c = make_course(client, h)
    client.post(f"/api/courses/{c['id']}/materials/sample", headers=h)
    m = client.post(f"/api/courses/{c['id']}/concepts/extract", headers=h).json()
    by_key = {x["key"]: x for x in m["concepts"]}
    return h, c, by_key


def test_concept_detail_has_grounded_explanation(client):
    h, c, by_key = stats_course(client)
    d = client.get(f"/api/concepts/{by_key['standard-error']['id']}", headers=h).json()
    assert d["name"] == "Standard error"
    assert "standard deviation" in d["explanation"]["text"]
    assert d["explanation"]["source"]["page"] == 2
    assert d["prereqs"][0]["name"] == "Sampling distributions"
    assert len(d["questions"]) == 5


def test_locked_concept_cannot_start(client):
    h, c, by_key = stats_course(client)
    r = client.post(f"/api/concepts/{by_key['p-values']['id']}/sessions", json={}, headers=h)
    assert r.status_code == 409


def test_sam_asks_follows_up_probes_and_finishes(client):
    h, c, by_key = stats_course(client)
    cid = by_key["sampling-distributions"]["id"]
    s = client.post(f"/api/concepts/{cid}/sessions", json={}, headers=h).json()
    assert s["messages"][0]["role"] == "sam" and s["progress"][0]["status"] == "current"

    # Starting again resumes the same session.
    assert client.post(f"/api/concepts/{cid}/sessions", json={}, headers=h).json()["id"] == s["id"]

    sid = s["id"]
    def say(t):
        r = client.post(f"/api/sessions/{sid}/messages", json={"text": t}, headers=h).json()
        if r["hands"]:  # call on the first raised hand
            r = client.post(f"/api/sessions/{sid}/call", json={"student": r["hands"][0]["student"]}, headers=h).json()
        return r

    r = say("A statistic.")  # too short: Sam asks for more, stays on the same question
    assert r["progress"][0]["status"] == "current" and r["messages"][-1]["role"] == "sam"

    r = say("It's the distribution of a statistic like the sample mean across all possible samples of the same size.")
    assert r["progress"][1]["status"] == "current"

    r = say("Yes, that one sample is a sampling distribution of the data.")  # misconception: Sam probes
    assert "one sample" in r["messages"][-1]["text"].lower() and r["progress"][1]["status"] == "current"

    for text in [
        "No, one sample is just data. The sampling distribution is what you'd get repeating the sampling many times.",
        "Average commute times: survey 50 commuters many times and look at how the sample mean varies.",
        "It gets narrower, with less spread, because averages of bigger samples vary less.",
        "No, that's wrong. One sample is just data; the sampling distribution comes from repeating the sampling many times.",  # Wren and Rafa's debate
        "To judge if a result is surprising we compare it to how the statistic varies under the null.",
    ]:
        r = say(text)
    assert r["sam_done"] is True and r["asked"] == 6

    hint = client.post(f"/api/sessions/{sid}/hint", headers=h).json()
    assert hint["messages"][-1]["role"] == "hint"

    end = client.post(f"/api/sessions/{sid}/end", headers=h).json()
    assert end["status"] == "ended"
    assert client.post(f"/api/sessions/{sid}/messages", json={"text": "more"}, headers=h).status_code == 409


def test_cannot_end_without_explaining_and_sessions_are_private(client):
    h, c, by_key = stats_course(client)
    s = client.post(f"/api/concepts/{by_key['sampling-distributions']['id']}/sessions", json={}, headers=h).json()
    assert client.post(f"/api/sessions/{s['id']}/end", headers=h).status_code == 422
    other = signup(client, "other@example.com")
    assert client.get(f"/api/sessions/{s['id']}", headers=other).status_code == 404
    assert client.get(f"/api/courses/{c['id']}/sessions/active", headers=h).json()["id"] == s["id"]
