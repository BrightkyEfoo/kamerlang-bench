"""Export/import du mode manuel (prompts numérotés + fichier de réponses).

Format d'export : markdown numéroté, un bloc par item, avec des balises stables
`<!-- ITEM <id> -->` et une zone `<!-- REPONSE -->...<!-- /REPONSE -->` que
l'utilisateur remplit en collant la réponse du modèle. Le même fichier sert donc
à l'export et à l'import (aller-retour), ce qui évite tout désalignement des id.
"""

from __future__ import annotations

import re
from pathlib import Path

from .models import Item

_ENTETE = """# Prompts à évaluer — kamerlang-bench (mode manuel)

Modèle : {model}

Pour chaque item : copie le **Prompt** dans ton chat, puis colle la réponse du
modèle entre les balises `<!-- REPONSE -->` et `<!-- /REPONSE -->`.
Ne modifie pas les lignes de balise `ITEM`. Réimporte ensuite avec
`kamerlang import --responses <ce-fichier>`.

"""

_GABARIT = """\
<!-- ITEM {item_id} -->
## {numero}. {item_id} — {category} / {type}

**Prompt**

{prompt}
{choix}
**Réponse du modèle**

<!-- REPONSE -->
{reponse}
<!-- /REPONSE -->

---
"""


def _bloc_choix(item: Item) -> str:
    if item.type != "qcm" or not item.choices:
        return ""
    lignes = "\n".join(item.choices)
    return f"\n{lignes}\n"


def exporter_prompts(items: list[Item], model: str, fichier: str | Path) -> Path:
    """Écrit le markdown numéroté des prompts (aller-retour manuel)."""
    fichier = Path(fichier)
    fichier.parent.mkdir(parents=True, exist_ok=True)
    blocs = []
    for numero, item in enumerate(items, start=1):
        blocs.append(
            _GABARIT.format(
                item_id=item.id,
                numero=numero,
                category=item.category,
                type=item.type,
                prompt=item.prompt,
                choix=_bloc_choix(item),
                reponse="",
            )
        )
    fichier.write_text(_ENTETE.format(model=model) + "\n".join(blocs), encoding="utf-8")
    return fichier


_RE_MODELE = re.compile(r"Modèle\s*:\s*(?P<m>.+)")
# L'id d'un item ne contient pas d'espace : on l'exige ici pour ne pas confondre
# avec le « <!-- ITEM ... --> » cité en exemple dans l'en-tête d'instructions.
_RE_BLOC = re.compile(r"<!-- ITEM (?P<id>\S+) -->(?P<corps>.*?)(?=<!-- ITEM |\Z)", re.DOTALL)
_RE_REPONSE = re.compile(r"<!-- REPONSE -->(?P<r>.*?)<!-- /REPONSE -->", re.DOTALL)


def importer_reponses(fichier: str | Path) -> tuple[str, dict[str, str]]:
    """Réimporte un fichier de réponses.

    Retourne (modele, {item_id: reponse}). Une réponse vide est conservée telle
    quelle (chaîne vide) — c'est au scoring de décider quoi en faire.
    """
    fichier = Path(fichier)
    texte = fichier.read_text(encoding="utf-8")
    m = _RE_MODELE.search(texte)
    model = m.group("m").strip() if m else "inconnu"

    reponses: dict[str, str] = {}
    for bloc in _RE_BLOC.finditer(texte):
        item_id = bloc.group("id").strip()
        m_rep = _RE_REPONSE.search(bloc.group("corps"))
        reponses[item_id] = m_rep.group("r").strip() if m_rep else ""

    if not reponses:
        raise ValueError(
            f"{fichier.name} : aucun bloc d'item trouvé. Ce fichier a-t-il bien été "
            f"généré par `kamerlang export` ?"
        )
    return model, reponses
