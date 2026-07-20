"""Modèles de données et chargement JSONL.

Contrats FIGÉS par la SPEC :
- Item  : format d'un item de test (data/items/*.jsonl).
- Result: format d'un résultat (results/<model>/<run-id>.jsonl).

Les messages d'erreur de validation sont en français et pointent l'item fautif.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

# Valeurs autorisées par la SPEC.
CATEGORIES = {"camfranglais", "expressions", "commerce", "contexte_local"}
TYPES = {"comprehension", "traduction", "qcm"}
SCORED_BY = {"exact", "human", "judge"}


class ItemInvalide(ValueError):
    """Erreur de validation d'un item, avec un message clair en français."""


@dataclass
class Item:
    """Un item de test du benchmark (voir SPEC : « Format d'un item de test »)."""

    id: str
    category: str
    type: str
    prompt: str
    expected: str
    rubric: str
    source: str
    validated: bool = False
    choices: list[str] = field(default_factory=list)
    # Traçabilité de validation (additif, optionnel — voir SPEC « Extension v0.5 »).
    # Renseignés uniquement quand un locuteur natif valide l'item.
    validated_by: str = ""
    validated_at: str = ""

    @classmethod
    def from_dict(cls, data: dict, *, origine: str = "<inconnue>") -> Item:
        """Construit et valide un Item depuis un dictionnaire.

        `origine` sert uniquement à contextualiser les messages d'erreur
        (nom de fichier + numéro de ligne, en général).
        """
        if not isinstance(data, dict):
            raise ItemInvalide(f"{origine} : un item doit être un objet JSON, reçu {type(data).__name__}.")

        obligatoires = ("id", "category", "type", "prompt", "expected", "rubric", "source")
        manquants = [c for c in obligatoires if c not in data or data.get(c) in (None, "")]
        if manquants:
            ident = data.get("id", "<sans id>")
            raise ItemInvalide(
                f"{origine} (item '{ident}') : champs obligatoires absents ou vides : "
                f"{', '.join(manquants)}."
            )

        item_id = str(data["id"])
        category = str(data["category"])
        type_ = str(data["type"])

        if category not in CATEGORIES:
            raise ItemInvalide(
                f"{origine} (item '{item_id}') : category '{category}' invalide. "
                f"Attendu l'une de : {', '.join(sorted(CATEGORIES))}."
            )
        if type_ not in TYPES:
            raise ItemInvalide(
                f"{origine} (item '{item_id}') : type '{type_}' invalide. "
                f"Attendu l'un de : {', '.join(sorted(TYPES))}."
            )

        choices = data.get("choices", []) or []
        if type_ == "qcm":
            if not isinstance(choices, list) or len(choices) < 2:
                raise ItemInvalide(
                    f"{origine} (item '{item_id}') : un item de type 'qcm' doit fournir "
                    f"'choices' (liste d'au moins 2 propositions)."
                )
            lettre = str(data["expected"]).strip().upper()
            lettres_valides = _lettres_choix(choices)
            if lettre not in lettres_valides:
                raise ItemInvalide(
                    f"{origine} (item '{item_id}') : pour un qcm, 'expected' doit être la lettre "
                    f"de la bonne réponse (une de {', '.join(lettres_valides)}), reçu '{data['expected']}'."
                )
        else:
            if choices:
                raise ItemInvalide(
                    f"{origine} (item '{item_id}') : 'choices' n'est autorisé que pour type='qcm' "
                    f"(type actuel : '{type_}')."
                )

        validated = data.get("validated", False)
        if not isinstance(validated, bool):
            raise ItemInvalide(
                f"{origine} (item '{item_id}') : 'validated' doit être un booléen (true/false)."
            )

        return cls(
            id=item_id,
            category=category,
            type=type_,
            prompt=str(data["prompt"]),
            expected=str(data["expected"]),
            rubric=str(data["rubric"]),
            source=str(data["source"]),
            validated=validated,
            choices=[str(c) for c in choices],
            validated_by=str(data.get("validated_by", "") or ""),
            validated_at=str(data.get("validated_at", "") or ""),
        )

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "category": self.category,
            "type": self.type,
            "prompt": self.prompt,
            "expected": self.expected,
            "rubric": self.rubric,
            "source": self.source,
            "validated": self.validated,
        }
        if self.type == "qcm":
            d["choices"] = self.choices
        # N'émettre la traçabilité que si elle est renseignée : les items non
        # validés gardent exactement le format seed d'origine.
        if self.validated_by:
            d["validated_by"] = self.validated_by
        if self.validated_at:
            d["validated_at"] = self.validated_at
        return d


