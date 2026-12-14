"""TP API — ton code. Complète-le étape par étape en suivant le README."""

from pathlib import Path

from fastapi import FastAPI

AGENT_PATH = Path(__file__).resolve().parent.parent / "models" / "agent.json"  # sert à l'étape 4

# Étape 4 : c'est ici que tu brancheras lifespan=... (à définir juste au-dessus).
app = FastAPI(title="TP API — agent de feux", version="0.1.0")


# ── Étape 1 ──────────────────────────────────────────────────────────────
# Exemple fourni : une fonction associée à GET /health.
# Le dict renvoyé est converti en JSON par FastAPI.
@app.get("/health")
def health():
    return {"status": "ok"}


# TODO étape 1 : GET /version -> {"name": "tp-api", "version": "0.1.0"}


# ── Étape 2 ──────────────────────────────────────────────────────────────
# TODO : classes Pydantic Observation (entrée) et Action (sortie)
# TODO : POST /predict -> phase qui a la plus longue file (provisoire)


# ── Étape 3 ──────────────────────────────────────────────────────────────
INTERSECTIONS = {
    "A1": {"id": "A1", "name": "Carrefour de la gare", "n_phases": 4},
    "B2": {"id": "B2", "name": "Carrefour du centre", "n_phases": 4},
    "C3": {"id": "C3", "name": "Carrefour nord", "n_phases": 4},
}

# TODO : GET /intersections et GET /intersections/{intersection_id} (404 si inconnu)


# ── Étape 4 ──────────────────────────────────────────────────────────────
# TODO : charger l'agent UNE fois au démarrage (lifespan) dans app.state.agent,
#        l'utiliser dans /predict et renvoyer aussi les q_values


# ── Étape 5 ──────────────────────────────────────────────────────────────
# TODO : sur POST /predict, exiger l'en-tête X-API-Key
#        (valeur attendue : variable d'environnement API_KEY, défaut "dev-secret"), sinon 401
