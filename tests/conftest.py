
import pytest

from werkzeug.security import generate_password_hash

from app import app as flask_app
from db import init_db, get_db


@pytest.fixture
def app(tmp_path):
    flask_app.config.update(
        TESTING=True,
        DATABASE=str(tmp_path / "test.sqlite"),
        SECRET_KEY="test-secret-key"
    )

    with flask_app.app_context():
        init_db()

        database = get_db()

        # Create a test customer
        database.execute(
            """
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
            """,
            (
                "ana",
                generate_password_hash("test-pass"),
                "customer"
            )
        )

        database.commit()

    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username, password="test-pass"):
    return client.post(
        "/login",
        data={
            "username": username,
            "password": password
        },
        follow_redirects=True
    )
