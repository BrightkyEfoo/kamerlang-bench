"""Backend claude-cli : appelle le binaire `claude -p "<prompt>"`.

Utilisable avec un abonnement Claude Max (pas de clé API). Binaire absent =>
message clair, pas de crash.
"""

from __future__ import annotations

import shutil
import subprocess

from .base import Backend, BackendIndisponible

BINAIRE = "claude"


class ClaudeCliBackend(Backend):
    interactif = True

    def disponible(self) -> tuple[bool, str]:
        if shutil.which(BINAIRE) is None:
            return (
                False,
                "Backend claude-cli indisponible : binaire `claude` introuvable dans le PATH. "
                "Installe la CLI Claude (abonnement Max) ou utilise --backend manual.",
            )
        return (True, "")

    def generer(self, prompt: str) -> str:
        self.verifier()
        try:
            proc = subprocess.run(
                [BINAIRE, "-p", prompt],
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise BackendIndisponible(f"Appel `claude` échoué : {exc}") from exc

        if proc.returncode != 0:
            raise BackendIndisponible(
                f"`claude` a renvoyé le code {proc.returncode}. "
                f"Sortie d'erreur : {proc.stderr.strip() or '(vide)'}"
            )
        return proc.stdout.strip()
