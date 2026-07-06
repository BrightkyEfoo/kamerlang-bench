"""Backend manuel : pas d'appel modèle direct.

Le flux passe par les sous-commandes `export` (génère les prompts à coller dans un
chat) et `import` (réimporte les réponses collées). Ce backend existe surtout pour
que `eval --backend manual` renvoie une consigne claire au lieu de tenter un appel.
"""

from __future__ import annotations

from .base import Backend, BackendIndisponible


class ManualBackend(Backend):
    interactif = False

    def disponible(self) -> tuple[bool, str]:
        return (
            False,
            "Mode manuel : `eval` ne fait pas d'appel modèle. "
            "Utilise `kamerlang export` pour générer les prompts, colle-les dans ton "
            "chat, puis `kamerlang import` pour réimporter les réponses.",
        )

    def generer(self, prompt: str) -> str:  # noqa: ARG002
        _, message = self.disponible()
        raise BackendIndisponible(message)
