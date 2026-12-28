"""Helpers shared by the API tests."""


def signup(client, email="ana@example.com"):
    r = client.post("/api/auth/signup", json={"name": "Ana", "email": email, "password": "correct horse"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def make_course(client, headers, **extra):
    body = {"name": "STAT 350", "subject": "Statistics", "unit": "Hypothesis testing", **extra}
    r = client.post("/api/courses", json=body, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()
