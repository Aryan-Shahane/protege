from test_feedback import teach
from testutil import make_course, signup

GOOD_BIG_O = [
    "It says how the running time grows as the input size n grows, roughly, ignoring constants: O(n) grows in step with n.",
    "No, it isn't exact time. Two O(n) programs can run at different speeds; Big-O only says how each one scales as n grows.",
    "A loop over a list with a nested loop over the same list does n times n steps, so it's O(n^2).",
    "It gets about four times slower, because n squared quadruples when n doubles.",
    "Actually that's wrong: Big-O isn't the exact running time in milliseconds, it says how the time grows as the input size grows.",
    "Picking a database index or planning how a website handles a million users: you need to know what grows when traffic doubles.",
]


def _starter_course(client, h):
    c = make_course(client, h, name="Interview prep", subject="Computer science", unit="", mode="self")
    m = client.post(f"/api/courses/{c['id']}/starter", json={"key": "coding-interview"}, headers=h)
    assert m.status_code == 200, m.text
    return c, {x["key"]: x["id"] for x in m.json()["concepts"]}


def test_starters_are_listed(client):
    starters = client.get("/api/starters").json()
    coding = next(s for s in starters if s["key"] == "coding-interview")
    assert "Two pointers" in coding["concepts"] and coding["for"] == "Interview prep"


def test_starter_course_builds_its_map_and_practice_set(client):
    h = signup(client)
    c, ids = _starter_course(client, h)
    assert list(ids) == ["big-o", "hash-maps", "two-pointers", "sliding-window", "binary-search", "graph-traversal", "dynamic-programming"]
    course = client.get(f"/api/courses/{c['id']}", headers=h).json()
    assert course["mode"] == "self" and course["unit"] == "Coding interview patterns"
    files = client.get(f"/api/courses/{c['id']}/materials", headers=h).json()
    assert sorted(f["role"] for f in files) == ["exam", "slides"]
    qs = client.get(f"/api/courses/{c['id']}/past-questions", headers=h).json()
    assert len(qs) == 8
    by_concept = {}
    for q in qs:
        by_concept.setdefault(q["concept_id"], []).append(q)
    for key in ["big-o", "hash-maps", "two-pointers", "sliding-window", "binary-search", "graph-traversal", "dynamic-programming"]:
        assert ids[key] in by_concept, key
    assert all(q["has_answer"] for q in qs if q["options"])
    # Using it again doesn't add the files twice.
    client.post(f"/api/courses/{c['id']}/starter", json={"key": "coding-interview"}, headers=h)
    assert len(client.get(f"/api/courses/{c['id']}/materials", headers=h).json()) == 2
    assert client.post(f"/api/courses/{c['id']}/starter", json={"key": "nope"}, headers=h).status_code == 404
    other = signup(client, "other@example.com")
    assert client.post(f"/api/courses/{c['id']}/starter", json={"key": "coding-interview"}, headers=other).status_code == 404


def test_teaching_a_pattern_uses_its_rubric_and_links(client):
    h = signup(client)
    c, ids = _starter_course(client, h)
    s = client.post(f"/api/concepts/{ids['hash-maps']}/sessions", json={}, headers=h)
    assert s.status_code == 409  # builds on Big-O, which comes first
    fb = teach(client, h, ids["big-o"], GOOD_BIG_O)
    assert fb["marks"]["C"] == "shown" and fb["marks"]["R"] == "shown", fb["marks"]
    s = client.post(f"/api/concepts/{ids['two-pointers']}/sessions", json={}, headers=h).json()  # unlocked now
    assert any(l["url"] == "https://leetcode.com/problems/valid-palindrome/" for l in s["links"])
    lec = client.post(f"/api/concepts/{ids['dynamic-programming']}/lecture", headers=h).json()
    assert lec["concept"]["links"][0]["site"] == "LeetCode"
    assert any(st["kind"] == "exam" for st in lec["script"])  # the practice set's DP question
    quiz = client.post(f"/api/lectures/{lec['id']}/quiz", headers=h).json()
    assert quiz["questions"][0]["kind"] == "past"


def test_your_own_topic_from_a_list(client):
    h = signup(client)
    c = make_course(client, h, name="Learning Spanish", subject="Other", unit="", mode="self")
    r = client.post(f"/api/courses/{c['id']}/outline", json={"topics": ["1. Present tense", "- Ser vs estar", "Ser vs estar", "", "Preterite"]}, headers=h)
    assert r.status_code == 200, r.text
    concepts = r.json()["concepts"]
    assert [x["name"] for x in concepts] == ["Present tense", "Ser vs estar", "Preterite"]
    assert concepts[0]["status"] != "locked" and concepts[1]["status"] == "locked"  # each builds on the one before
    assert client.post(f"/api/courses/{c['id']}/outline", json={"topics": ["  "]}, headers=h).status_code == 422
    assert client.post(f"/api/courses/{c['id']}/outline", json={"topics": [f"Topic {i}" for i in range(25)]}, headers=h).status_code == 422
    other = signup(client, "other@example.com")
    assert client.post(f"/api/courses/{c['id']}/outline", json={"topics": ["x"]}, headers=other).status_code == 404
    assert client.post("/api/courses", json={"name": "x", "mode": "bootcamp"}, headers=h).status_code == 422
