from testutil import make_course, signup


def setup(client):
    h = signup(client)
    c = make_course(client, h)
    client.post(f"/api/courses/{c['id']}/materials/sample", headers=h)
    m = client.post(f"/api/courses/{c['id']}/concepts/extract", headers=h).json()
    return h, c, {x["key"]: x["id"] for x in m["concepts"]}


def call_next(client, h, r):
    """Call on the first raised hand, like a teacher picking the next question."""
    if r.get("hands"):
        return client.post(f"/api/sessions/{r['id']}/call", json={"student": r["hands"][0]["student"]}, headers=h).json()
    return r


def teach(client, h, concept_id, answers):
    s = client.post(f"/api/concepts/{concept_id}/sessions", json={}, headers=h).json()
    for a in answers:
        r = client.post(f"/api/sessions/{s['id']}/messages", json={"text": a}, headers=h).json()
        call_next(client, h, r)
    client.post(f"/api/sessions/{s['id']}/end", headers=h)
    return client.get(f"/api/sessions/{s['id']}/feedback", headers=h).json()


GOOD_SD = [
    "It's the distribution of a statistic like the sample mean across all possible samples of the same size.",
    "No. One sample is just data; the sampling distribution comes from repeating the sampling many times.",
    "Average commute times: survey 50 commuters many times and see how the sample mean varies between surveys.",
    "It gets narrower, with less spread, because averages of bigger samples vary less.",
    "To judge if a result is surprising we compare it to how the statistic varies when nothing is going on.",
]


def test_good_session_shows_all_dimensions_and_unlocks(client):
    h, c, ids = setup(client)
    fb = teach(client, h, ids["sampling-distributions"], GOOD_SD)
    assert fb["marks"] == {"C": "shown", "A": "shown", "R": "shown", "T": "shown"}
    assert all(d["evidence"] for d in fb["dimensions"])
    assert fb["rubric_version"] and fb["number"] == 1

    m = client.get(f"/api/courses/{c['id']}/concepts", headers=h).json()
    by = {x["key"]: x for x in m["concepts"]}
    assert by["sampling-distributions"]["status"] == "shown"
    assert by["standard-error"]["status"] == "available"  # unlocked by its prerequisite
    assert m["by_dimension"]["C"]["shown"] == 1


def test_weak_answers_get_partial_and_not_yet(client):
    h, c, ids = setup(client)
    fb = teach(client, h, ids["sampling-distributions"], ["It's about samples and the mean of the data I collected."])
    assert fb["marks"]["C"] == "partial"
    assert fb["marks"]["A"] == "not_yet" and fb["marks"]["R"] == "not_yet"
    assert next(d for d in fb["dimensions"] if d["key"] == "A")["confidence"] == "low"


def test_misconception_found_then_fixed(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    teach(client, h, ids["standard-error"], [
        "The standard error is the standard deviation of a statistic's sampling distribution, and it depends on sample size n.",
        "It's not the data's SD. The SD describes individuals and the SE describes the sample mean.",
        "Test scores: with s = 10 and n = 25, the SE of the mean is 10 divided by the square root of 25, which is 2.",
        "It halves, because SE goes down with the square root of n.",
        "Dividing by the SE puts the difference on a common scale.",
    ])
    teach(client, h, ids["hypotheses"], [
        "The null is the claim of no effect; the alternative is the effect we look for evidence of, and we test against the null.",
        "Yes, if we fail to reject, that proves the null is true.",
    ])
    hyp = teach(client, h, ids["hypotheses"], [
        "The null says no effect or no difference. The alternative says there is an effect. We assume the null and look for evidence to reject it.",
        "No, failing to reject just means not enough evidence against the null.",
        "A tutoring program study: H0 says mean score change = 0, Ha says the mean change is greater than 0 for students.",
        "Then I'd use a one-sided test with greater than in the alternative, so only one direction counts.",
        "Clinical trials for a new drug in a hospital use the same setup.",
    ])
    miscs = {m["key"]: m["status"] for m in hyp["misconceptions"]}
    assert miscs == {"accept-null": "fixed"}
    assert hyp["number"] == 2


def test_feedback_needs_ended_session_and_owner(client):
    h, c, ids = setup(client)
    s = client.post(f"/api/concepts/{ids['sampling-distributions']}/sessions", json={}, headers=h).json()
    assert client.get(f"/api/sessions/{s['id']}/feedback", headers=h).status_code == 409
    assert client.get(f"/api/courses/{c['id']}/feedback/latest", headers=h).json() == {"session_id": None}
    client.post(f"/api/sessions/{s['id']}/messages", json={"text": "It's the distribution of a statistic."}, headers=h)
    client.post(f"/api/sessions/{s['id']}/end", headers=h)
    assert client.get(f"/api/courses/{c['id']}/feedback/latest", headers=h).json() == {"session_id": s["id"]}
    other = signup(client, "other@example.com")
    assert client.get(f"/api/sessions/{s['id']}/feedback", headers=other).status_code == 404
