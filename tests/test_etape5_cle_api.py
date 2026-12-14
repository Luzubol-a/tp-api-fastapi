"""Étape 5 — protéger l'API avec une clé."""

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

CLE = os.getenv("API_KEY", "dev-secret")
CORPS = {"queues": [12, 3, 7, 0]}


@pytest.fixture
def anonyme():
    """Client SANS en-tête X-API-Key."""
    with TestClient(app) as c:
        yield c


def test_sans_cle_401(anonyme):
    r = anonyme.post("/predict", json=CORPS)
    assert r.status_code == 401, f"Sans clé : attendu 401, reçu {r.status_code}"


def test_mauvaise_cle_401(anonyme):
    r = anonyme.post("/predict", json=CORPS, headers={"X-API-Key": "pas-la-bonne"})
    assert r.status_code == 401, f"Mauvaise clé : attendu 401, reçu {r.status_code}"


def test_bonne_cle_200(anonyme):
    r = anonyme.post("/predict", json=CORPS, headers={"X-API-Key": CLE})
    assert r.status_code == 200, f"Bonne clé : attendu 200, reçu {r.status_code}"


@pytest.mark.parametrize("chemin", ["/health", "/version", "/intersections"])
def test_endpoints_publics(anonyme, chemin):
    r = anonyme.get(chemin)
    assert r.status_code == 200, f"{chemin} doit rester public (reçu {r.status_code})"
