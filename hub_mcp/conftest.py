# SPDX-License-Identifier: MIT
# Copyright (C) 2026 POULIDOR Audit & Développement (Valérian Poulidor)

"""Fixtures partagees du paquet hub-mcp.

Le paquet `hub_mcp` resout `backend.hub_client` de facon paresseuse (il est
fourni par l'app hote a l'execution). Pour tester le paquet en isolation, on
injecte un faux `backend.hub_client` dans sys.modules avant tout import des
tools.
"""
import sys
import types


class _FakeHubClient:
    def __init__(self):
        self._credentials = None
        self.is_registered = True

    @property
    def credentials(self):
        return self._credentials

    async def call_hub_endpoint(self, *args, **kwargs):
        return {}

    async def call_discovered_service(self, *args, **kwargs):
        return {}

    async def register(self):
        return True

    async def _recover_credentials(self):
        return {}

    async def get_m2m_token(self):
        return None

    async def fetch_jwks(self):
        return {}

    async def discover_services(self):
        return {}


_fake_module = types.ModuleType("backend.hub_client")
_fake_module.hub_client = _FakeHubClient()
_backend_pkg = types.ModuleType("backend")
_backend_pkg.hub_client = _fake_module

sys.modules.setdefault("backend", _backend_pkg)
sys.modules.setdefault("backend.hub_client", _fake_module)
