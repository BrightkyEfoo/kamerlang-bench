"""Backends d'inférence : interface commune + implémentations.

Chaque backend prend un prompt (str) et renvoie la réponse brute du modèle (str).
Les backends indisponibles (clé absente, binaire manquant) lèvent BackendIndisponible
avec un message clair — jamais un crash brut.
"""

from __future__ import annotations

from .base import Backend, BackendIndisponible


def obtenir_backend(nom: str, modele: str) -> Backend:
    """Fabrique un backend par son nom CLI.

    Noms acceptés : manual, anthropic, openai, claude-cli (alias : claude_cli).
    """
    nom_normalise = nom.replace("_", "-").lower()

    if nom_normalise == "manual":
        from .manual import ManualBackend

        return ManualBackend(modele)
    if nom_normalise == "anthropic":
        from .anthropic import AnthropicBackend

        return AnthropicBackend(modele)
    if nom_normalise == "openai":
        from .openai import OpenAIBackend

        return OpenAIBackend(modele)
    if nom_normalise == "claude-cli":
        from .claude_cli import ClaudeCliBackend

        return ClaudeCliBackend(modele)

    raise ValueError(
        f"Backend inconnu : '{nom}'. Choix : manual, anthropic, openai, claude-cli."
    )


__all__ = ["Backend", "BackendIndisponible", "obtenir_backend"]
