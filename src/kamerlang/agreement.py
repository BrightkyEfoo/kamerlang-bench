"""Accord inter-juges : mesurer si deux correcteurs notent pareil.

Une rubrique n'a de valeur que si deux personnes qui l'appliquent aboutissent au
même score. Ce module mesure cet accord sur les scores {0, 0.5, 1} :

- accord exact : proportion d'items notés à l'identique.
- kappa de Cohen : accord corrigé du hasard (deux juges qui mettraient tout au
  hasard obtiendraient un kappa proche de 0, même avec un accord exact élevé).

On aligne les juges par `item_id` et on ne compare que les items notés par les
deux. Stdlib uniquement.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .models import charger_resultats
from .scoring import parser_fichier_notation


def accord_exact(scores_a: list[float], scores_b: list[float]) -> float:
    """Proportion de positions où les deux notes sont égales (0.0 à 1.0)."""
    if not scores_a:
        return 0.0
    egaux = sum(1 for a, b in zip(scores_a, scores_b, strict=False) if a == b)
    return egaux / len(scores_a)


def kappa_cohen(scores_a: list[float], scores_b: list[float]) -> float:
    """Kappa de Cohen sur des scores traités comme catégories discrètes.

    Cas limites : si les deux juges sont parfaitement d'accord et n'utilisent
    qu'une seule catégorie (pe = 1), on renvoie 1.0 (accord total, pas de hasard
    mesurable). Liste vide -> 0.0.
    """
    n = len(scores_a)
    if n == 0:
        return 0.0

    po = accord_exact(scores_a, scores_b)

    freq_a = Counter(scores_a)
    freq_b = Counter(scores_b)
    labels = set(freq_a) | set(freq_b)
    pe = sum((freq_a[c] / n) * (freq_b[c] / n) for c in labels)

    if pe == 1.0:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1.0 - pe)


def interpreter_kappa(kappa: float) -> str:
    """Étiquette qualitative (échelle de Landis & Koch), en français."""
    if kappa < 0:
        return "désaccord (pire que le hasard)"
    if kappa < 0.20:
        return "accord léger"
    if kappa < 0.40:
        return "accord passable"
    if kappa < 0.60:
        return "accord modéré"
    if kappa < 0.80:
        return "accord substantiel"
    return "accord presque parfait"


@dataclass
class AccordPaire:
    """Accord entre deux juges sur leurs items communs."""

    juge_a: str
    juge_b: str
    n_communs: int
    accord_exact: float
    kappa: float

    @property
    def libelle_kappa(self) -> str:
        return interpreter_kappa(self.kappa)


def _scores_alignes(
    notes_a: dict[str, float], notes_b: dict[str, float]
) -> tuple[list[float], list[float]]:
    communs = sorted(set(notes_a) & set(notes_b))
    return [notes_a[i] for i in communs], [notes_b[i] for i in communs]


def comparer_paire(
    juge_a: str, notes_a: dict[str, float], juge_b: str, notes_b: dict[str, float]
) -> AccordPaire:
    sa, sb = _scores_alignes(notes_a, notes_b)
    return AccordPaire(
        juge_a=juge_a,
        juge_b=juge_b,
        n_communs=len(sa),
        accord_exact=accord_exact(sa, sb),
        kappa=kappa_cohen(sa, sb),
    )


def comparer_tous(annotations: dict[str, dict[str, float]]) -> list[AccordPaire]:
    """Toutes les paires de juges (ordre stable). Nécessite >= 2 juges."""
    juges = list(annotations)
    if len(juges) < 2:
        raise ValueError("Il faut au moins deux juges pour mesurer un accord.")
    paires: list[AccordPaire] = []
    for i in range(len(juges)):
        for j in range(i + 1, len(juges)):
            a, b = juges[i], juges[j]
            paires.append(comparer_paire(a, annotations[a], b, annotations[b]))
    return paires


def charger_notes(chemin: str | Path) -> dict[str, float]:
    """Charge les notes d'un juge depuis un fichier de notation (.md) ou de résultats (.jsonl).

    Retourne {item_id: score}. En cas de doublon d'item_id, la dernière note gagne.
    """
    chemin = Path(chemin)
    if chemin.suffix == ".md":
        resultats = parser_fichier_notation(chemin)
    else:
        resultats = charger_resultats(chemin)
    return {r.item_id: r.score for r in resultats}


def rendre_rapport_markdown(paires: list[AccordPaire]) -> str:
    """Petit rapport markdown d'accord inter-juges."""
    lignes = [
        "## Accord inter-juges",
        "",
        "| Juge A | Juge B | Items communs | Accord exact | Kappa de Cohen | Interprétation |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for p in paires:
        lignes.append(
            f"| {p.juge_a} | {p.juge_b} | {p.n_communs} | "
            f"{p.accord_exact:.0%} | {p.kappa:.2f} | {p.libelle_kappa} |"
        )
    if paires:
        moy = sum(p.kappa for p in paires) / len(paires)
        lignes += ["", f"*Kappa moyen : {moy:.2f} ({interpreter_kappa(moy)}).*"]
    return "\n".join(lignes)
