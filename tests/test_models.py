"""Parsing et validation des items (valides + malformés)."""

import json

import pytest

from kamerlang.models import ItemInvalide, charger_items

BASE_QCM = {
    "id": "t-001",
    "category": "camfranglais",
    "type": "qcm",
    "prompt": "prompt",
    "expected": "B",
    "choices": ["A. x", "B. y", "C. z", "D. w"],
    "rubric": "r",
    "source": "demo",
    "validated": False,
}

BASE_OUVERT = {
    "id": "t-002",
    "category": "commerce",
    "type": "traduction",
    "prompt": "prompt",
    "expected": "réponse",
    "rubric": "r",
    "source": "demo",
    "validated": False,
}


def _ecrire(tmp_path, objets):
    fichier = tmp_path / "items.jsonl"
    fichier.write_text("\n".join(json.dumps(o, ensure_ascii=False) for o in objets), encoding="utf-8")
    return fichier


def test_charge_items_demo(items_demo_path):
    items = charger_items(items_demo_path)
    assert len(items) == 3
    assert {it.type for it in items} == {"qcm", "traduction", "comprehension"}
    assert all(it.source == "demo" for it in items)
    assert all(it.validated is False for it in items)


def test_qcm_valide(tmp_path):
    items = charger_items(_ecrire(tmp_path, [BASE_QCM]))
    assert items[0].choices == ["A. x", "B. y", "C. z", "D. w"]


def test_ouvert_valide(tmp_path):
    items = charger_items(_ecrire(tmp_path, [BASE_OUVERT]))
    assert items[0].type == "traduction"
    assert items[0].choices == []


def test_category_invalide(tmp_path):
    mauvais = {**BASE_OUVERT, "category": "politique"}
    with pytest.raises(ItemInvalide, match="category"):
        charger_items(_ecrire(tmp_path, [mauvais]))


def test_type_invalide(tmp_path):
    mauvais = {**BASE_OUVERT, "type": "resume"}
    with pytest.raises(ItemInvalide, match="type"):
        charger_items(_ecrire(tmp_path, [mauvais]))


def test_champ_obligatoire_manquant(tmp_path):
    mauvais = {k: v for k, v in BASE_OUVERT.items() if k != "rubric"}
    with pytest.raises(ItemInvalide, match="rubric"):
        charger_items(_ecrire(tmp_path, [mauvais]))


def test_qcm_sans_choices(tmp_path):
    mauvais = {k: v for k, v in BASE_QCM.items() if k != "choices"}
    with pytest.raises(ItemInvalide, match="choices"):
        charger_items(_ecrire(tmp_path, [mauvais]))


def test_qcm_expected_hors_choix(tmp_path):
    mauvais = {**BASE_QCM, "expected": "Z"}
    with pytest.raises(ItemInvalide, match="lettre"):
        charger_items(_ecrire(tmp_path, [mauvais]))


def test_choices_sur_type_ouvert(tmp_path):
    mauvais = {**BASE_OUVERT, "choices": ["A", "B"]}
    with pytest.raises(ItemInvalide, match="choices"):
        charger_items(_ecrire(tmp_path, [mauvais]))


def test_json_illisible(tmp_path):
    fichier = tmp_path / "items.jsonl"
    fichier.write_text("{ceci n'est pas du json}\n", encoding="utf-8")
    with pytest.raises(ItemInvalide, match="JSON illisible"):
        charger_items(fichier)


def test_id_duplique(tmp_path):
    with pytest.raises(ItemInvalide, match="déjà utilisé"):
        charger_items(_ecrire(tmp_path, [BASE_QCM, {**BASE_OUVERT, "id": "t-001"}]))


def test_validated_non_booleen(tmp_path):
    mauvais = {**BASE_OUVERT, "validated": "oui"}
    with pytest.raises(ItemInvalide, match="booléen"):
        charger_items(_ecrire(tmp_path, [mauvais]))
