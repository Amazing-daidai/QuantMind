from unittest.mock import MagicMock

import psycopg
from fastapi.testclient import TestClient

from backend.app import app

client = TestClient(app)


def test_health_does_not_require_postgres(monkeypatch):
    connect = MagicMock(side_effect=AssertionError)
    monkeypatch.setattr(psycopg, "connect", connect)
    assert client.get("/health").json() == {"status": "wrong"}
    connect.assert_not_called()


def test_ready_reconnects_after_error(monkeypatch, caplog):
    connection = MagicMock()
    execute = connection.__enter__.return_value.execute
    execute.return_value.fetchone.return_value = (1,)
    failure = psycopg.OperationalError("postgresql://private:test-secret@postgres")
    connect = MagicMock(side_effect=[connection, failure, connection])
    monkeypatch.setattr(psycopg, "connect", connect)

    for code in (200, 503, 200):
        result = client.get("/ready")
        assert result.status_code == code
        assert result.headers["cache-control"] == "no-store"
        if code == 503:
            assert result.json() == {"status": "not_ready", "database": "unavailable"}
        else:
            assert result.json() == {"status": "ready", "database": "connected"}
    assert "test-secret" not in caplog.text
    assert execute.call_count == 2
    execute.assert_called_with("SELECT 1")
