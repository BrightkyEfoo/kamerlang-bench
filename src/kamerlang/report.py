"""Génération du rapport / leaderboard markdown (report.md).

Tableau des scores moyens par modèle × catégorie + score global, en français.
Le score par cellule est la moyenne des scores des items de cette catégorie
pour ce modèle ; N/A si aucun item mesuré.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .models import CATEGORIES, Item, Result

_ORDRE_CATEGORIES = ["camfranglais", "expressions", "commerce", "contexte_local"]


def _categorie_par_item(items: list[Item]) -> dict[str, str]:
    return {item.id: item.category for item in items}


def calculer_leaderboard(
    items: list[Item], resultats: list[Result]
) -> dict[str, dict[str, tuple[float, int]]]:
    """Agrège les scores.

    Retourne {model: {categorie|'global': (moyenne, nb_items)}}.
    """
    cat_par_item = _categorie_par_item(items)
    # {model: {categorie: [scores]}}
    accum: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))

    for r in resultats:
        categorie = cat_par_item.get(r.item_id)
        if categorie is None:
            continue  # résultat orphelin (item absent du jeu chargé)
        accum[r.model][categorie].append(r.score)

    leaderboard: dict[str, dict[str, tuple[float, int]]] = {}
    for model, par_cat in accum.items():
        cellules: dict[str, tuple[float, int]] = {}
        tous: list[float] = []
        for categorie, scores in par_cat.items():
            cellules[categorie] = (sum(scores) / len(scores), len(scores))
            tous.extend(scores)
        if tous:
            cellules["global"] = (sum(tous) / len(tous), len(tous))
        leaderboard[model] = cellules
    return leaderboard


def _fmt(cellule: tuple[float, int] | None) -> str:
    if cellule is None:
        return "N/A"
    moyenne, n = cellule
    return f"{moyenne:.2f} ({n})"


def rendre_markdown(
    items: list[Item], resultats: list[Result], titre: str = "Leaderboard kamerlang-bench"
) -> str:
    """Rend le rapport markdown complet."""
    leaderboard = calculer_leaderboard(items, resultats)
    categories = [c for c in _ORDRE_CATEGORIES if c in CATEGORIES]

    lignes = [f"# {titre}", ""]
    horodatage = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lignes.append(f"*Généré le {horodatage}. Score moyen par catégorie — (n = nombre d'items mesurés).*")
    lignes.append("")

    if not leaderboard:
        lignes.append("_Aucun résultat à afficher pour le moment._")
        lignes.append("")
        return "\n".join(lignes)

    entete = ["Modèle", *categories, "**Global**"]
    lignes.append("| " + " | ".join(entete) + " |")
    lignes.append("|" + "|".join([" --- "] * len(entete)) + "|")

    # Tri par score global décroissant.
    def cle_tri(item: tuple[str, dict]) -> float:
        glob = item[1].get("global")
        return glob[0] if glob else -1.0

    for model, cellules in sorted(leaderboard.items(), key=cle_tri, reverse=True):
        ligne = [model]
        for categorie in categories:
            ligne.append(_fmt(cellules.get(categorie)))
        ligne.append(f"**{_fmt(cellules.get('global'))}**")
        lignes.append("| " + " | ".join(ligne) + " |")

    lignes.append("")
    lignes.append(
        "> Barème : QCM noté en exact match automatique ; réponses ouvertes "
        "(compréhension, traduction) notées 0 / 0.5 / 1 par un juge humain."
    )
    lignes.append("")
    return "\n".join(lignes)


def ecrire_rapport(
    items: list[Item], resultats: list[Result], fichier: str | Path
) -> Path:
    """Écrit report.md et le renvoie."""
    fichier = Path(fichier)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(rendre_markdown(items, resultats), encoding="utf-8")
    return fichier
