# Cours — Les API web, de HTTP à FastAPI

Ce cours accompagne le TP (`README.md`). Il couvre ce qu'il faut pour comprendre, concevoir et tester une API web : le protocole HTTP, la structure des requêtes et des réponses, les méthodes, les codes de statut, JSON, la conception REST, le contrat OpenAPI, la sécurité, et la façon dont FastAPI traduit tout ça en Python.

Les échanges HTTP montrés ici ont été relevés sur l'API du TP une fois terminée (étape 5), pas inventés.

Durée de lecture : environ 1 h. Pour naviguer, utilise la vue *Outline* de VS Code ou le bouton de plan en haut du fichier sur GitHub.

**Sommaire**

1. Une API, c'est quoi ?
2. Le trajet d'une requête
3. L'URL
4. La requête
5. La réponse
6. Les méthodes HTTP
7. Les codes de statut
8. JSON
9. Concevoir une API REST
10. Le contrat : OpenAPI
11. Sécurité
12. Côté serveur : uvicorn, FastAPI, Pydantic
13. Tester une API
14. Teste-toi
15. Glossaire

---

## 1. Une API, c'est quoi ?

Une API (*Application Programming Interface*) est la porte d'entrée qu'un programme offre aux autres programmes. Elle est définie par un **contrat** : les entrées acceptées, leur forme, ce qui est renvoyé, et les erreurs possibles. Celui qui appelle n'a pas besoin de savoir comment c'est fait derrière.

Le mot recouvre plusieurs réalités :

| | API de bibliothèque | TraCI (SUMO) | API web |
|---|---|---|---|
| Exemple d'appel | `np.argmax(q)` | `traci.trafficlight.setPhase("B2", 2)` | `POST /predict` |
| Où tourne le code appelé | dans ton processus | dans le processus SUMO | sur un serveur, n'importe où |
| Transport | simple appel de fonction | TCP, protocole binaire propre à SUMO | TCP, protocole HTTP, données en JSON |
| Qui peut appeler | ton script Python | un client TraCI (Python, C++, Java…) | tout programme qui parle HTTP |

TraCI, c'est déjà du client-serveur : SUMO écoute sur un port, ton script s'y connecte et envoie des commandes. Une API web reprend la même idée avec un protocole universel, HTTP, que tous les langages et tous les outils savent parler. Dans la suite, « API » veut dire API web.

**Pourquoi c'est utile**

- **Découpler** : le modèle (torch, poids, GPU) vit sur un serveur, et le client n'installe rien.
- **Ouvrir** : un dashboard en JavaScript, un script Python, un outil no-code ou le système d'un client peuvent tous l'appeler.
- **Contrôler** : tu exposes seulement ce que tu veux, à qui tu veux.
- **Faire évoluer sans casser** : tu remplaces le DQN par un PPO ; tant que le contrat ne change pas, aucun client ne s'en aperçoit.

**Vocabulaire de base**

- **Client** : le programme qui envoie la requête (ton script, un navigateur, curl).
- **Serveur** : le programme qui écoute et répond (ton appli FastAPI, servie par uvicorn).
- **Endpoint** : une méthode + un chemin, par exemple `POST /predict`. C'est l'unité de base d'une API.
- **Ressource** : une « chose » exposée par l'API et identifiée par une URL, par exemple `/intersections/B2`.

---

## 2. Le trajet d'une requête

```
 Client                                                 Serveur
 requests.post(...)                                uvicorn + FastAPI
     │                                                     │
     │  1. DNS : api.exemple.fr → adresse IP               │
     │  2. connexion TCP vers IP:port ────────────────────>│
     │  3. HTTPS seulement : négociation TLS ─────────────>│
     │  4. requête HTTP : POST /predict + JSON ───────────>│  5. uvicorn lit la requête
     │                                                     │  6. FastAPI : routage, validation,
     │                                                     │     ta fonction, sérialisation
     │<──────────────────── 7. réponse HTTP : 200 + JSON ──│
```

En local (`127.0.0.1`), il n'y a ni DNS ni TLS : seules les étapes 2 et 4 à 7 ont lieu.

Deux propriétés à retenir :

- **HTTP est sans état** (*stateless*) : le serveur ne se souvient pas de la requête précédente. Chaque requête doit contenir tout ce qu'il faut pour être traitée, authentification comprise : c'est pour ça que la clé d'API est envoyée à chaque appel. La connexion TCP peut être réutilisée d'une requête à l'autre (*keep-alive*), mais chaque requête reste indépendante.
- **Les versions de HTTP changent le transport, pas le sens.** HTTP/1.1 est du texte, HTTP/2 du binaire multiplexé, HTTP/3 passe par QUIC (sur UDP). Méthodes, en-têtes et codes de statut restent les mêmes : tout ce cours s'applique aux trois.

