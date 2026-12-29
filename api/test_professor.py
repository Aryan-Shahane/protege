from test_feedback import GOOD_SD, setup, teach
from testutil import signup


def _lecture(client, h, concept_id):
    r = client.post(f"/api/concepts/{concept_id}/lecture", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_professor_lectures_and_classmates_ask(client):
    h, c, ids = setup(client)
    lec = _lecture(client, h, ids["sampling-distributions"])
    speakers = [s["speaker"] for s in lec["script"]]
    assert speakers[0] == "professor" and lec["script"][0]["text"].startswith("Today we're covering Sampling distributions.")
    assert [s for s in speakers if s != "professor"] == ["sam", "juno", "rafa", "wren"]
    mistake = next(s for s in lec["script"] if s["kind"] == "mistake")
    assert "One sample is a sampling distribution" in mistake["text"]
    # Each classmate's question is followed by the professor's answer.
    for i, s in enumerate(lec["script"]):
        if s["kind"] == "question":
            assert lec["script"][i + 1]["speaker"] == "professor" and lec["script"][i + 1]["kind"] == "answer"
    assert [m["key"] for m in lec["classmates"]] == ["sam", "juno", "rafa", "wren"]
    # Answers stay on this concept: nothing about power or p-values from elsewhere in the slides.
    for st in lec["script"]:
        if st["speaker"] == "professor":
            assert "Power is" not in st["text"] and "p-value is" not in st["text"]


def test_you_can_ask_the_professor(client):
    h, c, ids = setup(client)
    lec = _lecture(client, h, ids["sampling-distributions"])
    r = client.post(f"/api/lectures/{lec['id']}/ask", json={"text": "Can you give another example?"}, headers=h).json()
    juno = next(i for i, st in enumerate(lec["script"]) if st["speaker"] == "juno")
    assert r["asked"][-1]["answer"] == lec["script"][juno + 1]["text"]  # same as the example answer in the lecture
    r = client.post(f"/api/lectures/{lec['id']}/ask", json={"text": "So one sample is a sampling distribution?"}, headers=h).json()
    assert r["asked"][-1]["answer"].startswith("Careful, that's a common mistake")
    assert client.post(f"/api/lectures/{lec['id']}/ask", json={"text": "  "}, headers=h).status_code == 422
    other = signup(client, "other@example.com")
    assert client.get(f"/api/lectures/{lec['id']}", headers=other).status_code == 404
    assert client.post(f"/api/concepts/{ids['sampling-distributions']}/lecture", headers=other).status_code == 404


def test_quiz_hides_answers_then_grades(client):
    h, c, ids = setup(client)
    lec = _lecture(client, h, ids["sampling-distributions"])
    q = client.post(f"/api/lectures/{lec['id']}/quiz", headers=h).json()
    kinds = [x["kind"] for x in q["questions"]]
    assert kinds[:2] == ["define", "truefalse"] and kinds[-1] == "short" and not q["submitted"]
    assert all("answer" not in x and "explain" not in x for x in q["questions"])
    # Wrong options never mention the concept itself.
    for x in q["questions"]:
        wrong = [o for o in x["options"] if not o.lower().startswith(("the distribution of a statistic", "a sampling distribution is", "true", "false"))]
        assert not any("sampling distribution" in o.lower() for o in wrong), x

    define = q["questions"][0]
    right = next(o for o in define["options"] if o.startswith("The distribution of a statistic"))
    answers = {define["id"]: right, q["questions"][1]["id"]: "True"}
    short = q["questions"][-1]
    answers[short["id"]] = "The distribution of a statistic like the sample mean over many samples of the same size."
    r = client.post(f"/api/quizzes/{q['id']}/submit", json={"answers": answers}, headers=h).json()
    marks = {x["id"]: x["mark"] for x in r["results"]}
    assert marks[define["id"]] == "right" and marks[q["questions"][1]["id"]] == "wrong" and marks[short["id"]] == "right"
    assert r["submitted"] and 0 < r["score"] < 100
    assert {m["key"] for m in r["classmates"]} == {"sam", "juno", "rafa", "wren"} and 1 <= r["rank"] <= 5
    assert all(0 <= m["score"] <= 100 for m in r["classmates"])
    # Once handed in, it stays handed in.
    assert client.post(f"/api/quizzes/{q['id']}/submit", json={"answers": {}}, headers=h).status_code == 409
    assert client.get(f"/api/courses/{c['id']}/quizzes", headers=h).json()[0]["score"] == r["score"]


def test_unit_test_covers_several_concepts(client):
    h, c, ids = setup(client)
    teach(client, h, ids["sampling-distributions"], GOOD_SD)
    t = client.post(f"/api/courses/{c['id']}/unit-test", headers=h).json()
    assert t["kind"] == "test" and len({x["concept"] for x in t["questions"]}) >= 2
    assert sum(1 for x in t["questions"] if x["type"] == "short") == 1
    r = client.post(f"/api/quizzes/{t['id']}/submit", json={"answers": {}}, headers=h).json()
    assert r["score"] == 0 and all(x["mark"] == "wrong" for x in r["results"])
