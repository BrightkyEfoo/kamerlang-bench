"""Scoring et fichiers d'échange humains.

- QCM : exact match sur la lettre, insensible à la casse et aux espaces.
- Types ouverts (comprehension/traduction) : pas de scoring automatique en v0.
  On génère un fichier de notation humaine (markdown) que le juge remplit,
  puis on le réimporte pour produire les scores.

Formats markdown à balises stables (`<!-- ... -->`) pour un parsing robuste.
"""

from __future__ import annotations

import re
from pathlib import Path

from .models import Item, Result

# --------------------------------------------------------------------------- #
# QCM : exact match                                                           #
# --------------------------------------------------------------------------- #


def _normaliser_lettre(texte: str) -> str:
    """Extrait la lettre de réponse d'une chaîne libre.

    Accepte 'B', ' b ', 'B.', 'B) ...', 'Réponse : B', 'La bonne réponse est B'.
    Renvoie la lettre majuscule, ou "" si rien d'exploitable.
    """
    if texte is None:
        return ""
    t = texte.strip().upper()
    if not t:
        return ""
    # Cas le plus courant : la chaîne EST la lettre, éventuellement suivie d'un
    # séparateur puis du libellé (ex. « B », « B.», « B) la bonne réponse »).
    m = re.match(r"^\(?([A-Z])(?:[)\.\:\-]|\s|$)", t)
    if m:
        return m.group(1)
    # Sinon, on prend la dernière lettre ISOLÉE mentionnée
    # (ex. « Réponse : B », « La bonne réponse est B »).
    lettres = re.findall(r"(?<![A-Z])([A-Z])(?![A-Z])", t)
    return lettres[-1] if lettres else ""


def scorer_qcm(item: Item, reponse: str) -> float:
    """1.0 si la lettre de la réponse correspond à l'attendue, sinon 0.0."""
    attendu = _normaliser_lettre(item.expected)
    obtenu = _normaliser_lettre(reponse)
    return 1.0 if obtenu and obtenu == attendu else 0.0


def scorer_automatiquement(item: Item, reponse: str) -> tuple[float, str] | None:
    """Retourne (score, scored_by) si scorable automatiquement, sinon None.

    Seuls les QCM sont scorés automatiquement en v0 (scored_by='exact').
    """
    if item.type == "qcm":
        return (scorer_qcm(item, reponse), "exact")
    return None


# --------------------------------------------------------------------------- #
# Fichier de notation humaine (types ouverts)                                 #
# --------------------------------------------------------------------------- #

_ENTETE_NOTATION = """# Notation humaine — kamerlang-bench

Remplis le champ « Score » de chaque bloc avec 0, 0.5 ou 1 selon la rubrique.
Ne modifie pas les lignes `<!-- ... -->` : elles servent au réimport.

Modèle noté : {model}

"""

_GABARIT_BLOC = """\
<!-- ITEM {item_id} -->
## {item_id} — {category} / {type}

**Prompt**
{prompt}

**Réponse attendue**
{expected}

**Réponse du modèle**
{response}

**Rubrique**
{rubric}

**Score** (0 / 0.5 / 1) : <!-- SCORE -->{score}<!-- /SCORE -->

---
"""


def generer_fichier_notation(
    items_reponses: list[tuple[Item, str]],
    model: str,
    fichier: str | Path,
) -> Path:
    """Génère un markdown de notation pour les réponses ouvertes à noter à la main.

    `items_reponses` : liste de (Item, réponse_du_modèle). Les items QCM sont ignorés
    (ils sont scorés automatiquement).
    """
    fichier = Path(fichier)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    blocs = []
    for item, reponse in items_reponses:
        if item.type == "qcm":
            continue
        blocs.append(
            _GABARIT_BLOC.format(
                item_id=item.id,
                category=item.category,
                type=item.type,
                prompt=item.prompt,
                expected=item.expected,
                response=reponse or "(vide)",
                rubric=item.rubric,
                score="",
            )
        )
    contenu = _ENTETE_NOTATION.format(model=model) + "\n".join(blocs)
    fichier.write_text(contenu, encoding="utf-8")
    return fichier


_RE_BLOC = re.compile(r"<!-- ITEM (?P<id>.+?) -->(?P<corps>.*?)(?=<!-- ITEM |\Z)", re.DOTALL)
_RE_SCORE = re.compile(r"<!-- SCORE -->(?P<val>.*?)<!-- /SCORE -->", re.DOTALL)
_RE_REPONSE = re.compile(
    r"\*\*Réponse du modèle\*\*\n(?P<resp>.*?)\n\n\*\*Rubrique\*\*", re.DOTALL
)


def _modele_depuis_notation(texte: str) -> str:
    m = re.search(r"Modèle noté\s*:\s*(?P<m>.+)", texte)
    return m.group("m").strip() if m else "inconnu"


def parser_fichier_notation(fichier: str | Path) -> list[Result]:
    """Réimporte un fichier de notation humaine en une liste de Result.

    Chaque bloc doit avoir un score renseigné (0, 0.5 ou 1) ; un score vide lève
    une erreur claire pointant l'item.
    """
    fichier = Path(fichier)
    texte = fichier.read_text(encoding="utf-8")
    model = _modele_depuis_notation(texte)

    resultats: list[Result] = []
    for bloc in _RE_BLOC.finditer(texte):
        item_id = bloc.group("id").strip()
        corps = bloc.group("corps")

        m_score = _RE_SCORE.search(corps)
        brut = (m_score.group("val") if m_score else "").strip()
        if not brut:
            raise ValueError(
                f"{fichier.name} : score manquant pour l'item '{item_id}'. "
                f"Renseigne 0, 0.5 ou 1 entre les balises SCORE."
            )
        try:
            score = float(brut.replace(",", "."))
        except ValueError as exc:
            raise ValueError(
                f"{fichier.name} : score '{brut}' illisible pour l'item '{item_id}' "
                f"(attendu 0, 0.5 ou 1)."
            ) from exc
        if score not in (0.0, 0.5, 1.0):
            raise ValueError(
                f"{fichier.name} : score {score} hors barème pour l'item '{item_id}' "
                f"(attendu 0, 0.5 ou 1)."
            )

        m_resp = _RE_REPONSE.search(corps)
        reponse = m_resp.group("resp").strip() if m_resp else ""

        resultats.append(
            Result(
                item_id=item_id,
                model=model,
                response=reponse,
                score=score,
                scored_by="human",
            )
        )
    return resultats