---

## 3. L'URL

```
https://api.exemple.fr:8443/v1/intersections/B2/history?from=2026-11-01&limit=50#top
```

| Partie | Dans l'exemple | Rôle |
|---|---|---|
| Schéma | `https` | `http` (en clair) ou `https` (chiffré) |
| Hôte | `api.exemple.fr` | la machine ; `localhost` ou `127.0.0.1` désignent ta propre machine |
| Port | `8443` | le programme visé sur cette machine ; par défaut 80 en `http`, 443 en `https` |
| Chemin | `/v1/intersections/B2/history` | la ressource visée |
| Query string | `?from=2026-11-01&limit=50` | des paramètres `clé=valeur`, séparés par `&` |
| Fragment | `#top` | utilisé par le navigateur seulement, jamais envoyé au serveur |

**Paramètre de chemin ou de query ?** Si, sans lui, l'URL ne désigne plus la bonne ressource, c'est un paramètre de chemin (`/intersections/B2`). S'il précise, filtre ou trie, c'est un paramètre de query (`?zone=nord`).

**Encodage** : les caractères spéciaux sont encodés dans une URL (espace → `%20`, `é` → `%C3%A9`). Les bibliothèques s'en chargent : `requests.get(url, params={"zone": "centre ville"})`.

**`127.0.0.1` ou `0.0.0.0` ?** Côté serveur, c'est l'adresse sur laquelle on écoute. `fastapi dev` écoute sur `127.0.0.1` : seule ta machine peut l'appeler. `fastapi run` écoute sur `0.0.0.0`, c'est-à-dire sur toutes les interfaces réseau : c'est ce qu'il faut dans un conteneur ou sur un serveur, pour être joignable de l'extérieur.

---

## 4. La requête

Voici la requête réellement envoyée par curl à l'API du TP (`curl -v` affiche l'échange brut) :

```http
POST /predict HTTP/1.1
Host: 127.0.0.1:8000
User-Agent: curl/8.5.0
Accept: */*
Content-Type: application/json
X-API-Key: dev-secret
Content-Length: 25

{"queues": [10, 3, 8, 0]}
```

Elle a trois parties.

**1. La ligne de requête** : la méthode (`POST`), le chemin avec son éventuelle query string (`/predict`), la version (`HTTP/1.1`).

**2. Les en-têtes** (*headers*) : des paires `Nom: valeur`, une par ligne. Les noms ne sont pas sensibles à la casse. Les plus courants :

| En-tête | Rôle |
|---|---|
| `Host` | le site visé sur cette machine (obligatoire en HTTP/1.1) |
| `Content-Type` | le format du corps envoyé : `application/json` (formulaire HTML : `application/x-www-form-urlencoded` ; envoi de fichiers : `multipart/form-data`) |
| `Content-Length` | la taille du corps en octets, calculée par la bibliothèque |
| `Accept` | les formats acceptés en réponse (`*/*` = tout) |
| `Authorization` | les identifiants, le plus souvent `Bearer <jeton>` |
| `X-API-Key` | en-tête personnalisé pour la clé d'API (le préfixe `X-` est une convention historique) |
| `User-Agent` | qui appelle : `curl/8.5.0`, `python-requests/2.x`… |

**3. Une ligne vide, puis le corps** (*body* ou *payload*) : les données. Il est optionnel : une requête `GET` n'en a pas.

Si `Content-Type` ne correspond pas au corps, le serveur ne sait pas le lire : envoyer un formulaire au lieu de JSON à `/predict` renvoie un `422`.

### Où placer une donnée ?

Une requête offre quatre emplacements, chacun avec son rôle :

| Emplacement | Exemple | À utiliser pour |
|---|---|---|
| Chemin | `/intersections/B2` | identifier une ressource |
| Query string | `?zone=nord&limit=20` | filtrer, trier, paginer, passer des options |
| En-tête | `X-API-Key: dev-secret` | les métadonnées : authentification, format, traçage |
| Corps | `{"queues": [10, 3, 8, 0]}` | les données structurées ou volumineuses |

Un exemple qui utilise les quatre : demander une décision pour le carrefour B2, en mode debug, avec authentification.

```http
POST /intersections/B2/predict?debug=true HTTP/1.1
Host: 127.0.0.1:8000
X-API-Key: dev-secret
Content-Type: application/json

{"queues": [10, 3, 8, 0]}
```

> Ne mets jamais de secret dans l'URL : elle finit dans les logs des serveurs et des proxys, et dans l'historique du navigateur. Les secrets vont dans les en-têtes.

