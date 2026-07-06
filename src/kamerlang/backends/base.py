"""Interface commune des backends."""

from __future__ import annotations

from abc import ABC, abstractmethod


class BackendIndisponible(RuntimeError):
    """Le backend ne peut pas fonctionner (clé absente, binaire manquant, etc.).

    Message clair en français, destiné à être affiché à l'utilisateur.
    """


class Backend(ABC):
    """Interface d'un backend d'inférence."""

    #: True si le backend produit lui-même les réponses (API/CLI),
    #: False pour le mode manuel qui passe par un export/import.
    interactif: bool = True

    def __init__(self, modele: str) -> None:
        self.modele = modele

    @abstractmethod
    def disponible(self) -> tuple[bool, str]:
        """Retourne (True, "") si utilisable, sinon (False, message d'explication)."""

    @abstractmethod
    def generer(self, prompt: str) -> str:
        """Envoie le prompt au modèle et renvoie la réponse brute.

        Doit lever BackendIndisponible si le backend n'est pas utilisable.
        """

    def verifier(self) -> None:
        """Lève BackendIndisponible avec le message clair si indisponible."""
        ok, message = self.disponible()
        if not ok:
            raise BackendIndisponible(message)
