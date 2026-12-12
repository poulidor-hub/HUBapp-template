# SPDX-License-Identifier: MIT
# Copyright (C) 2026 POULIDOR Audit & Développement (Valérian Poulidor)

"""
Tests du middleware d'idempotence des créations de backup — audit du
12/12/2026, p.10 (décision SAVE : reprise automatique).

Le Hub rejoue les créations échouées avec l'en-tête `Idempotency-Key` ;
ce middleware garantit qu'une même clé produit la même réponse au lieu
d'une seconde archive.

Couvert :
- même clé sur le même chemin → même réponse, UNE seule création côté serveur ;
- clé différente → nouvelle création ;
- requête sans clé → transparente.
- câblage : l'app du gabarit expose bien le middleware.
"""
import pytest
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport

from idempotency import IdempotencyMiddleware


@pytest.fixture
def counter_app():
    """App de test : compteur de créations + middleware sous test.
    L'endpoint attend un tick pour forcer l'entrelacement des requêtes
    concurrentes (comme un vrai point de terminaison qui touche la DB)."""
    import asyncio
    app = FastAPI()
    state = {"creations": 0}

    @app.post("/api/admin/backup")
    async def create_backup():
        await asyncio.sleep(0)
        state["creations"] += 1
        return {"backup_id": f"remote-{state['creations']}"}

    app.add_middleware(IdempotencyMiddleware)
    return app, state


@pytest.fixture
async def client(counter_app):
    app, _ = counter_app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_same_key_replays_same_response_without_new_creation(client, counter_app):
    _, state = counter_app
    headers = {"Idempotency-Key": "backup-42"}

    r1 = await client.post("/api/admin/backup", headers=headers)
    r2 = await client.post("/api/admin/backup", headers=headers)

    assert r1.status_code == 200
    assert r2.status_code == r1.status_code
    assert r2.json() == r1.json() == {"backup_id": "remote-1"}, \
        "une même clé doit rejouer la même réponse (pas de seconde archive)"
    assert state["creations"] == 1, "le serveur ne doit créer qu'une seule fois"


@pytest.mark.asyncio
async def test_different_key_creates_again(client, counter_app):
    _, state = counter_app
    await client.post("/api/admin/backup", headers={"Idempotency-Key": "backup-1"})
    r2 = await client.post("/api/admin/backup", headers={"Idempotency-Key": "backup-2"})
    assert r2.json() == {"backup_id": "remote-2"}
    assert state["creations"] == 2


@pytest.mark.asyncio
async def test_request_without_key_is_passthrough(client, counter_app):
    _, state = counter_app
    r1 = await client.post("/api/admin/backup")
    r2 = await client.post("/api/admin/backup")
    assert state["creations"] == 2, "sans clé, comportement inchangé (créations distinctes)"
    assert r1.json() != r2.json()


@pytest.mark.asyncio
async def test_concurrent_same_key_creates_once(client, counter_app):
    """Trois POST concurrents avec la même clé : une seule création, la même
    réponse pour tous (revue du 12/12, mineur n°7)."""
    import asyncio
    _, state = counter_app
    headers = {"Idempotency-Key": "backup-conc"}

    results = await asyncio.gather(*[
        client.post("/api/admin/backup", headers=headers) for _ in range(3)
    ])

    assert state["creations"] == 1, "les requêtes concurrentes de même clé ne doivent créer qu'une fois"
    bodies = {r.json()["backup_id"] for r in results}
    assert bodies == {"remote-1"}, "toutes les réponses concurrentes doivent être identiques"


def test_template_app_wires_the_middleware():
    """L'app du gabarit doit porter le middleware d'idempotence."""
    import main

    middleware_names = [
        getattr(m.cls, "__name__", str(m.cls)) for m in main.app.user_middleware
    ]
    assert "IdempotencyMiddleware" in middleware_names, \
        "le gabarit doit brancher IdempotencyMiddleware (audit 12/12, p.10)"