---

## 5. La réponse

La réponse réellement renvoyée par l'API du TP à la requête de la section 4 :

```http
HTTP/1.1 200 OK
date: Thu, 26 Nov 2026 18:01:03 GMT
server: uvicorn
content-length: 47
content-type: application/json

{"phase":2,"q_values":[10.375,5.75,11.75,2.75]}
```

Même structure que la requête :

**1. La ligne de statut** : la version, le code (`200`), le texte (`OK`). Le code est fait pour les programmes, le texte pour les humains.

**2. Les en-têtes.** uvicorn écrit leurs noms en minuscules, ce qui revient au même. Les plus utiles :

| En-tête | Rôle |
|---|---|
| `Content-Type` | le format du corps renvoyé |
| `Content-Length` | sa taille en octets |
| `Location` | après un `201`, l'URL de la ressource créée |
| `Retry-After` | avec un `429` ou un `503`, dans combien de temps réessayer |
| `Cache-Control` | si la réponse peut être mise en cache, et combien de temps |
| `Access-Control-Allow-Origin` | l'autorisation CORS (section 11) |

**3. Le corps** : le JSON renvoyé, ou rien du tout (code `204`).

### Les réponses d'erreur

FastAPI renvoie toujours ses erreurs sous la forme `{"detail": ...}`. Pour une `HTTPException`, `detail` contient ton message :

```json
{"detail": "Carrefour Z9 inconnu"}
```

Pour une erreur de validation (`422`), `detail` est une liste qui dit précisément ce qui ne va pas. Réponse réelle à `{"queues": [12, -3, 7]}`, mise en forme :

```json
{"detail": [{"type": "greater_than_equal",
             "loc": ["body", "queues", 1],
             "msg": "Input should be greater than or equal to 0",
             "input": -3,
             "ctx": {"ge": 0.0}}]}
```

`loc` se lit comme un chemin : dans le corps, champ `queues`, élément d'indice 1.

---

## 6. Les méthodes HTTP

La méthode dit ce que le client veut faire de la ressource.

| Méthode | Sens | Corps | Sûre | Idempotente | Exemple |
|---|---|---|---|---|---|
| `GET` | lire | non | oui | oui | `GET /intersections/B2` |
| `POST` | créer, ou soumettre des données à traiter | oui | non | non | `POST /intersections`, `POST /predict` |
| `PUT` | remplacer entièrement | oui | non | oui | `PUT /intersections/B2` |
| `PATCH` | modifier en partie | oui | non | pas forcément | `PATCH /intersections/B2` |
| `DELETE` | supprimer | en général non | non | oui | `DELETE /intersections/B2` |
| `HEAD` | comme `GET`, sans le corps | non | oui | oui | vérifier qu'une ressource existe |
| `OPTIONS` | demander ce qui est permis | non | oui | oui | envoyée automatiquement par les navigateurs (CORS) |

**Sûre** : ne modifie rien côté serveur. Un cache, un robot d'indexation ou un préchargement peuvent l'appeler sans risque.

**Idempotente** : l'envoyer une fois ou dix fois laisse le serveur dans le même état. C'est ce qui permet de relancer une requête après une coupure réseau : si la réponse d'un `DELETE` s'est perdue, le renvoyer ne fait pas de dégât, alors que renvoyer un `POST` de création peut créer un doublon.

**`PUT` ou `PATCH` ?**

```http
PUT /intersections/B2
Content-Type: application/json

{"id": "B2", "name": "Place centrale", "n_phases": 4}
```

remplace toute la ressource : un champ omis est perdu ou remis à sa valeur par défaut.

```http
PATCH /intersections/B2
Content-Type: application/json

{"name": "Place centrale"}
```

ne modifie que le nom.

> **Pourquoi `/predict` est un `POST` alors qu'il ne modifie rien ?** Parce qu'on envoie des données structurées dans le corps, et qu'un `GET` n'a pas de corps. Encoder une observation dans la query string serait fragile et limité en taille. C'est la convention pour l'inférence de modèles : `POST /predict`.

Une route existe, mais pas avec cette méthode ? Le serveur répond `405 Method Not Allowed`. Ouvre http://127.0.0.1:8000/predict dans ton navigateur, qui envoie un `GET` : tu obtiens `{"detail":"Method Not Allowed"}`.

---

## 7. Les codes de statut

Le premier chiffre donne la famille :

| Famille | Sens | Ce que doit faire le client |
|---|---|---|
| `1xx` | information (rare : `101` pour passer en WebSocket) | rien de particulier |
| `2xx` | succès | utiliser la réponse |
| `3xx` | redirection | suivre l'URL de l'en-tête `Location` |
| `4xx` | erreur du client | corriger la requête : la renvoyer telle quelle ne servira à rien |
| `5xx` | erreur du serveur | réessayer plus tard, de préférence avec une attente croissante |

