"""GET /readyz: does the API role reach this cell's tables? No sign-in, no details."""

import psycopg
import pytest
from fastapi.testclient import TestClient

from solo_decisions.app import create_app
from solo_decisions.auth import TokenVerifier


def test_readyz_is_200_when_the_api_role_reaches_its_tables(client):
    response = client.get("/readyz")
    assert (response.status_code, response.json()) == (200, {"status": "ready"})
    assert response.headers["cache-control"] == "no-store"


def test_readyz_is_503_on_a_database_without_the_tables(cluster, keys, platform):
    app = create_app(
        lambda: cluster.connect("postgres", "postgres"),
        TokenVerifier(keys[1], "empire-platform-test"),
        platform,
    )
    response = TestClient(app).get("/readyz")
    assert (response.status_code, response.json()) == (503, {"status": "not_ready"})


@pytest.mark.parametrize(
    "error",
    [
        psycopg.OperationalError("host db.internal refused"),
        SystemExit("set DECISIONS_DB_URL_API"),
    ],
)
def test_readyz_is_503_without_a_reason_when_the_database_is_gone(
    keys, platform, error
):
    def gone():
        raise error

    app = create_app(gone, TokenVerifier(keys[1], "empire-platform-test"), platform)
    client = TestClient(app)
    response = client.get("/readyz")
    assert (response.status_code, response.json()) == (503, {"status": "not_ready"})
    assert client.get("/health").status_code == 200
