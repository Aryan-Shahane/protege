import io

from pasttests import split_questions
from test_feedback import setup
from testutil import signup

# Laid out like a real past final: sections that restart their numbering,
# answer bubbles, a question with lettered parts, and an answer key at the end.
EXAM = """STAT 350 Midterm: Spring 2025
Name:
1 Multiple Choice (4 pts)
Circle one answer for each question.
1. (1 point) Which of these best describes a p-value?
\u00a9 The chance the null hypothesis is true
\u00a9 How surprising the data would be if the null hypothesis were true
\u00a9 The significance level
2. (1 point) Which value is the Type I error rate we accept?
\u00a9 The p-value
\u00a9 \u03b1, the significance level
Page 1
\f2 Short Questions (6 pts)
Answer in at most two sentences.
1. (2 points) What does a p-value represent?
2. (2 points) What is the diff-
erence between a Type I error and a Type II error?
3. (2 points) A study measures reading time.
(a) State the null and alternative hypotheses.
(b) Which test would you use?
Answer key
1. B
2. B
"""


def _upload(client, h, course_id, name, data, role="exam"):
    r = client.post(f"/api/courses/{course_id}/materials", headers=h, data={"role": role}, files={"files": (name, io.BytesIO(data), "application/octet-stream")})
    assert r.status_code == 200, r.text
    return r.json()[0]


def test_split_questions_handles_sections_bubbles_parts_and_key():
    qs = split_questions(EXAM.split("\f"))
    assert [(q["section"], q["number"]) for q in qs] == [("Multiple Choice", "1"), ("Multiple Choice", "2"), ("Short Questions", "1"), ("Short Questions", "2"), ("Short Questions", "3")]
    assert qs[0]["text"] == "Which of these best describes a p-value?"  # points removed
    assert len(qs[0]["options"]) == 3 and qs[0]["answer"].startswith("How surprising")  # letter B from the key
    assert qs[1]["answer"].startswith("\u03b1")
    assert "Circle one" not in qs[1]["text"] and "Answer in at most" not in qs[1]["text"]  # section instructions skipped
    assert "difference" in qs[3]["text"]  # hyphenated line joined
    assert qs[4]["options"] == [] and "(a) State the null" in qs[4]["text"]  # parts aren't answer choices
    assert qs[2]["page"] == 2


def test_past_exam_is_split_linked_and_kept_out_of_slides(client):
    h, c, ids = setup(client)
    before = client.get(f"/api/courses/{c['id']}/concepts", headers=h).json()["concepts"]
    m = _upload(client, h, c["id"], "midterm.txt", EXAM.encode())
    assert m["role"] == "exam" and m["question_count"] == 5
    qs = client.get(f"/api/courses/{c['id']}/past-questions", headers=h).json()
    by_text = {q["text"]: q for q in qs}
    assert by_text["What does a p-value represent?"]["concept_id"] == ids["p-values"]
    assert by_text["Which value is the Type I error rate we accept?"]["concept_id"] is not None
    # Rebuilding the map ignores the exam: same concepts, and links survive.
    after = client.post(f"/api/courses/{c['id']}/concepts/extract", headers=h).json()["concepts"]
    assert [x["key"] for x in after] == [x["key"] for x in before]
    new_ids = {x["key"]: x["id"] for x in after}
    qs = client.get(f"/api/courses/{c['id']}/past-questions", headers=h).json()
    assert next(q for q in qs if q["text"] == "What does a p-value represent?")["concept_id"] == new_ids["p-values"]
    # You can move a question to another concept, or mark the file as slides instead.
    q = qs[0]
    r = client.patch(f"/api/past-questions/{q['id']}", json={"concept_id": new_ids["power"]}, headers=h)
    assert r.status_code == 200 and r.json()["concept"] == "Power"
    r = client.patch(f"/api/materials/{m['id']}", json={"role": "slides"}, headers=h)
    assert r.json()["role"] == "slides" and client.get(f"/api/courses/{c['id']}/past-questions", headers=h).json() == []
    # Private to you.
    other = signup(client, "other@example.com")
    assert client.get(f"/api/courses/{c['id']}/past-questions", headers=other).status_code == 404
    assert client.patch(f"/api/materials/{m['id']}", json={"role": "exam"}, headers=other).status_code == 404
    assert client.patch(f"/api/past-questions/{q['id']}", json={"concept_id": None}, headers=other).status_code == 404