Les codes à connaître :

| Code | Nom | Quand | Exemple |
|---|---|---|---|
| `200` | OK | succès avec un corps | `GET /health` |
| `201` | Created | ressource créée (avec `Location`) | `POST /intersections` |
| `202` | Accepted | accepté, traité plus tard | `POST /trainings` lance un entraînement long |
| `204` | No Content | succès sans corps | `DELETE /intersections/B2` |
| `301` / `308` | Moved Permanently / Permanent Redirect | la ressource a déménagé | une ancienne URL d'API |
| `302` / `307` | Found / Temporary Redirect | redirection temporaire | FastAPI renvoie `307` si tu appelles `/intersections/` au lieu de `/intersections` |
| `304` | Not Modified | ta copie en cache est à jour | navigateurs, CDN |
| `400` | Bad Request | requête invalide (usage générique) | paramètres incohérents entre eux |
| `401` | Unauthorized | **non authentifié** : identifiants absents ou faux | `POST /predict` sans clé |
| `403` | Forbidden | authentifié, mais pas autorisé | une clé en lecture seule qui tente un `DELETE` |
| `404` | Not Found | ressource ou route inexistante | `GET /intersections/Z9` |
| `405` | Method Not Allowed | la route existe, mais pas avec cette méthode | `GET /predict` |
| `409` | Conflict | conflit avec l'état actuel | créer un carrefour dont l'id existe déjà |
| `415` | Unsupported Media Type | format de corps non pris en charge | envoyer du XML à une API JSON |
| `422` | Unprocessable Content | données qui ne respectent pas le contrat | `{"queues": [1, 2, 3]}` |
| `429` | Too Many Requests | trop d'appels (limitation de débit) | un client trop bavard |
| `500` | Internal Server Error | exception non gérée dans ton code | un bug dans `predict` |
| `502` | Bad Gateway | le proxy placé devant l'API a reçu une réponse invalide | l'API a planté derrière nginx |
| `503` | Service Unavailable | indisponible temporairement | surcharge, maintenance, modèle pas encore chargé |
| `504` | Gateway Timeout | le proxy a attendu trop longtemps | une inférence trop lente |

> FastAPI renvoie `422` pour toute requête qui ne passe pas la validation, y compris un JSON mal formé (virgule en trop, guillemets simples) : `{"type": "json_invalid", "msg": "JSON decode error", ...}`.

**Les bons réflexes**

- **Le code doit dire la vérité.** Ne renvoie jamais `200` avec `{"error": "..."}` dans le corps : les clients, les relances automatiques et le monitoring se fient au code.
- **401 ou 403 ?** `401` : on ne sait pas qui tu es. `403` : on sait qui tu es, et c'est non.
- **Côté client** : sur un `4xx`, corrige la requête. Sur un `5xx` ou un `429`, réessaie avec une attente croissante (*backoff*), et seulement si la requête est idempotente.

En FastAPI :

```python
@app.post("/intersections", status_code=201)       # code de succès autre que 200
def create_intersection(...): ...

raise HTTPException(status_code=409, detail="Ce carrefour existe déjà")   # erreur choisie
```

Une exception non gérée donne automatiquement un `500`, et une validation ratée un `422`.

---

## 8. JSON

JSON (*JavaScript Object Notation*) est le format d'échange de presque toutes les API web : du texte lisible, avec six types de valeurs.

```json
{
  "id": "B2",
  "name": "Carrefour du centre",
  "n_phases": 4,
  "queues": [10, 3, 8.5, 0],
  "active": true,
  "zone": null
}
```

| JSON | Python |
|---|---|
| objet `{"clé": valeur}` | `dict` |
| tableau `[...]` | `list` (un `tuple` devient aussi un tableau) |
| chaîne `"..."` | `str` |
| nombre `12`, `8.5`, `-1e3` | `int` ou `float` |
| `true` / `false` | `True` / `False` |
| `null` | `None` |

**Règles de syntaxe** : guillemets doubles uniquement, pas de virgule après le dernier élément, pas de commentaires, et des clés toujours en chaînes (le `dict` Python `{1: "a"}` devient `{"1": "a"}`).

**Pièges fréquents en ML** (comportements testés avec FastAPI 0.165) :

