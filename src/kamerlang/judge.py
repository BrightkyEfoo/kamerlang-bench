"""Juge LLM pour les réponses ouvertes (compréhension / traduction).

Au lieu de dépendre uniquement d'une notation humaine, on peut demander à un LLM
de noter une réponse selon la rubrique de l'item (score 0 / 0.5 / 1). C'est un
jalon v1 : le juge LLM n'a de valeur que si son accord avec les humains est mesuré
(voir module `agreement`). On ne remplace donc pas la notation humaine, on l'outille.

Le juge reçoit un Backend (le même mécanisme que l'inférence testée), ce qui rend
la logique testable avec un backend factice. Stdlib uniquement.
"""

from __future__ import annotations

import re

from .backends.base import Backend, BackendIndisponible
from .models import Item, Result

# Scores autorisés par le barème.
_SCORES_VALIDES = (0.0, 0.5, 1.0)

_GABARIT_PROMPT_JUGE = """\
Tu es un correcteur rigoureux pour un benchmark de compréhension du français camerounais.
Note la RÉPONSE d'un modèle selon la RUBRIQUE, en attribuant strictement un score de 0, 0.5 ou 1.

Question posée au modèle :
{prompt}

Réponse de référence (attendue) :
{expected}

Rubrique de notation (barème 0 / 0.5 / 1) :
{rubric}

Réponse du modèle à noter :
{response}

Applique la rubrique sans indulgence. Réponds UNIQUEMENT par une ligne au format exact :
SCORE: <0 | 0.5 | 1>
"""


def construire_prompt_juge(item: Item, reponse: str) -> str:
    """Construit le prompt de jugement à partir de la rubrique de l'item."""
    return _GABARIT_PROMPT_JUGE.format(
        prompt=item.prompt,
        expected=item.expected,
        rubric=item.rubric,
        response=reponse or "(réponse vide)",
    )


class NoteJugeIllisible(ValueError):
    """La sortie du juge ne contient pas de score exploitable (0 / 0.5 / 1)."""


def parser_note_juge(sortie: str) -> float:
    """Extrait le score 0 / 0.5 / 1 de la sortie du juge.

    Accepte « SCORE: 0.5 », « score = 1 », « 0,5 », une ligne ne contenant que le
    nombre, etc. Lève NoteJugeIllisible si rien de conforme au barème n'est trouvé.
    """
    if not sortie:
        raise NoteJugeIllisible("sortie du juge vide.")
    texte = sortie.replace(",", ".")

    # 1) Format canonique demandé : SCORE: x — le nombre COMPLET doit être dans le barème
    #    (ainsi « SCORE: 0.75 » est rejeté au lieu de matcher un « 0 » tronqué).
    m = re.search(r"score\s*[:=]?\s*(\d+(?:\.\d+)?|\.\d+)", texte, re.IGNORECASE)
    if m and float(m.group(1)) in _SCORES_VALIDES:
        return float(m.group(1))

    # 2) Repli : premier nombre COMPLET du texte qui appartient au barème.
    for brut in re.findall(r"(?<![\d.])(?:\d+(?:\.\d+)?|\.\d+)", texte):
        if float(brut) in _SCORES_VALIDES:
            return float(brut)

    raise NoteJugeIllisible(
        f"score juge introuvable ou hors barème dans : {sortie.strip()[:120]!r}"
    )


def scorer_par_juge(item: Item, reponse: str, backend: Backend) -> Result:
    """Fait noter une réponse ouverte par le backend juge et renvoie un Result (scored_by='judge').

    Lève BackendIndisponible si le juge ne peut pas répondre, NoteJugeIllisible si
    sa sortie n'est pas exploitable.
    """
    prompt = construire_prompt_juge(item, reponse)
    sortie = backend.generer(prompt)
    score = parser_note_juge(sortie)
    return Result(
        item_id=item.id,
        model=backend.modele,
        response=reponse,
        score=score,
        scored_by="judge",
    )


def juger_lot(
    items_reponses: list[tuple[Item, str]],
    backend: Backend,
) -> tuple[list[Result], list[tuple[str, str]]]:
    """Juge une liste de (Item, réponse). QCM ignorés (scoring exact automatique).

    Retourne (resultats, echecs) où echecs est une liste de (item_id, raison) pour
    les items que le juge n'a pas pu noter — on ne bloque pas tout le lot pour un
    item récalcitrant.
    """
    resultats: list[Result] = []
    echecs: list[tuple[str, str]] = []
    for item, reponse in items_reponses:
        if item.type == "qcm":
            continue
        try:
            resultats.append(scorer_par_juge(item, reponse, backend))
        except (BackendIndisponible, NoteJugeIllisible) as exc:
            echecs.append((item.id, str(exc)))
    return resultats, echecs
