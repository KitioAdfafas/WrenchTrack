import os

import pytest

from conftest import PASSWORD

def test_uses_the_temporary_folder(app, tmp_path):
    assert app.instance_path == str(tmp_path)
    assert os.path.dirname(app.config["DATABASE"]) == str(tmp_path)

@pytest.mark.parametrize("path", ["/", "/jobs/", "/jobs/dashboard", "/jobs/new", "/jobs/1", "/jobs/export.csv"])
def test_pages_need_a_login(app, path):
    response = app.test_client().get(path)
    assert response.status_code == 302
    assert response.location == "/login"

def test_login_checks_the_password(app):
    client = app.test_client()
    client.post("/login", data={"username": "tester", "password": "wrong"})
    assert client.get("/jobs/").status_code == 302
    client.post("/login", data={"username": "tester", "password": PASSWORD})
    assert client.get("/jobs/").status_code == 200

def test_new_job_is_saved_as_received(client, add_job, query):
    job_id = add_job(plate="test-002")
    job = query("SELECT plate, status FROM jobs WHERE id = ?", (job_id,))[0]
    assert tuple(job) == ("TEST-002", "Received")
    assert "TEST-002" in client.get(f"/jobs/{job_id}").text