1. **Pas de NaN ni d'infini en JSON.** Si ton modèle produit un NaN, un dict brut provoque un `500`, et une réponse validée par un `response_model` Pydantic transforme silencieusement le NaN en `null`. Dans les deux cas, contrôle les sorties du modèle (`math.isfinite`) avant de répondre.
2. **Les types numpy et torch ne sont pas du JSON.** Dans un dict brut, `np.int64` et `np.ndarray` provoquent un `500` (`np.float64` passe, car c'est une sous-classe de `float`). Un `response_model` convertit, mais le réflexe le plus sûr est de convertir toi-même : `int(np.argmax(q))`, `q.tolist()`, `tensor.item()`.
3. **Pas de type date.** On échange des chaînes au format ISO 8601, par exemple `"2026-11-26T18:01:03Z"`. Pydantic convertit les `datetime` dans les deux sens.

---

## 9. Concevoir une API REST

REST (*Representational State Transfer*, défini par Roy Fielding en 2000) est un style d'architecture : des **ressources** identifiées par des URL, manipulées avec les **méthodes HTTP standard**, échangées sous forme de **représentations** (JSON), **sans état**. En pratique, ça donne quelques règles simples.

1. **Des noms, pas des verbes.** `GET /intersections`, pas `GET /getIntersections` : le verbe, c'est la méthode.
2. **Les collections au pluriel, les éléments par identifiant.** `/intersections`, `/intersections/B2`.
3. **Une hiérarchie pour les sous-ressources.** `/intersections/B2/phases`, `/intersections/B2/history`.
4. **Les actions hors CRUD en `POST` sur une sous-ressource.** `POST /intersections/B2/predict`, `POST /models/dqn-v1/reload`.
5. **Filtrer, trier et paginer avec la query string.** `GET /intersections?zone=nord&sort=name&limit=20&offset=40`.
6. **Des codes de statut honnêtes et un format d'erreur unique** pour toute l'API.
7. **Une seule convention de nommage dans le JSON** : `snake_case` (habitude Python) ou `camelCase` (habitude JavaScript), jamais un mélange.
8. **Versionner dès le départ** (`/v1/...`), et ne créer une `v2` que pour des changements cassants (section 10).

Voici à quoi ressemblerait une version complète de l'API du TP :

| Méthode | URL | Rôle | Codes possibles |
|---|---|---|---|
| `GET` | `/v1/intersections?zone=nord` | lister, avec un filtre optionnel | 200 |
| `POST` | `/v1/intersections` | créer | 201, 409, 422 |
| `GET` | `/v1/intersections/{id}` | lire | 200, 404 |
| `PATCH` | `/v1/intersections/{id}` | modifier | 200, 404, 422 |
| `DELETE` | `/v1/intersections/{id}` | supprimer | 204, 404 |
| `POST` | `/v1/intersections/{id}/predict` | décision de l'agent | 200, 401, 404, 422 |
| `GET` | `/v1/health` | supervision | 200, 503 |

**Les alternatives à REST**

| Style | Principe | Quand l'utiliser |
|---|---|---|
| REST + JSON | ressources + méthodes HTTP | le choix par défaut |
| GraphQL | un seul endpoint ; le client décrit exactement les champs qu'il veut | interfaces riches, données très reliées entre elles |
| gRPC | appels de fonctions typés, en binaire (Protobuf), sur HTTP/2 | microservices internes, faible latence ; serveurs d'inférence (par exemple NVIDIA Triton) |
| WebSocket | connexion persistante et bidirectionnelle | temps réel, par exemple un dashboard de trafic en direct |

---

## 10. Le contrat : OpenAPI

OpenAPI est un format standard (JSON ou YAML) qui décrit une API HTTP : ses endpoints, ses paramètres, les schémas de ses entrées et sorties, ses codes de réponse, son authentification. FastAPI le génère à partir de tes annotations de type :

- http://127.0.0.1:8000/openapi.json : le contrat brut ;
- http://127.0.0.1:8000/docs : Swagger UI, la doc interactive construite à partir de ce contrat ;
- http://127.0.0.1:8000/redoc : une autre présentation du même contrat.

Voici ce que FastAPI publie pour la classe `Observation` de la solution du TP. Les contraintes Pydantic font partie du contrat :

```json
{
  "title": "Observation",
  "type": "object",
  "required": ["queues"],
  "properties": {
    "queues": {
      "title": "Queues",
      "type": "array",
      "items": {"type": "number", "minimum": 0.0},
      "minItems": 4,
      "maxItems": 4
    }
  }
}
```

Ce contrat sert de documentation toujours à jour et de base aux tests. Il permet aussi de générer automatiquement des clients dans d'autres langages, avec des outils comme `openapi-generator`.

**Changements cassants ou non**

| Non cassant | Cassant |
|---|---|
| ajouter un endpoint | supprimer ou renommer un endpoint |
| ajouter un champ dans une réponse (`q_values` à l'étape 4) | renommer ou supprimer un champ (`phase` → `action`) |
| ajouter un champ optionnel en entrée | rendre obligatoire un champ d'entrée |
| assouplir une contrainte | changer un type (`phase` : `int` → `str`) ou durcir une contrainte |

Un changement cassant impose une nouvelle version (`/v2`), l'ancienne restant disponible le temps que les clients migrent. De leur côté, les clients bien écrits ignorent les champs qu'ils ne connaissent pas : c'est ce qui rend l'ajout de champs sans danger.

---

## 11. Sécurité

**HTTPS.** C'est HTTP à l'intérieur d'une connexion chiffrée par TLS. Personne ne peut lire ni modifier les échanges (sans HTTPS, la clé d'API circule en clair), et le certificat prouve que le serveur est bien celui qu'il prétend être. En local sur `127.0.0.1`, HTTP suffit ; en production, HTTPS est obligatoire. Il est en général géré par un *reverse proxy* (nginx, Traefik, Caddy) ou par la plateforme cloud, pas par FastAPI lui-même.

**Authentification**

| Méthode | En-tête | Usage |
|---|---|---|
| Clé d'API | `X-API-Key: ...` | de machine à machine, simple (le TP) |
| Jeton Bearer (souvent un JWT, obtenu via OAuth2) | `Authorization: Bearer eyJ...` | utilisateurs, expiration, droits fins |
| Basic | `Authorization: Basic <base64(user:motdepasse)>` | outils internes ; base64 n'est pas un chiffrement, donc HTTPS obligatoire |

**Les règles de base**

- Les secrets vivent dans des variables d'environnement ou un gestionnaire de secrets : jamais dans le code, jamais dans le dépôt Git (ajoute `.env` au `.gitignore`), jamais dans l'URL. Une clé qui a fuité se révoque, il ne suffit pas de l'effacer après coup.
- Valide toutes les entrées, y compris leur taille : sans `max_length`, un client peut envoyer un tableau de dix millions de valeurs.
- Limite le débit par client (réponse `429`) pour protéger le serveur et ton GPU.

**CORS.** Par défaut, un navigateur interdit au JavaScript d'une page servie depuis une origine (schéma + hôte + port, par exemple `http://localhost:5173`) de lire les réponses d'une API située sur une autre origine (`http://127.0.0.1:8000`), sauf si l'API l'autorise explicitement avec des en-têtes `Access-Control-Allow-Origin`. C'est une protection propre aux navigateurs : curl, Python ou VS Code ne sont pas concernés. C'est pour ça qu'un appel peut marcher depuis `requests` et échouer depuis ton dashboard. Avec FastAPI :

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],   # l'origine de ton front
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 12. Côté serveur : uvicorn, FastAPI, Pydantic

