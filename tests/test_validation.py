"""Statistiques et application de la validation des items."""

import json

import pytest

from kamerlang.models import Item, charger_items
from kamerlang.validation import (
    appliquer_validation,
    rendre_stats_markdown,
    statistiques,
)


def _item(id_, category="camfranglais", validated=False):
    return Item(
        id=id_, category=category, type="comprehension", prompt="p",
        expected="e", rubric="r", source="demo", validated=validated,
    )


def test_statistiques_par_categorie():
    items = [
        _item("a1", "camfranglais", True),
        _item("a2", "camfranglais", False),
        _item("b1", "commerce", True),
    ]
    stats = {s.categorie: s for s in statistiques(items)}
    assert stats["camfranglais"].total == 2
    assert stats["camfranglais"].valides == 1
    assert stats["camfranglais"].pourcentage == 50.0
    assert stats["commerce"].valides == 1
    assert stats["global"].total == 3
    assert stats["global"].valides == 2


def test_stats_markdown_contient_global():
    md = rendre_stats_markdown(statistiques([_item("a1", validated=True)]))
    assert "**global**" in md
    assert "100%" in md


def _ecrire_items_bruts(fichier, dicos):
    with fichier.open("w", encoding="utf-8") as fh:
        for d in dicos:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")


def _base(id_, validated=False):
    return {
        "id": id_, "category": "commerce", "type": "comprehension",
        "prompt": "p", "expected": "e", "rubric": "r", "source": "demo",
        "validated": validated,
    }


def test_appliquer_validation_trace_qui_et_quand(tmp_path):
    f = tmp_path / "seed.jsonl"
    _ecrire_items_bruts(f, [_base("com-001"), _base("com-002")])

    bilan = appliquer_validation(tmp_path, ["com-001"], "Brightky", horodatage="2026-07-20T10:00:00Z")
    assert bilan.valides == ["com-001"]
    assert bilan.fichiers_modifies == ["seed.jsonl"]

    items = {it.id: it for it in charger_items(f)}
    assert items["com-001"].validated is True
    assert items["com-001"].validated_by == "Brightky"
    assert items["com-001"].validated_at == "2026-07-20T10:00:00Z"
    # L'autre item n'est pas touché.
    assert items["com-002"].validated is False
    assert items["com-002"].validated_by == ""


def test_appliquer_validation_idempotent(tmp_path):
    f = tmp_path / "seed.jsonl"
    _ecrire_items_bruts(f, [_base("com-001")])
    appliquer_validation(tmp_path, ["com-001"], "Brightky")
    bilan2 = appliquer_validation(tmp_path, ["com-001"], "QuelquunDautre")
    assert bilan2.valides == []
    assert bilan2.deja_valides == ["com-001"]
    # Le validateur d'origine est préservé.
    assert charger_items(f)[0].validated_by == "Brightky"


def test_appliquer_validation_id_introuvable(tmp_path):
    f = tmp_path / "seed.jsonl"
    _ecrire_items_bruts(f, [_base("com-001")])
    bilan = appliquer_validation(tmp_path, ["com-999"], "Brightky")
    assert bilan.introuvables == ["com-999"]
    assert bilan.valides == []


def test_item_non_valide_garde_format_seed(tmp_path):
    # Un item non validé ne doit PAS émettre validated_by/validated_at.
    it = _item("x1")
    assert "validated_by" not in it.to_dict()
    assert "validated_at" not in it.to_dict()
