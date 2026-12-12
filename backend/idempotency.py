# SPDX-License-Identifier: MIT
# Copyright (C) 2026 POULIDOR Audit & Développement (Valérian Poulidor)

"""
Middleware d'idempotence des créations de backup — audit du 12/12/2026, p.10
(décision SAVE : reprise automatique des créations encodées dans la file du Hub).

Le Hub rejoue les créations échouées avec l'en-tête `Idempotency-Key`
(`backup-<id>`). Ce middleware mémorise, par chemin et par clé, la réponse 2xx
d'origine et la rejoue telle quelle : une même clé produit la même archive,
jamais une seconde création. Les requêtes sans clé (applications tierces,
clients historiques) restent transparentes.

Stockage en mémoire de processus : suffisant pour la reprise de la file, la
redondance n'est pas un but (conception chantier 2, §5.3).
"""
from typing import Optional


class IdempotencyMiddleware:
    """Rejoue la réponse mémorisée pour une même `Idempotency-Key` (2xx only)."""

    def __init__(self, app, store: Optional[dict] = None):
        self.app = app
        # (chemin, clé) -> (status, corps, en-têtes de réponse d'origine)
        self._store = store if store is not None else {}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") != "POST":
            await self.app(scope, receive, send)
            return

        headers = {
            k.decode("latin-1").lower(): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }
        key = headers.get("idempotency-key")
        if not key:
            await self.app(scope, receive, send)
            return

        cache_key = (scope["path"], key)
        cached = self._store.get(cache_key)
        if cached is not None:
            status, body, resp_headers = cached
            await send({
                "type": "http.response.start",
                "status": status,
                "headers": list(resp_headers),
            })
            await send({"type": "http.response.body", "body": body})
            return

        status_holder: dict = {}
        body_parts: list = []

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_holder["status"] = message["status"]
                status_holder["headers"] = list(message.get("headers", []))
            elif message["type"] == "http.response.body":
                body_parts.append(message.get("body", b""))
            await send(message)

        await self.app(scope, receive, send_wrapper)

        status = status_holder.get("status")
        if status is not None and 200 <= status < 300:
            self._store[cache_key] = (status, b"".join(body_parts), status_holder["headers"])