@dataclass
class Result:
    """Un résultat de mesure (voir SPEC : « Format d'un résultat »)."""

    item_id: str
    model: str
    response: str
    score: float
    scored_by: str
    timestamp: str = ""

    def __post_init__(self) -> None:
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()
        if self.scored_by not in SCORED_BY:
            raise ValueError(
                f"scored_by '{self.scored_by}' invalide. Attendu l'un de : {', '.join(sorted(SCORED_BY))}."
            )

    @classmethod
    def from_dict(cls, data: dict) -> Result:
        try:
            return cls(
                item_id=str(data["item_id"]),
                model=str(data["model"]),
                response=str(data.get("response", "")),
                score=float(data["score"]) if data.get("score") is not None else 0.0,
                scored_by=str(data["scored_by"]),
                timestamp=str(data.get("timestamp", "")),
            )
        except KeyError as exc:
            raise ValueError(f"Résultat malformé : champ manquant {exc}.") from exc

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "model": self.model,
            "response": self.response,
            "score": self.score,
            "scored_by": self.scored_by,
            "timestamp": self.timestamp,
        }


def _lettres_choix(choices: Iterable[str]) -> list[str]:
    """Retourne les lettres A, B, C... correspondant au nombre de propositions."""
    return [chr(ord("A") + i) for i in range(len(list(choices)))]


def _fichiers_jsonl(chemin: Path) -> list[Path]:
    if chemin.is_dir():
        return sorted(chemin.glob("*.jsonl"))
    if chemin.is_file():
        return [chemin]
    raise FileNotFoundError(f"Chemin d'items introuvable : {chemin}")


def charger_items(chemin: str | Path) -> list[Item]:
    """Charge et valide tous les items d'un fichier .jsonl ou d'un répertoire.

    Lève ItemInvalide (message clair, fichier + ligne) au premier item fautif,
    et refuse les identifiants dupliqués.
    """
    chemin = Path(chemin)
    fichiers = _fichiers_jsonl(chemin)
    if not fichiers:
        raise FileNotFoundError(f"Aucun fichier .jsonl trouvé dans : {chemin}")

    items: list[Item] = []
    vus: dict[str, str] = {}
    for fichier in fichiers:
        for numero, ligne in enumerate(_lignes_non_vides(fichier), start=1):
            origine = f"{fichier.name}:{numero}"
            try:
                data = json.loads(ligne)
            except json.JSONDecodeError as exc:
                raise ItemInvalide(
                    f"{origine} : JSON illisible sur cette ligne ({exc.msg})."
                ) from exc
            item = Item.from_dict(data, origine=origine)
            if item.id in vus:
                raise ItemInvalide(
                    f"{origine} : identifiant '{item.id}' déjà utilisé dans {vus[item.id]}. "
                    f"Les id d'items doivent être uniques."
                )
            vus[item.id] = origine
            items.append(item)
    return items


def _lignes_non_vides(fichier: Path) -> Iterator[str]:
    with fichier.open(encoding="utf-8") as fh:
        for ligne in fh:
            if ligne.strip():
                yield ligne


def ecrire_items(items: Iterable[Item], fichier: str | Path) -> Path:
    """Réécrit une liste d'items au format JSONL (un objet par ligne, ordre conservé)."""
    fichier = Path(fichier)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    with fichier.open("w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it.to_dict(), ensure_ascii=False) + "\n")
    return fichier


def charger_resultats(chemin: str | Path) -> list[Result]:
    """Charge tous les résultats (.jsonl) d'un fichier ou d'un répertoire (récursif)."""
    chemin = Path(chemin)
    if chemin.is_file():
        fichiers = [chemin]
    elif chemin.is_dir():
        fichiers = sorted(chemin.rglob("*.jsonl"))
    else:
        raise FileNotFoundError(f"Chemin de résultats introuvable : {chemin}")

    resultats: list[Result] = []
    for fichier in fichiers:
        for ligne in _lignes_non_vides(fichier):
            resultats.append(Result.from_dict(json.loads(ligne)))
    return resultats


def ecrire_resultats(resultats: Iterable[Result], fichier: str | Path) -> Path:
    """Écrit une liste de résultats au format JSONL (un objet par ligne)."""
    fichier = Path(fichier)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    with fichier.open("w", encoding="utf-8") as fh:
        for r in resultats:
            fh.write(json.dumps(r.to_dict(), ensure_ascii=False) + "\n")
    return fichier
