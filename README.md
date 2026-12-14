# TP — Ta première API : servir un agent de feux avec FastAPI

**Durée** : 2 h à 3 h · **Prérequis** : Python ≥ 3.10, VS Code, à l'aise en Python

Tu construis pas à pas une API web qui expose un agent de contrôle de feux : un client envoie l'état d'un carrefour (les files d'attente), l'API répond la phase à mettre au vert.

À la fin, tu sauras :
- concevoir un contrat d'API : endpoints, méthodes, entrées/sorties, codes de statut ;
- valider les entrées avec Pydantic ;
- charger un modèle une seule fois au démarrage et le servir ;
- protéger un endpoint avec une clé d'API ;
- tester une API automatiquement (pytest) et à la main (VS Code).

## Mode d'emploi

Chaque étape a son fichier de tests dans `tests/`. **Une étape est validée quand ses tests sont verts.** Au départ, seuls les tests de `/health` passent (endpoint fourni en exemple) : s'ils sont verts, ton installation marche.

Tu ne modifies qu'un fichier : `app/main.py`. Bloqué ? Des indices sont repliés sous chaque étape.

```
tp-api-fastapi/
├── app/
│   ├── main.py         ← ton code, à compléter étape par étape
│   └── agent.py        ← agent « pré-entraîné » fourni (ne pas modifier)
├── models/agent.json   ← poids de l'agent
├── tests/              ← un fichier de tests par étape
├── requetes.http       ← requêtes prêtes à envoyer depuis VS Code
├── COURS.md            ← le cours complet (HTTP, REST, FastAPI)
└── .vscode/            ← config VS Code (tests, debug, extensions)
```

---

## Rappels de cours

> Ceci est l'aide-mémoire. Le cours complet et détaillé est dans [`COURS.md`](COURS.md).

Une **requête** = méthode + URL + en-têtes + (parfois) un corps JSON. Une **réponse** = code de statut + en-têtes + corps JSON.

```http
POST /predict HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
X-API-Key: dev-secret

{"queues": [12, 3, 7, 0]}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"phase": 0}
```

| Méthode | Intention |
|---|---|
| `GET` | lire (ne modifie rien) |
| `POST` | envoyer des données à traiter, créer |
| `PUT` / `PATCH` | remplacer / modifier |
| `DELETE` | supprimer |

| Code | Sens |
|---|---|
| `200` | OK |
| `201` | ressource créée |
| `401` | pas authentifié |
| `404` | ressource introuvable |
| `422` | données qui ne respectent pas le contrat |
| `500` | le serveur a planté |

`2xx` : tout va bien · `4xx` : erreur du client · `5xx` : erreur du serveur.

**FastAPI en 5 points**
- `@app.get("/chemin")`, `@app.post(...)` : associe une fonction à une méthode + une URL (un *endpoint*).
- Un paramètre typé par une classe Pydantic est lu dans le corps JSON et validé automatiquement (sinon `422`).
- `{param}` dans le chemin devient un paramètre de la fonction : `/intersections/{intersection_id}`.
- `raise HTTPException(status_code=404, detail="...")` renvoie une erreur propre.
- Ce que tu `return` (dict, liste, objet Pydantic) est converti en JSON.

---

## Étape 0 — Installation (10 min)

1. *File > Open Folder…* → `tp-api-fastapi`.
2. Accepte les **extensions recommandées** (popup en bas à droite) : Python, Python Debugger, REST Client.
3. *Terminal > New Terminal*, puis crée et active un environnement virtuel :

   ```bash
   # macOS / Linux
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   ```powershell
   # Windows (PowerShell)
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

4. Installe les dépendances : `pip install -r requirements.txt`
5. `Ctrl+Shift+P` (`Cmd+Shift+P` sur Mac) → **Python: Select Interpreter** → choisis `.venv`.
6. Lance les tests : `pytest`

   Attendu : 2 tests verts (ceux de `/health`), 27 rouges. Tu peux aussi les lancer depuis l'onglet **Testing** de VS Code (icône fiole), étape par étape.

---

## Étape 1 — Lancer et explorer (20 min)

Lance le serveur (il se recharge à chaque sauvegarde) :

```bash
fastapi dev app/main.py
```

Laisse ce terminal ouvert et ouvre-en un second pour la suite.

- http://127.0.0.1:8000/docs : la doc interactive générée par FastAPI. Teste `/health` avec *Try it out*.
- http://127.0.0.1:8000/openapi.json : le contrat de ton API au format standard OpenAPI. C'est ce que `/docs` affiche.
- Dans `requetes.http`, clique sur **Send Request** au-dessus de la première requête.
- Va sur http://127.0.0.1:8000/toto : quel code de statut ?

**À coder** : `GET /version`, qui renvoie `{"name": "tp-api", "version": "0.1.0"}`.

**Valider** : `pytest tests/test_etape1_explorer.py`

---

## Étape 2 — Le contrat : `POST /predict` (30 min)

Le client envoie la file d'attente (en véhicules) devant chacune des **4 phases** du carrefour ; l'API répond la phase à mettre au vert.

```
Entrée : {"queues": [12, 3, 7, 0]}
Sortie : {"phase": 0}
```

**À coder**
1. Une classe Pydantic `Observation` pour l'entrée : **exactement 4 valeurs**, **toutes ≥ 0**.
2. Une classe Pydantic `Action` pour la sortie (`phase: int`), déclarée comme `response_model`.
3. L'endpoint `POST /predict`. Politique provisoire : la phase qui a la plus longue file (le vrai agent arrive à l'étape 4).

**Valider** : `pytest tests/test_etape2_predict.py`, puis envoie les requêtes de l'étape 2 de `requetes.http` et lis le message d'erreur du `422` : Pydantic l'a écrit pour toi.

