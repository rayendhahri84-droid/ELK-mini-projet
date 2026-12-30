"""Premiers tests de la API (Sprint 3)."""
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app  # noqa: E402
from routes import upload as upload_module  # noqa: E402
from services import mongo_client  # noqa: E402


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    return app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_index(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Tableau de bord" in response.data
    assert b"ELK Monitoring" in response.data


def test_upload_rejects_bad_extension(client):
    response = client.post(
        "/api/v1/upload",
        data={"file": (io.BytesIO(b"hello"), "logs.exe")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert "Extension non autorisee" in response.get_json()["error"]


def test_upload_valid_csv(client, tmp_path, monkeypatch):
    monkeypatch.setattr(upload_module, "WATCHED_FOLDER", str(tmp_path))
    monkeypatch.setattr(mongo_client, "save_file_metadata", lambda **kwargs: "TEST-1")
    payload = b"@timestamp,level,service,message\n2026-11-26T00:00:00Z,INFO,checkout,ok\n"
    response = client.post(
        "/api/v1/upload",
        data={"file": (io.BytesIO(payload), "logs.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 202
    assert response.get_json()["file_id"] == "TEST-1"
    assert (tmp_path / "logs.csv").exists()


def test_search_fallback_when_services_down(client, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("services down")

    monkeypatch.setattr("routes.search.redis_client.cached_search", boom)
    response = client.get("/api/v1/logs?q=timeout")
    assert response.status_code == 200
    assert response.get_json()["total"] == 0
    assert "warning" in response.get_json()


def test_all_pages_render(client):
    for path in ["/", "/upload", "/search", "/history", "/alerts", "/live", "/kibana", "/login", "/ml"]:
        response = client.get(path)
        assert response.status_code == 200, path
        assert b"ELK" in response.data, path


def test_stats_never_fails(client, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("ES down")

    monkeypatch.setattr("routes.api.es_client.stats", boom)
    response = client.get("/api/v1/stats")
    assert response.status_code == 200
    assert "warning" in response.get_json()


def test_alert_endpoints_fallback(client, monkeypatch):
    def boom():
        raise RuntimeError("mongo down")

    monkeypatch.setattr("routes.api.mongo_client.get_db", boom)
    assert client.get("/api/v1/alert-rules").get_json() == []
    assert client.get("/api/v1/alerts").get_json() == []


def test_ml_stats_fallback(client, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("ES down")

    monkeypatch.setattr("routes.ml.ml_service.stats", boom)
    response = client.get("/api/v1/ml/stats")
    assert response.status_code == 200
    assert response.get_json()["scored"] == 0


def test_live_stats(client):
    data = client.get("/api/v1/live/stats").get_json()
    assert data["interval_seconds"] == 2
    assert isinstance(data["logs_pushed"], int)


def test_upload_rejects_empty_file(client, monkeypatch):
    monkeypatch.setattr(upload_module, "WATCHED_FOLDER", str(Path("/tmp/elk-tests-empty")))
    response = client.post(
        "/api/v1/upload",
        data={"file": (io.BytesIO(b""), "vide.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert "vide" in response.get_json()["error"]
