import re

import pytest

from app import jobs
from app.status import STATUSES

def press_move(client, job_id, shown, **data):
    """Press the Move button on a page that showed the job in this status."""
    return client.post(
        f"/jobs/{job_id}/advance",
        data={"from_status": shown, **data},
        follow_redirects=True,
    )

@pytest.fixture
def status_of(query):
    def read(job_id):
        return query("SELECT status FROM jobs WHERE id = ?", (job_id,))[0]["status"]
    return read

@pytest.fixture
def history_of(query):
    def read(job_id):
        rows = query("SELECT to_status FROM status_history WHERE job_id = ? ORDER BY id", (job_id,))
        return [row["to_status"] for row in rows]
    return read

def test_one_press_moves_one_step(client, add_job, status_of, history_of):
    job_id = add_job()
    press_move(client, job_id, "Received")
    assert status_of(job_id) == "Diagnosing"
    assert history_of(job_id) == ["Received", "Diagnosing"]

def test_double_tap_moves_one_step(client, add_job, status_of, history_of):
    job_id = add_job()
    press_move(client, job_id, "Received")
    second = press_move(client, job_id, "Received")
    assert status_of(job_id) == "Diagnosing"
    assert history_of(job_id) == ["Received", "Diagnosing"]
    assert "This job is already in Diagnosing." in second.text

@pytest.mark.parametrize("shown", ["Received", "Ready", "Nonsense", ""])
def test_out_of_date_page_changes_nothing(client, add_job, status_of, history_of, shown):
    job_id = add_job(status="Repairing")
    page = press_move(client, job_id, shown)
    assert status_of(job_id) == "Repairing"
    assert history_of(job_id) == ["Received"]
    assert "This job is already in Repairing." in page.text

def test_page_without_the_field_changes_nothing(client, add_job, status_of):
    job_id = add_job()
    client.post(f"/jobs/{job_id}/advance")
    assert status_of(job_id) == "Received"

def test_presses_at_the_same_instant_count_once(client, add_job, history_of, monkeypatch):
    """Both presses read the job as Ready before either one saves."""
    job_id = add_job(status="Ready")
    client.post(f"/jobs/{job_id}/parts", data={"name": "Pump", "quantity": "1", "price": "5000"})
    read_job = jobs.get_job_or_404
    monkeypatch.setattr(jobs, "get_job_or_404", lambda job_id: {**read_job(job_id), "status": "Ready"})
    press_move(client, job_id, "Ready")
    press_move(client, job_id, "Ready")
    assert history_of(job_id) == ["Received", "Picked up"]
    page = client.get("/jobs/dashboard").text
    assert "5000.00 MKD" in page
    assert "10000.00 MKD" not in page

def test_whole_way_to_picked_up(client, add_job, status_of, history_of):
    job_id = add_job()
    for shown in STATUSES[:-1]:
        press_move(client, job_id, shown)
    assert status_of(job_id) == "Picked up"
    assert history_of(job_id) == STATUSES
    assert "This job is already picked up." in press_move(client, job_id, "Ready").text

@pytest.mark.parametrize("path", ["/jobs/", "/jobs/dashboard", "/jobs/{id}"])
def test_every_move_button_sends_its_status(client, add_job, path):
    job_id = add_job(status="Waiting for parts")
    page = client.get(path.format(id=job_id)).text
    form = re.search(rf'<form[^>]*/jobs/{job_id}/advance".*?</form>', page, re.S).group()
    assert 'name="from_status" value="Waiting for parts"' in form

@pytest.mark.parametrize("target, expected", [
    ("/jobs/?q=golf", "/jobs/?q=golf"),
    ("https://example.com", "/jobs/"),
    ("//example.com", "/jobs/"),
])
def test_move_returns_to_a_page_on_this_site(client, add_job, target, expected):
    job_id = add_job()
    response = client.post(f"/jobs/{job_id}/advance", data={"from_status": "Received", "next": target})
    assert response.location == expected
