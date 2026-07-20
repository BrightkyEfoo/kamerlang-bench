"""Accord inter-juges : accord exact et kappa de Cohen."""

import pytest

from kamerlang.agreement import (
    accord_exact,
    comparer_paire,
    comparer_tous,
    interpreter_kappa,
    kappa_cohen,
    rendre_rapport_markdown,
)


def test_accord_exact_parfait():
    assert accord_exact([1.0, 0.5, 0.0], [1.0, 0.5, 0.0]) == 1.0


def test_accord_exact_partiel():
    assert accord_exact([1.0, 0.5, 0.0], [1.0, 0.0, 0.0]) == pytest.approx(2 / 3)


def test_accord_exact_vide():
    assert accord_exact([], []) == 0.0


def test_kappa_parfait_plusieurs_categories():
    a = [1.0, 0.5, 0.0, 1.0, 0.0]
    assert kappa_cohen(a, list(a)) == 1.0


def test_kappa_une_seule_categorie_accord_total():
    # Les deux mettent tout à 1 : accord total, pas de hasard mesurable -> 1.0.
    assert kappa_cohen([1.0, 1.0, 1.0], [1.0, 1.0, 1.0]) == 1.0


def test_kappa_hasard_proche_de_zero():
    # Accord exact non nul mais dû au hasard -> kappa faible/négatif.
    a = [1.0, 0.0, 1.0, 0.0]
    b = [0.0, 1.0, 0.0, 1.0]  # jamais d'accord
    k = kappa_cohen(a, b)
    assert k < 0.0


def test_kappa_valeur_connue():
    # 2x2 classique : a=[1,1,0,0,1], b=[1,0,0,0,1]
    # po = 4/5 = 0.8 ; freq_a: 1->3,0->2 ; freq_b: 1->2,0->3
    # pe = (3/5*2/5) + (2/5*3/5) = 0.24+0.24 = 0.48
    # kappa = (0.8-0.48)/(1-0.48) = 0.32/0.52 = 0.6154
    a = [1.0, 1.0, 0.0, 0.0, 1.0]
    b = [1.0, 0.0, 0.0, 0.0, 1.0]
    assert kappa_cohen(a, b) == pytest.approx(0.6153846, abs=1e-4)


def test_interpreter_kappa_bornes():
    assert "désaccord" in interpreter_kappa(-0.1)
    assert interpreter_kappa(0.5) == "accord modéré"
    assert interpreter_kappa(0.95) == "accord presque parfait"


def test_comparer_paire_items_communs():
    notes_a = {"i1": 1.0, "i2": 0.5, "i3": 0.0}
    notes_b = {"i1": 1.0, "i2": 0.0, "i4": 1.0}  # i4 non commun, i3 absent chez b
    p = comparer_paire("A", notes_a, "B", notes_b)
    assert p.n_communs == 2  # i1, i2
    assert p.accord_exact == 0.5


def test_comparer_tous_exige_deux_juges():
    with pytest.raises(ValueError, match="au moins deux juges"):
        comparer_tous({"A": {"i1": 1.0}})


def test_rapport_markdown_contient_kappa_moyen():
    paires = comparer_tous({
        "A": {"i1": 1.0, "i2": 0.5},
        "B": {"i1": 1.0, "i2": 0.5},
    })
    md = rendre_rapport_markdown(paires)
    assert "Accord inter-juges" in md
    assert "Kappa moyen" in md
