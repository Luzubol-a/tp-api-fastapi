"""Étape 3 — ressources et paramètres d'URL."""


def test_liste_des_carrefours(client):
    r = client.get("/intersections")
    assert r.status_code == 200, f"GET /intersections a renvoyé {r.status_code}"
    data = r.json()
    assert isinstance(data, list), "La réponse doit être une liste de carrefours"
    assert {c["id"] for c in data} == {"A1", "B2", "C3"}


def test_un_carrefour(client):
    r = client.get("/intersections/B2")
    assert r.status_code == 200, f"GET /intersections/B2 a renvoyé {r.status_code}"
    assert r.json()["name"] == "Carrefour du centre"


def test_carrefour_inconnu_404(client):
    assert client.get("/intersections/B2").status_code == 200, (
        "Implémente d'abord GET /intersections/{intersection_id}"
    )
    r = client.get("/intersections/Z9")
    assert r.status_code == 404, f"Carrefour inconnu : attendu 404, reçu {r.status_code}"
