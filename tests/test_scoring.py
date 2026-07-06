"""Scoring QCM (exact match) et cycle de notation humaine."""

import pytest

from kamerlang.models import Item
from kamerlang.scoring import (
    generer_fichier_notation,
    parser_fichier_notation,
    scorer_automatiquement,
    scorer_qcm,
)


def _qcm(expected="B"):
    return Item(
        id="q1", category="camfranglais", type="qcm", prompt="p",
        expected=expected, rubric="r", source="demo",
        choices=["A. x", "B. y", "C. z", "D. w"],
    )


@pytest.mark.parametrize("reponse,attendu", [
    ("B", 1.0),
    (" b ", 1.0),
    ("B.", 1.0),
    ("B) la bonne", 1.0),
    ("Réponse : B", 1.0),
    ("La bonne réponse est B", 1.0),
    ("A", 0.0),
    ("", 0.0),
    ("aucune idée", 0.0),
])
def test_scorer_qcm(reponse, attendu):
    assert scorer_qcm(_qcm(), reponse) == attendu


def test_scorer_automatiquement_qcm():
    assert scorer_automatiquement(_qcm(), "B") == (1.0, "exact")


def test_scorer_automatiquement_ouvert_renvoie_none():
    ouvert = Item(id="o1", category="commerce", type="traduction", prompt="p",
                  expected="x", rubric="r", source="demo")
    assert scorer_automatiquement(ouvert, "réponse") is None


def _item_ouvert():
    return Item(id="o1", category="commerce", type="traduction", prompt="prompt",
                expected="phrase attendue", rubric="0/0.5/1", source="demo")


def test_notation_generation_et_reimport(tmp_path):
    fichier = tmp_path / "notation.md"
    generer_fichier_notation([(_item_ouvert(), "ma réponse")], "modele-x", fichier)
    contenu = fichier.read_text(encoding="utf-8")
    assert "Notation humaine" in contenu
    assert "o1" in contenu
    assert "ma réponse" in contenu

    # Le juge remplit le score.
    rempli = contenu.replace("<!-- SCORE --><!-- /SCORE -->", "<!-- SCORE -->0.5<!-- /SCORE -->")
    fichier.write_text(rempli, encoding="utf-8")

    resultats = parser_fichier_notation(fichier)
    assert len(resultats) == 1
    r = resultats[0]
    assert r.item_id == "o1"
    assert r.score == 0.5
    assert r.scored_by == "human"
    assert r.model == "modele-x"


def test_notation_score_manquant(tmp_path):
    fichier = tmp_path / "notation.md"
    generer_fichier_notation([(_item_ouvert(), "r")], "m", fichier)
    # On laisse le score vide.
    with pytest.raises(ValueError, match="score manquant"):
        parser_fichier_notation(fichier)


def test_notation_score_hors_bareme(tmp_path):
    fichier = tmp_path / "notation.md"
    generer_fichier_notation([(_item_ouvert(), "r")], "m", fichier)
    contenu = fichier.read_text(encoding="utf-8").replace(
        "<!-- SCORE --><!-- /SCORE -->", "<!-- SCORE -->3<!-- /SCORE -->"
    )
    fichier.write_text(contenu, encoding="utf-8")
    with pytest.raises(ValueError, match="hors barème"):
        parser_fichier_notation(fichier)


def test_notation_ignore_qcm(tmp_path):
    fichier = tmp_path / "notation.md"
    generer_fichier_notation([(_qcm(), "B")], "m", fichier)
    # Aucun bloc car les QCM ne partent pas en notation humaine.
    assert "ITEM q1" not in fichier.read_text(encoding="utf-8")
