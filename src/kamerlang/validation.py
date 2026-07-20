"""Suivi et application de la validation des items par des locuteurs natifs.

Règle d'or du benchmark : aucun item n'entre dans les mesures publiées sans avoir
été validé par un locuteur natif. Ce module fournit :

- `statistiques` : la progression de validation par catégorie (validés / total, %).
- `appliquer_validation` : passe des items de `validated: false` à `true` en
  traçant qui les a validés et quand, en réécrivant les fichiers .jsonl en place.

Aucune dépendance externe : stdlib uniquement.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .models import Item, _fichiers_jsonl, charger_items, ecrire_items


@dataclass
class StatCategorie:
    """Progression de validation pour une catégorie (ou le total)."""

    categorie: str
    total: int
    valides: int

    @property
    def pourcentage(self) -> float:
        return 100.0 * self.valides / self.total if self.total else 0.0


def statistiques(items: list[Item]) -> list[StatCategorie]:
    """Calcule la progression de validation par catégorie + une ligne 'global'.

    Les catégories sont triées par nom ; 'global' est toujours en dernier.
    """
    par_cat: dict[str, list[Item]] = {}
    for it in items:
        par_cat.setdefault(it.category, []).append(it)

    stats = [
        StatCategorie(
            categorie=cat,
            total=len(lst),
            valides=sum(1 for it in lst if it.validated),
        )
        for cat, lst in sorted(par_cat.items())
    ]
    stats.append(
        StatCategorie(
            categorie="global",
            total=len(items),
            valides=sum(1 for it in items if it.validated),
        )
    )
    return stats


@dataclass
class ResultatValidation:
    """Bilan d'une opération de validation."""

    valides: list[str]        # ids passés à validated:true à cette opération
    deja_valides: list[str]   # ids déjà validés (ignorés)
    introuvables: list[str]   # ids demandés mais absents du jeu d'items
    fichiers_modifies: list[str]


def _horodatage() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def appliquer_validation(
    chemin_items: str | Path,
    ids: list[str],
    validateur: str,
    *,
    horodatage: str | None = None,
) -> ResultatValidation:
    """Marque les items d'`ids` comme validés par `validateur`, fichier par fichier.

    - Réécrit uniquement les fichiers effectivement modifiés (ordre des items conservé).
    - Un item déjà validé n'est pas retouché (sa trace d'origine est préservée).
    - Les ids inconnus sont signalés dans le bilan, pas une erreur fatale.
    """
    chemin_items = Path(chemin_items)
    fichiers = _fichiers_jsonl(chemin_items)
    cible = set(ids)
    stamp = horodatage or _horodatage()

    valides: list[str] = []
    deja: list[str] = []
    trouves: set[str] = set()
    modifies: list[str] = []

    for fichier in fichiers:
        items = charger_items(fichier)
        change = False
        for it in items:
            if it.id in cible:
                trouves.add(it.id)
                if it.validated:
                    deja.append(it.id)
                    continue
                it.validated = True
                it.validated_by = validateur
                it.validated_at = stamp
                valides.append(it.id)
                change = True
        if change:
            ecrire_items(items, fichier)
            modifies.append(fichier.name)

    introuvables = sorted(cible - trouves)
    return ResultatValidation(
        valides=valides,
        deja_valides=deja,
        introuvables=introuvables,
        fichiers_modifies=modifies,
    )


def rendre_stats_markdown(stats: list[StatCategorie]) -> str:
    """Rend un petit tableau markdown de progression (pratique pour le rapport/LinkedIn)."""
    lignes = ["| Catégorie | Validés | Total | % |", "| --- | --- | --- | --- |"]
    for s in stats:
        etiquette = f"**{s.categorie}**" if s.categorie == "global" else s.categorie
        pct = f"{s.pourcentage:.0f}%"
        lignes.append(f"| {etiquette} | {s.valides} | {s.total} | {pct} |")
    return "\n".join(lignes)
