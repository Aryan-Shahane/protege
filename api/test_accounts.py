from testutil import signup


def test_signup_signin_and_me(client):
    h = signup(client)
    assert client.get("/api/auth/me", headers=h).json()["email"] == "ana@example.com"
    r = client.post("/api/auth/signin", json={"email": "ANA@example.com", "password": "correct horse"})
    assert r.status_code == 200
    bad = client.post("/api/auth/signin", json={"email": "ana@example.com", "password": "wrong"})
    assert bad.status_code == 401


def test_duplicate_email_and_short_password(client):
    signup(client)
    r = client.post("/api/auth/signup", json={"name": "A", "email": "ana@example.com", "password": "correct horse"})
    assert r.status_code == 409
    r = client.post("/api/auth/signup", json={"name": "B", "email": "b@example.com", "password": "short"})
    assert r.status_code == 422


def test_signout_ends_session(client):
    h = signup(client)
    client.post("/api/auth/signout", headers=h)
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_courses_are_private_to_their_owner(client):
    a = signup(client, "a@example.com")
    b = signup(client, "b@example.com")
    c = client.post("/api/courses", json={"name": "STAT 350", "subject": "Statistics"}, headers=a).json()
    assert [x["name"] for x in client.get("/api/courses", headers=a).json()] == ["STAT 350"]
    assert client.get("/api/courses", headers=b).json() == []
    assert client.get(f"/api/courses/{c['id']}", headers=b).status_code == 404
    r = client.patch(f"/api/courses/{c['id']}", json={"exam_name": "Midterm 2", "exam_date": "2027-02-19"}, headers=a)
    assert r.json()["exam_date"] == "2027-02-19"