```
requête HTTP
     │
     ▼
 uvicorn      serveur ASGI : écoute le port, lit le protocole HTTP
     │
     ▼
 FastAPI      framework : routage, validation (Pydantic), sérialisation
     │
     ▼
 predict()    ta fonction : le calcul (ici, l'agent)
     │
     ▼
réponse HTTP, renvoyée au client
```

- **uvicorn** est le serveur : il gère les connexions réseau et le protocole HTTP, puis passe chaque requête à l'application par l'interface standard ASGI.
- **FastAPI** est le framework : il trouve la fonction à appeler (routage), valide les entrées, convertit la sortie en JSON et génère la doc. Il s'appuie sur Starlette pour la partie HTTP et sur Pydantic pour la validation.
- `fastapi dev` lance uvicorn sur `127.0.0.1` avec rechargement automatique ; `fastapi run` le lance en mode production, sur `0.0.0.0` et sans rechargement.

**Comment FastAPI sait où chercher chaque paramètre**

```python
@app.post("/intersections/{intersection_id}/predict", response_model=Action)
def predict_for(
    intersection_id: str,                           # chemin : son nom apparaît dans la route
    obs: Observation,                               # corps : c'est un modèle Pydantic
    debug: bool = False,                            # query : type simple absent de la route (?debug=true)
    x_api_key: str | None = Header(default=None),   # en-tête : Header() lit X-API-Key
):
    ...
```

| Concept HTTP | En FastAPI |
|---|---|
| méthode + chemin | `@app.get("/intersections")`, `@app.post(...)`, `@app.put(...)`, `@app.patch(...)`, `@app.delete(...)` |
| paramètre de chemin | `{intersection_id}` dans la route + un argument du même nom |
| paramètre de query | un argument de type simple, absent de la route, avec une valeur par défaut s'il est optionnel |
| corps JSON | un argument typé par un modèle Pydantic |
| en-tête | `Header()` |
| code de succès | `status_code=201` dans le décorateur |
| erreur | `raise HTTPException(status_code=..., detail=...)` |
| contrat de sortie | `response_model=...` |
| logique commune (authentification…) | `dependencies=[Depends(...)]` |
| ressources chargées au démarrage | `lifespan` |

