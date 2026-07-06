"""Backend Anthropic (API Messages).

Clé via ANTHROPIC_API_KEY. Absente => message clair, pas de crash.
Utilise httpx si présent, sinon urllib (stdlib) — aucune dépendance obligatoire.
"""

from __future__ import annotations

import json
import os

from .base import Backend, BackendIndisponible

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"


class AnthropicBackend(Backend):
    interactif = True

    def __init__(self, modele: str) -> None:
        super().__init__(modele)
        self.cle = os.environ.get("ANTHROPIC_API_KEY", "").strip()

    def disponible(self) -> tuple[bool, str]:
        if not self.cle:
            return (
                False,
                "Backend anthropic indisponible : variable d'environnement "
                "ANTHROPIC_API_KEY absente. Exporte ta clé "
                "(export ANTHROPIC_API_KEY=sk-...) ou utilise --backend manual.",
            )
        return (True, "")

    def generer(self, prompt: str) -> str:
        self.verifier()
        payload = {
            "model": self.modele,
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": prompt}],
        }
        headers = {
            "x-api-key": self.cle,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        }
        data = _poster_json(API_URL, payload, headers)
        try:
            blocs = data["content"]
            return "".join(b.get("text", "") for b in blocs if b.get("type") == "text").strip()
        except (KeyError, TypeError) as exc:
            raise BackendIndisponible(
                f"Réponse inattendue de l'API Anthropic : {data!r}"
            ) from exc


def _poster_json(url: str, payload: dict, headers: dict) -> dict:
    """POST JSON via httpx si dispo, sinon urllib. Erreurs -> BackendIndisponible."""
    corps = json.dumps(payload).encode("utf-8")
    try:
        import httpx  # type: ignore

        try:
            reponse = httpx.post(url, content=corps, headers=headers, timeout=60.0)
            reponse.raise_for_status()
            return reponse.json()
        except httpx.HTTPError as exc:
            raise BackendIndisponible(f"Appel API échoué ({url}) : {exc}") from exc
    except ImportError:
        import urllib.error
        import urllib.request

        requete = urllib.request.Request(url, data=corps, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(requete, timeout=60.0) as rep:  # noqa: S310
                return json.loads(rep.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise BackendIndisponible(
                f"Appel API échoué ({url}) : HTTP {exc.code} — {detail}"
            ) from exc
        except urllib.error.URLError as exc:
            raise BackendIndisponible(f"Appel API impossible ({url}) : {exc.reason}") from exc