def test_quiz_and_lecture_use_past_questions(client):
    h, c, ids = setup(client)
    _upload(client, h, c["id"], "midterm.txt", EXAM.encode())
    lec = client.post(f"/api/concepts/{ids['p-values']}/lecture", headers=h).json()
    exam = next(s for s in lec["script"] if s["kind"] == "exam")
    assert "past exam (midterm.txt" in exam["text"] and exam["board"]["title"].startswith("Past exam")
    quiz = client.post(f"/api/lectures/{lec['id']}/quiz", headers=h).json()
    first = quiz["questions"][0]
    assert first["kind"] == "past" and first["source"].startswith("midterm.txt")
    assert "answer" not in first  # still hidden until you hand it in
    kinds = [q["kind"] for q in quiz["questions"]]
    assert kinds.count("past") == 2 and "short" not in kinds  # a real written question replaces the generic one
    answers = {}
    for q in quiz["questions"]:
        if q["type"] == "mc":
            answers[q["id"]] = next((o for o in q["options"] if o.startswith("How surprising")), q["options"][-1])
        else:
            answers[q["id"]] = "It's how surprising data at least this extreme would be if the null hypothesis were true."
    res = client.post(f"/api/quizzes/{quiz['id']}/submit", json={"answers": answers}, headers=h).json()
    marks = {r["id"]: r for r in res["results"]}
    assert marks["0"]["mark"] == "right" and marks["0"]["explain"].startswith("Answer key")
    written = next(r for r in res["results"] if quiz["questions"][int(r["id"])]["kind"] == "past" and quiz["questions"][int(r["id"])]["type"] == "short")
    assert written["mark"] in ("right", "half") and "no answer key" in written["explain"]


def test_lecture_steps_point_at_slides_and_the_board(client):
    h, c, ids = setup(client)
    lec = client.post(f"/api/concepts/{ids['standard-error']}/lecture", headers=h).json()
    intro = lec["script"][0]
    assert intro["slide"]["page"] >= 1 and intro["slide"]["material_id"]
    assert intro["board"]["title"] and intro["board"]["lines"]
    mistake = next(s for s in lec["script"] if s["kind"] == "mistake")
    assert mistake["board"]["struck"] == 0
    assert lec["script"][-1]["board"]["title"].startswith("Recap")


def test_original_slides_are_served_only_to_you(client):
    from pypdf import PdfWriter

    h, c, ids = setup(client)
    buf = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.write(buf)
    pdf = _upload(client, h, c["id"], "week3.pdf", buf.getvalue(), role="slides")
    assert pdf["has_file"] is True
    r = client.get(f"/api/materials/{pdf['id']}/file", headers=h)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    sample = client.get(f"/api/courses/{c['id']}/materials", headers=h).json()[0]
    assert sample["has_file"] is False
    assert client.get(f"/api/materials/{sample['id']}/file", headers=h).status_code == 404
    page = client.get(f"/api/materials/{sample['id']}/pages/2", headers=h).json()
    assert page["page"] == 2 and page["text"]
    assert client.get(f"/api/materials/{sample['id']}/pages/999", headers=h).json()["page"] == sample["page_count"]
    other = signup(client, "other@example.com")
    assert client.get(f"/api/materials/{pdf['id']}/file", headers=other).status_code == 404
    assert client.get(f"/api/materials/{sample['id']}/pages/1", headers=other).status_code == 404
