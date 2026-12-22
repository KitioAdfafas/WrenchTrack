import pytest

SCRIPT = 'src="/static/submit_once.js" defer'

def test_script_is_served_without_login(app):
    assert app.test_client().get("/static/submit_once.js").status_code == 200

def test_login_page_loads_the_script(app):
    assert SCRIPT in app.test_client().get("/login").text

@pytest.mark.parametrize("path", ["/jobs/new", "/jobs/{id}", "/jobs/dashboard", "/jobs/"])
def test_pages_with_forms_load_the_script(client, add_job, path):
    job_id = add_job()
    assert SCRIPT in client.get(path.format(id=job_id)).text
