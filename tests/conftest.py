import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db, init_db

PASSWORD = "only-for-tests"

JOB = {
    "customer_name": "Test Customer",
    "phone": "000 000 000",
    "make": "Volkswagen",
    "model": "Golf",
    "year": "2012",
    "plate": "TEST-001",
    "vin": "",
    "mileage": "180000",
    "engine": "",
    "fuel_type": "diesel",
    "problem": "Will not start",
    "date_received": "2026-10-10",
}

@pytest.fixture
def app(tmp_path, monkeypatch):
    """The app with an empty database in a temporary folder, never the real one."""
    monkeypatch.setenv("SECRET_KEY", "only-for-tests")
    monkeypatch.setenv("SHOP_TIMEZONE", "Europe/Skopje")
    monkeypatch.setenv("CURRENCY", "MKD")

    app = create_app(instance_path=str(tmp_path))
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.app_context():
        init_db()
        db = get_db()
        db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("tester", generate_password_hash(PASSWORD)),
        )
        db.commit()
    return app

@pytest.fixture
def client(app):
    """A browser that is already logged in."""
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 1
    return client

@pytest.fixture
def query(app):
    """Run SQL on the test database and return the rows."""
    def run(sql, params=()):
        with app.app_context():
            db = get_db()
            rows = db.execute(sql, params).fetchall()
            db.commit()
            return rows
    return run

@pytest.fixture
def add_job(client, query):
    """Create a job through the form, optionally put it in a status, and return its id."""
    def add(status="Received", **changes):
        response = client.post("/jobs/new", data={**JOB, **changes})
        assert response.status_code == 302
        job_id = int(response.location.rsplit("/", 1)[1])
        query("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
        return job_id
    return add
