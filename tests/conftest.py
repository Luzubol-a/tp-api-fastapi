import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

API_KEY = os.getenv("API_KEY", "dev-secret")


@pytest.fixture
def client():
    """Client de test qui envoie toujours la clé d'API (utile à partir de l'étape 5).

    Le `with` déclenche le démarrage de l'appli (lifespan, étape 4).
    """
    with TestClient(app, headers={"X-API-Key": API_KEY}) as c:
        yield c
