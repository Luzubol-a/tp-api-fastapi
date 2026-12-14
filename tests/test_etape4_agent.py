"""Étape 4 — brancher le vrai agent."""

from pathlib import Path

import pytest

from app.agent import LinearQAgent
from app.main import app

AGENT = LinearQAgent.load(Path(__file__).resolve().parents[1] / "models" / "agent.json")

OBSERVATIONS = [[12, 3, 7, 0], [10, 3, 8, 0], [6, 6, 5, 0], [2, 9, 9, 1], [0, 0, 0, 5]]


def test_agent_charge_au_demarrage(client):
    assert isinstance(getattr(app.state, "agent", None), LinearQAgent), (
        "L'agent doit être chargé au démarrage dans app.state.agent (voir lifespan)"
    )


@pytest.mark.parametrize("queues", OBSERVATIONS, ids=lambda q: "-".join(map(str, q)))
def test_predict_utilise_l_agent(client, queues):
    r = client.post("/predict", json={"queues": queues})
    assert r.status_code == 200, f"POST /predict a renvoyé {r.status_code}"
    assert r.json()["phase"] == AGENT.act(queues), "La phase doit venir de l'agent (agent.act)"


def test_l_agent_ne_suit_pas_la_plus_longue_file(client):
    r = client.post("/predict", json={"queues": [10, 3, 8, 0]})
    assert r.status_code == 200, f"POST /predict a renvoyé {r.status_code}"
    assert r.json()["phase"] == 2, "Ici l'agent choisit la phase 2, pas la plus longue file (phase 0)"


def test_reponse_contient_les_q_values(client):
    queues = [10, 3, 8, 0]
    r = client.post("/predict", json={"queues": queues})
    assert r.status_code == 200, f"POST /predict a renvoyé {r.status_code}"
    q_values = r.json().get("q_values")
    assert q_values is not None, "La réponse doit contenir q_values (pense à mettre à jour Action)"
    assert q_values == pytest.approx(AGENT.q_values(queues))
