"""Tests unitaires sans dependance aux services externes (Sprint 6)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from routes.auth import check_password, hash_password  # noqa: E402
from services import es_client  # noqa: E402


def test_password_hashing_roundtrip():
    stored = hash_password("motdepasse123")
    assert stored != "motdepasse123"
    assert "$" in stored
    assert check_password("motdepasse123", stored)
    assert not check_password("mauvais", stored)


def test_build_query_with_all_filters():
    query = es_client.build_query(q="timeout", level="ERROR", service="payment-api",
                                  date_from="2026-11-01", date_to="2026-11-30")
    filters = query["bool"]["filter"]
    should = query["bool"]["must"][0]["bool"]["should"]
    assert any("multi_match" in clause for clause in should)
    assert any("wildcard" in clause for clause in should)
    assert len(filters) == 3
    assert any("term" in clause for clause in filters)
    assert any("range" in clause for clause in filters)


def test_build_query_empty_uses_match_all():
    query = es_client.build_query()
    assert query["bool"]["must"] == [{"match_all": {}}]
    assert query["bool"]["filter"] == []


def test_cache_key_is_stable_and_discriminant():
    a = es_client.cache_key(q="timeout", level="ERROR")
    b = es_client.cache_key(level="ERROR", q="timeout")
    c = es_client.cache_key(q="fraude", level="ERROR")
    assert a == b
    assert a != c
    assert a.startswith("cache:search:")


def test_generator_produces_valid_files(tmp_path):
    import json
    import subprocess

    script = Path(__file__).resolve().parents[1] / "scripts" / "generate_logs.py"
    subprocess.run([sys.executable, str(script), "-n", "5", "-o", str(tmp_path)], check=True,
                   capture_output=True)
    csv_file = tmp_path / "logs_transactions.csv"
    json_file = tmp_path / "logs_events.json"
    assert csv_file.exists() and csv_file.stat().st_size > 0
    data = json.loads(json_file.read_text())
    assert len(data) == 5
    assert all("fraud_score" in row and "@timestamp" in row for row in data)
