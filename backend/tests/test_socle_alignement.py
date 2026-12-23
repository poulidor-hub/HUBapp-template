# SPDX-License-Identifier: MIT
# Copyright (C) 2026 POULIDOR Audit & Développement (Valérian Poulidor)

"""
Tests statiques d'alignement gabarit ↔ socle (contrat « session résiliente »,
socle 2.52.0). Le gabarit n'a aucune infra de tests front (pas de vitest) :
ces contrôles vérifient, sans exécuter le front, les trois points posés côté
gabarit :

1. pin socle : `.env.example` épingle APP_SOCLE_VERSION=2.52.0 (le compose
   l'exige via ${APP_SOCLE_VERSION:?} ; `make sync-env` l'aligne ensuite sur
   le checkout HUBsocle du parc) ;
2. dépendance frontend : `@poulidor/hub-socle` reste un lien `file:` vers le
   checkout socle — la version suit le socle, jamais de version numérique
   épinglée côté gabarit ;
3. bandeau « reconnexion » : `routes/root.jsx` consomme l'état `reconnecting`
   exposé par useAuth() (AuthContext 2.52.0) et rend un bandeau discret
   (role="status") stylé dans app.css — OPTIONNEL à l'usage, retirable.
"""
import json
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]


def _read(*parts: str) -> str:
    return _REPO.joinpath(*parts).read_text(encoding="utf-8")


def test_env_example_pinne_socle_2520():
    env = _read(".env.example")
    assert "APP_SOCLE_VERSION=2.52.0" in env
    assert "APP_SOCLE_VERSION=2.50.2" not in env


def test_hub_socle_est_un_lien_file_sans_version_epinglee():
    pkg = json.loads(_read("frontend", "package.json"))
    dep = pkg["dependencies"]["@poulidor/hub-socle"]
    assert dep.startswith("file:"), (
        "le front doit consommer le socle via le lien file: (la version suit "
        f"le checkout socle) — trouvé : {dep!r}"
    )


def test_root_consomme_reconnecting_et_rend_le_bandeau():
    root = _read("frontend", "src", "routes", "root.jsx")
    assert "reconnecting" in root  # exposé par useAuth() (socle 2.52.0)
    assert 'className="reconnect-banner"' in root
    assert 'role="status"' in root
    assert "Reconnexion en cours…" in root


def test_bandeau_style_est_defini_dans_app_css_avec_tokens_existants():
    css = _read("frontend", "src", "styles", "app.css")
    bloc = css.split(".reconnect-banner {", 1)[1].split("}", 1)[0]
    assert "var(--warning)" in bloc  # tokens HUBCSS existants, pas de nouvelle dépendance
    assert "var(--hub-color-surface)" in bloc
