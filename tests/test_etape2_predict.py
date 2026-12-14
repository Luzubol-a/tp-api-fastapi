"""Étape 2 — le contrat de POST /predict."""

import pytest

# Cas où « plus longue file » et l'agent de l'étape 4 donnent la même phase :
# ces tests restent valables une fois l'agent branché.
CAS_VALIDES = [
    pytest.param([12, 3, 7, 0], 0, id="phase-0"),
    pytest.param([1, 8, 2, 0], 1, id="phase-1"),
    pytest.param([0, 1, 6, 0], 2, id="phase-2"),
    pytest.param([0, 0, 0, 5], 3, id="phase-3"),
    pytest.param([0.5, 2.25, 1.0, 0.0], 1, id="decimaux"),
]

ENTREES_INVALIDES = [
    pytest.param({"queues": "beaucoup"}, id="pas-une-liste"),
    pytest.param({"queues": [1, 2, 3]}, id="3-valeurs"),
    pytest.param({"queues": [1, 2, 3, 4, 5]}, id="5-valeurs"),
    pytest.param({"queues": [1, -2, 3, 4]}, id="file-negative"),
    pytest.param({}, id="champ-manquant"),
]


@pytest.mark.parametrize("queues, phase_attendue", CAS_VALIDES)
def test_predict_entree_valide(client, queues, phase_attendue):
    r = client.post("/predict", json={"queues": queues})
    assert r.status_code == 200, f"POST /predict a renvoyé {r.status_code} : l'endpoint existe-t-il ?"
    phase = r.json()["phase"]
    assert isinstance(phase, int), "phase doit être un entier"
    assert phase == phase_attendue


@pytest.mark.parametrize("corps", ENTREES_INVALIDES)
def test_predict_refuse_entree_invalide(client, corps):
    r = client.post("/predict", json=corps)
    assert r.status_code == 422, f"Entrée invalide {corps} : attendu 422, reçu {r.status_code}"