**`def` ou `async def` ?** FastAPI exécute les fonctions `def` dans un pool de threads, et les `async def` directement sur sa boucle d'événements. Règle simple : le calcul bloquant (inférence torch, numpy) va dans un `def`. Un `async def` ne se justifie que si tu fais des `await` (appel à une autre API avec `httpx.AsyncClient`, base de données asynchrone). Un calcul lourd dans un `async def` bloque tout le serveur pendant toute sa durée.

**En production**, la chaîne ressemble à ceci : client → reverse proxy (HTTPS) → conteneur Docker qui lance `fastapi run` → ton application. Pour encaisser plus de charge, on lance plusieurs *workers* : ce sont des processus séparés, et chacun charge sa propre copie du modèle via `lifespan`. Garde-le en tête pour la mémoire GPU.

---

## 13. Tester une API

**Le navigateur** ne sait envoyer que des `GET` quand tu tapes une URL. C'est pratique pour `/health`, `/intersections` ou `/docs`, mais insuffisant pour le reste.

**Swagger UI** (`/docs`) propose un bouton *Try it out* sur chaque endpoint, avec le corps et les en-têtes pré-remplis d'après le contrat.

**curl**, en ligne de commande :

```bash
curl -i http://127.0.0.1:8000/intersections/B2       # -i : affiche le statut et les en-têtes de la réponse

curl -i -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-secret" \
  -d '{"queues": [10, 3, 8, 0]}'
```

`curl -v` affiche tout l'échange brut, requête comprise : c'est ainsi qu'ont été relevés les exemples de ce cours. Sous Windows PowerShell, utilise `curl.exe` (et non l'alias `curl`) ; comme les guillemets du JSON y sont pénibles, préfère alors `requetes.http` ou Python.

**REST Client dans VS Code** : c'est le fichier `requetes.http` du TP. Une requête par bloc, des blocs séparés par `###`, des variables (`@base`), et un clic sur *Send Request*.

**Python, avec requests** :

```python
import requests

r = requests.post(
    "http://127.0.0.1:8000/predict",
    json={"queues": [10, 3, 8, 0]},          # sérialise en JSON et ajoute Content-Type
    headers={"X-API-Key": "dev-secret"},
    timeout=5,                               # sans timeout, requests peut attendre indéfiniment
)
print(r.status_code)                         # 200
r.raise_for_status()                         # lève une exception en cas de 4xx ou 5xx
print(r.json())                              # {'phase': 2, 'q_values': [10.375, 5.75, 11.75, 2.75]}
```

**Tests automatisés, avec pytest et TestClient** : `TestClient` appelle l'application directement, sans lancer de serveur ni passer par le réseau. C'est ce qu'utilisent les tests du TP :

```python
from fastapi.testclient import TestClient

from app.main import app


def test_refuse_trois_valeurs():
    with TestClient(app, headers={"X-API-Key": "dev-secret"}) as client:   # le with déclenche lifespan
        r = client.post("/predict", json={"queues": [1, 2, 3]})
        assert r.status_code == 422
```

---

## 14. Teste-toi

Réponds de tête avant d'ouvrir la réponse.

<details>
<summary>1. Quelles sont les parties d'une requête HTTP ?</summary>

La ligne de requête (méthode, chemin, version), les en-têtes, une ligne vide, puis le corps, qui est optionnel.
</details>

<details>
<summary>2. Où places-tu l'identifiant d'un carrefour, un filtre par zone, une clé d'API, une observation ?</summary>

Dans le chemin, la query string, un en-tête et le corps, dans cet ordre.
</details>

<details>
<summary>3. Pourquoi <code>/predict</code> est-il un POST alors qu'il ne modifie rien ?</summary>

Parce qu'on envoie des données structurées dans le corps, et qu'un GET n'a pas de corps. La query string serait fragile et limitée en taille.
</details>

<details>
<summary>4. Quelle différence entre 401 et 403 ?</summary>

401 : le serveur ne sait pas qui tu es (identifiants absents ou invalides). 403 : il le sait, et tu n'as pas le droit.
</details>

<details>
<summary>5. Tu ouvres http://127.0.0.1:8000/predict dans ton navigateur. Quel code obtiens-tu ?</summary>

405 Method Not Allowed : la route existe mais n'accepte que POST, et le navigateur envoie un GET.
</details>

