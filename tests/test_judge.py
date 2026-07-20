"""Juge LLM des réponses ouvertes (avec backend factice)."""

import pytest

from kamerlang.backends.base import Backend, BackendIndisponible
from kamerlang.judge import (
    NoteJugeIllisible,
    construire_prompt_juge,
    juger_lot,
    parser_note_juge,
    scorer_par_juge,
)
from kamerlang.models import Item


class FauxJuge(Backend):
    """Backend factice : renvoie une sortie prédéfinie (ou lève)."""

    def __init__(self, sortie="SCORE: 1", modele="faux-juge", indispo=False):
        super().__init__(modele)
        self.sortie = sortie
        self._indispo = indispo
        self.prompts_vus = []

    def disponible(self):
        return (not self._indispo, "" if not self._indispo else "juge indisponible")

    def generer(self, prompt):
        if self._indispo:
            raise BackendIndisponible("juge indisponible")
        self.prompts_vus.append(prompt)
        return self.sortie


def _item_ouvert(id_="o1", type_="comprehension"):
    return Item(id=id_, category="commerce", type=type_, prompt="Que veut dire X ?",
                expected="la bonne réponse", rubric="1 si complet, 0.5 partiel, 0 sinon", source="demo")


def _qcm():
    return Item(id="q1", category="camfranglais", type="qcm", prompt="p",
                expected="B", rubric="r", source="demo", choices=["A x", "B y"])


@pytest.mark.parametrize("sortie,attendu", [
    ("SCORE: 1", 1.0),
    ("SCORE: 0.5", 0.5),
    ("SCORE: 0", 0.0),
    ("score = 1", 1.0),
    ("0,5", 0.5),
    ("Je pense que la note est 0.5 au vu de la rubrique.", 0.5),
    ("SCORE:1\nJustification: correct", 1.0),
])
def test_parser_note_juge_formats(sortie, attendu):
    assert parser_note_juge(sortie) == attendu


@pytest.mark.parametrize("sortie", ["", "aucune note", "SCORE: 3", "0.75"])
def test_parser_note_juge_illisible(sortie):
    with pytest.raises(NoteJugeIllisible):
        parser_note_juge(sortie)


def test_prompt_juge_contient_rubrique_et_reponse():
    p = construire_prompt_juge(_item_ouvert(), "ma réponse")
    assert "rubrique" in p.lower()
    assert "ma réponse" in p
    assert "SCORE:" in p


def test_scorer_par_juge_ok():
    r = scorer_par_juge(_item_ouvert(), "réponse du modèle", FauxJuge("SCORE: 0.5"))
    assert r.score == 0.5
    assert r.scored_by == "judge"
    assert r.item_id == "o1"
    assert r.model == "faux-juge"


def test_scorer_par_juge_sortie_illisible():
    with pytest.raises(NoteJugeIllisible):
        scorer_par_juge(_item_ouvert(), "r", FauxJuge("je ne sais pas"))


def test_juger_lot_ignore_qcm_et_collecte_echecs():
    juge = FauxJuge("SCORE: 1")
    items_reponses = [(_item_ouvert("o1"), "r1"), (_qcm(), "B"), (_item_ouvert("o2"), "r2")]
    resultats, echecs = juger_lot(items_reponses, juge)
    assert [r.item_id for r in resultats] == ["o1", "o2"]  # q1 (qcm) ignoré
    assert echecs == []
    assert all(r.scored_by == "judge" for r in resultats)


def test_juger_lot_backend_indisponible_va_en_echec():
    juge = FauxJuge(indispo=True)
    resultats, echecs = juger_lot([(_item_ouvert("o1"), "r")], juge)
    assert resultats == []
    assert echecs and echecs[0][0] == "o1"
