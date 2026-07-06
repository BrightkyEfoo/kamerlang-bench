"""Backend OpenAI (API Chat Completions).

Clé via OPENAI_API_KEY. Absente => message clair, pas de crash.
Réutilise le POST JSON du backend anthropic (httpx sinon urllib).
"""

from __future__ import annotations

import os

from .anthropic import _poster_json
from .base import Backend, BackendIndisponible

API_URL = "https://api.openai.com/v1/chat/completions"


class OpenAIBackend(Backend):
    interactif = True

    def __init__(self, modele: str) -> None:
        super().__init__(modele)
        self.cle = os.environ.get("OPENAI_API_KEY", "").strip()

    def disponible(self) -> tuple[bool, str]:
        if not self.cle:
            return (
                False,
                "Backend openai indisponible : variable d'environnement "
                "OPENAI_API_KEY absente. Exporte ta clé "
                "(export OPENAI_API_KEY=sk-...) ou utilise --backend manual.",
            )
        return (True, "")

    def generer(self, prompt: str) -> str:
        self.verifier()
        payload = {
            "model": self.modele,
            "messages": [{"role": "user", "content": prompt}],
        }
        headers = {
            "Authorization": f"Bearer {self.cle}",
            "Content-Type": "application/json",
        }
        data = _poster_json(API_URL, payload, headers)
        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise BackendIndisponible(
                f"Réponse inattendue de l'API OpenAI : {data!r}"
            ) from exc