<details>
<summary>6. Un client envoie <code>{"queues": [1, 2, 3]}</code>. Quel code, et qui l'a décidé ?</summary>

422. C'est Pydantic qui le décide, d'après le contrat défini par <code>Observation</code>, avant même que ta fonction s'exécute.
</details>

<details>
<summary>7. Ton DQN renvoie un NaN. Que reçoit le client ?</summary>

Un 500 si tu renvoies un dict brut, un <code>null</code> silencieux si la réponse passe par un <code>response_model</code>. Dans les deux cas, il faut contrôler les sorties du modèle.
</details>

<details>
<summary>8. Renommer <code>phase</code> en <code>action</code> dans la réponse, est-ce cassant ? Et ajouter <code>q_values</code> ?</summary>

Renommer est cassant : il faut une nouvelle version. Ajouter un champ ne l'est pas.
</details>

<details>
<summary>9. Une requête échoue sur un timeout réseau. Quelles méthodes peux-tu relancer sans risque ?</summary>

Les méthodes idempotentes : GET, PUT, DELETE (ainsi que HEAD et OPTIONS). Relancer un POST de création peut créer un doublon.
</details>

<details>
<summary>10. Un collègue n'arrive pas à appeler depuis son PC ton API lancée avec <code>fastapi dev</code>. Pourquoi ?</summary>

<code>fastapi dev</code> écoute sur 127.0.0.1 : seule ta machine peut l'appeler. Il faut <code>fastapi run</code> ou l'option <code>--host 0.0.0.0</code>, et un pare-feu qui laisse passer le port.
</details>

<details>
<summary>11. Ton dashboard sur http://localhost:5173 reçoit une erreur CORS, alors que le même appel marche avec requests. Pourquoi ?</summary>

CORS est une protection propre aux navigateurs. L'API doit autoriser cette origine, par exemple avec <code>CORSMiddleware</code>.
</details>

<details>
<summary>12. Pourquoi charger le modèle dans <code>lifespan</code> plutôt que dans <code>predict</code> ?</summary>

Pour le charger une seule fois au démarrage, au lieu de le recharger à chaque requête : avec un vrai modèle, chaque appel passerait de quelques millisecondes à plusieurs secondes.
</details>

---

## 15. Glossaire

| Terme | Définition |
|---|---|
| API | interface par laquelle un programme expose des fonctionnalités à d'autres, selon un contrat |
| ASGI | interface standard entre un serveur Python asynchrone (uvicorn) et une application (FastAPI) |
| Client | programme qui envoie les requêtes |
| Code de statut | nombre à trois chiffres qui résume le résultat d'une requête |
| Contrat | description précise des entrées, des sorties et des erreurs d'une API |
| CORS | mécanisme par lequel une API autorise un navigateur à l'appeler depuis une autre origine |
| Corps (*body*, *payload*) | données transportées par une requête ou une réponse |
| En-tête (*header*) | paire `Nom: valeur` qui porte une métadonnée |
| Endpoint | une méthode + un chemin, par exemple `POST /predict` |
| HTTP / HTTPS | protocole d'échange du web / le même dans une connexion chiffrée par TLS |
| Idempotent | dont la répétition laisse le serveur dans le même état qu'un seul appel |
| JSON | format texte d'échange de données : objets, tableaux, chaînes, nombres, booléens, `null` |
| OpenAPI | format standard de description d'une API HTTP |
| Paramètre de chemin | partie variable du chemin : `B2` dans `/intersections/B2` |
| Paramètre de query | paire `clé=valeur` placée après le `?` de l'URL |
| Pydantic | bibliothèque Python de validation de données à partir des types |
| Ressource | « chose » exposée par l'API et identifiée par une URL |
| REST | style d'architecture fondé sur des ressources, les méthodes HTTP et l'absence d'état |
| Sans état (*stateless*) | chaque requête se suffit à elle-même ; le serveur ne mémorise rien entre deux requêtes |
| Sérialisation | conversion d'un objet en texte transportable (ici du JSON), et inversement |
| Serveur | programme qui écoute sur un port et répond aux requêtes |
| Sûre (méthode) | qui ne modifie rien côté serveur |
| uvicorn | serveur ASGI qui fait tourner une application FastAPI |

## Pour aller plus loin

- [MDN — HTTP](https://developer.mozilla.org/fr/docs/Web/HTTP) : la référence sur le protocole, en français.
- [Tutoriel FastAPI](https://fastapi.tiangolo.com/tutorial/) : la documentation officielle, très pédagogique.
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110) : la norme qui définit les méthodes, les en-têtes et les codes de statut.
