from testutil import make_course, signup


def test_sample_materials_build_the_stats_map(client):
    h = signup(client)
    c = make_course(client, h)
    r = client.post(f"/api/courses/{c['id']}/materials/sample", headers=h)
    assert r.json()["status"] == "ready" and r.json()["page_count"] == 9

    m = client.post(f"/api/courses/{c['id']}/concepts/extract", headers=h).json()
    names = [x["name"] for x in m["concepts"]]
    assert names[0] == "Sampling distributions" and "p-values" in names and len(names) == 9
    assert [g["label"] for g in m["groups"]] == ["Foundations", "Setting up", "Deciding", "Errors", "Connecting"]

    pv = next(x for x in m["concepts"] if x["key"] == "p-values")
    assert pv["status"] == "locked" and pv["source_page"] == 5 and "assuming H0 is true" in pv["source_quote"]
    first = m["concepts"][0]
    assert first["status"] == "available" and first.get("up_next") is True


def test_text_upload_and_generic_map(client):
    h = signup(client)
    c = make_course(client, h, subject="Biology")
    notes = (
        "Cell membranes\nThe membrane is a lipid bilayer that controls what enters the cell.\n\f"
        "Diffusion\nDiffusion moves molecules from high to low concentration without energy.\n\f"
        "Active transport\nActive transport uses ATP to move molecules against their gradient.\n"
    )
    r = client.post(f"/api/courses/{c['id']}/materials", files=[("files", ("bio.txt", notes.encode(), "text/plain"))], headers=h)
    assert r.status_code == 200 and r.json()[0]["page_count"] == 3
    m = client.post(f"/api/courses/{c['id']}/concepts/extract", headers=h).json()
    assert [x["name"] for x in m["concepts"]] == ["Cell membranes", "Diffusion", "Active transport"]
    diffusion = m["concepts"][1]
    assert diffusion["prereq_ids"] == [m["concepts"][0]["id"]]


def test_photo_needs_ocr_and_bad_types_rejected(client):
    h = signup(client)
    c = make_course(client, h)
    r = client.post(f"/api/courses/{c['id']}/materials", files=[("files", ("notes.jpg", b"\xff\xd8fake", "image/jpeg"))], headers=h)
    assert r.json()[0]["status"] == "needs_ocr"
    r = client.post(f"/api/courses/{c['id']}/materials", files=[("files", ("a.exe", b"MZ", "application/octet-stream"))], headers=h)
    assert r.status_code == 415
    assert client.post(f"/api/courses/{c['id']}/concepts/extract", headers=h).status_code == 422


def test_edit_review_and_confirm(client):
    h = signup(client)
    c = make_course(client, h)
    client.post(f"/api/courses/{c['id']}/materials/sample", headers=h)
    m = client.post(f"/api/courses/{c['id']}/concepts/extract", headers=h).json()
    first, second = m["concepts"][0], m["concepts"][1]
    assert client.patch(f"/api/concepts/{first['id']}", json={"name": "Sampling distributions (SDs)"}, headers=h).status_code == 200
    assert client.delete(f"/api/concepts/{second['id']}", headers=h).status_code == 200
    new = client.post(f"/api/courses/{c['id']}/concepts", json={"name": "Bootstrap", "group_index": 4, "prereq_ids": [first["id"]]}, headers=h)
    assert new.status_code == 200
    m = client.post(f"/api/courses/{c['id']}/concepts/confirm", headers=h).json()
    assert m["map_confirmed"] is True and m["total"] == 9
    assert any(x["name"] == "Bootstrap" and x["group_label"] == "Connecting" for x in m["concepts"])

    other = signup(client, "other@example.com")
    assert client.get(f"/api/courses/{c['id']}/concepts", headers=other).status_code == 404
    assert client.delete(f"/api/concepts/{first['id']}", headers=other).status_code == 404