<details>
<summary>Indice 1 — la structure</summary>

```python
from pydantic import BaseModel

class Observation(BaseModel):
    queues: list[float]

class Action(BaseModel):
    phase: int

@app.post("/predict", response_model=Action)
def predict(obs: Observation):
    ...
```
</details>

<details>
<summary>Indice 2 — les contraintes</summary>

Regarde `Field(min_length=..., max_length=...)` et le type `NonNegativeFloat`, tous deux importables depuis `pydantic`.
</details>

> **Pourquoi valider ?** Sans contrat strict, un client qui envoie 3 valeurs fait planter ton modèle (`500`) ou, pire, obtient une réponse absurde sans le savoir. Avec Pydantic, il reçoit un `422` qui explique son erreur, et ton code ne voit jamais de données invalides.

---

## Étape 3 — Ressources et paramètres d'URL (20 min)

Une API REST s'organise autour de **ressources**. Ici : les carrefours, déjà définis dans le dictionnaire `INTERSECTIONS` de `main.py`.

**À coder**
- `GET /intersections` → la liste des carrefours.
- `GET /intersections/{intersection_id}` → un carrefour, ou **`404`** s'il n'existe pas.

**Valider** : `pytest tests/test_etape3_intersections.py`

<details>
<summary>Indice</summary>

```python
from fastapi import HTTPException

raise HTTPException(status_code=404, detail="Carrefour inconnu")
```
</details>

---

## Étape 4 — Brancher le vrai agent (30 min)

`app/agent.py` contient un agent « pré-entraîné » : un Q-network linéaire, `Q(s) = W·s + b`, action = `argmax Q`. Ses poids sont dans `models/agent.json`.

```python
from app.agent import LinearQAgent

agent = LinearQAgent.load(AGENT_PATH)   # AGENT_PATH est déjà défini dans main.py
agent.act([10, 3, 8, 0])                # -> 2
agent.q_values([10, 3, 8, 0])           # -> [10.375, 5.75, 11.75, 2.75]
```

Note que l'agent ne choisit pas la plus longue file : il a appris à favoriser la phase 2.

**Règle d'or** : on charge un modèle **une seule fois, au démarrage du serveur**, jamais à chaque requête. Charger un vrai DQN prend des secondes ; une requête doit prendre des millisecondes.

**À coder**
1. Une fonction `lifespan` qui charge l'agent au démarrage et le range dans `app.state.agent`.
2. `/predict` utilise l'agent (fini la politique provisoire).
3. La réponse inclut aussi les valeurs Q : `{"phase": 2, "q_values": [10.375, 5.75, 11.75, 2.75]}`.

**Valider** : `pytest tests/test_etape4_agent.py`, et vérifie que l'étape 2 est toujours verte.

<details>
<summary>Indice 1 — lifespan</summary>

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    ...      # exécuté au démarrage
    yield
    ...      # exécuté à l'arrêt

app = FastAPI(lifespan=lifespan)   # lifespan doit être défini avant cette ligne
```
</details>

<details>
<summary>Indice 2 — utiliser l'agent dans l'endpoint</summary>

`app.state.agent` est accessible depuis n'importe quel endpoint de `main.py`. Pense à ajouter `q_values: list[float]` à `Action`.
</details>

> Dans un vrai projet, c'est ici que tu mets le `torch.load(...)` de ton DQN et le `model.eval()`. Le reste de l'API ne change pas d'une ligne : c'est tout l'intérêt du contrat.

---

## Étape 5 — Protéger l'API avec une clé (20 min)

Pour l'instant, n'importe qui peut appeler `/predict`. On exige un en-tête `X-API-Key`, dont la valeur attendue est lue dans la variable d'environnement `API_KEY` (par défaut : `dev-secret`).

**À coder**
- Sur `POST /predict` : clé absente ou fausse → **`401`**.
- `/health`, `/version` et `/intersections` restent publics.

**Valider** : `pytest tests/test_etape5_cle_api.py`, puis la dernière requête de `requetes.http`.

<details>
<summary>Indice</summary>

Écris une fonction `verifier_cle(x_api_key: str | None = Header(default=None))` qui lève une `HTTPException(status_code=401, ...)` si la clé ne correspond pas, puis branche-la sur l'endpoint : `@app.post("/predict", ..., dependencies=[Depends(verifier_cle)])`. FastAPI déduit le nom de l'en-tête (`X-API-Key`) du nom du paramètre.
</details>

> Ne jamais écrire une vraie clé en dur dans le code ni la commiter : variable d'environnement ou gestionnaire de secrets.

---

## Bonus — Tout le réseau (sans tests)

Ton réseau compte 16 carrefours, un agent par carrefour. Conçois l'API qui les pilote :
- un appel par carrefour (`POST /intersections/{intersection_id}/predict`) ?
- ou un seul appel pour tout le réseau (`POST /network/predict`) ?

Écris le contrat (méthode, URL, JSON d'entrée et de sortie), implémente-le, et note les compromis : nombre d'allers-retours réseau, inférence en batch, comportement si un seul carrefour envoie des données invalides.

---

## Déboguer dans VS Code

1. Arrête `fastapi dev` (`Ctrl+C`) : le débogueur utilise le même port.
2. Pose un point d'arrêt dans `predict` (clic à gauche du numéro de ligne).
3. `F5` → **API (debug)**.
4. Envoie une requête depuis `requetes.http` : l'exécution s'arrête sur ton point d'arrêt et tu inspectes `obs` comme dans n'importe quel script.

## Pour aller plus loin

- Écrire tes propres tests (inspire-toi de `tests/`).
- Conteneuriser l'API avec Docker et la déployer.
- Ajouter des logs et mesurer la latence de `/predict`.
