"""Étape 1 — lancer et explorer."""


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_version(client):
    r = client.get("/version")
    assert r.status_code == 200, f"GET /version a renvoyé {r.status_code} : l'endpoint existe-t-il ?"
    assert r.json() == {"name": "tp-api", "version": "0.1.0"}
