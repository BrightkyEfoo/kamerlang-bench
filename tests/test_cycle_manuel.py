"""Cycle manuel complet sur les items demo : export -> import -> score -> report."""

import shutil

from kamerlang.__main__ import main


def test_cycle_manuel_bout_en_bout(tmp_path, items_demo_path, capsys):
    # Copie des items demo dans un répertoire isolé.
    items_dir = tmp_path / "items"
    items_dir.mkdir()
    shutil.copy(items_demo_path, items_dir / "demo.jsonl")

    prompts = tmp_path / "prompts.md"
    results = tmp_path / "results"
    report = tmp_path / "report.md"

    # 1. export
    code = main(["export", "--items", str(items_dir), "--model", "modele-test", "--out", str(prompts)])
    assert code == 0
    assert prompts.is_file()
    contenu = prompts.read_text(encoding="utf-8")
    assert "demo-001" in contenu and "demo-002" in contenu and "demo-003" in contenu

    # 2. On simule un humain qui colle les réponses.
    #    QCM demo-001 attend B ; on répond B (bon). Les ouverts reçoivent une réponse libre.
    #    On remplit les zones REPONSE vides une par une, dans l'ordre du fichier.
    import re

    reponses = iter(["B", "phrase factice de démonstration", "scène factice de test"])
    rempli = re.sub(
        r"<!-- REPONSE -->\n\n<!-- /REPONSE -->",
        lambda _m: f"<!-- REPONSE -->\n{next(reponses)}\n<!-- /REPONSE -->",
        contenu,
    )
    prompts.write_text(rempli, encoding="utf-8")

    # 3. import du fichier de réponses -> QCM scoré + fichier de notation généré
    code = main(["import", "--responses", str(prompts), "--items", str(items_dir), "--out", str(results)])
    assert code == 0
    out = capsys.readouterr().out
    assert "QCM scoré" in out
    assert "à noter" in out

    # Le fichier de notation a été créé à côté du fichier de réponses.
    notation = prompts.with_suffix(".notation.md")
    assert notation.is_file()

    # 4. Le juge remplit les scores (0.5 et 1) puis réimport.
    note = notation.read_text(encoding="utf-8")
    # Remplit chaque score vide successivement.
    note = note.replace("<!-- SCORE --><!-- /SCORE -->", "<!-- SCORE -->1<!-- /SCORE -->", 1)
    note = note.replace("<!-- SCORE --><!-- /SCORE -->", "<!-- SCORE -->0.5<!-- /SCORE -->", 1)
    notation.write_text(note, encoding="utf-8")

    code = main(["import", "--responses", str(notation), "--out", str(results)])
    assert code == 0
    assert "note(s) humaine(s)" in capsys.readouterr().out

    # 5. score -> report
    code = main(["score", "--items", str(items_dir), "--results", str(results), "--report", str(report)])
    assert code == 0
    assert report.is_file()
    rapport = report.read_text(encoding="utf-8")
    assert "modele-test" in rapport
    assert "camfranglais" in rapport
    assert "Global" in rapport

    # 3 résultats attendus : 1 QCM + 2 ouverts notés.
    from kamerlang.models import charger_resultats
    tous = charger_resultats(results)
    assert len(tous) == 3
    scores = {r.item_id: r.score for r in tous}
    assert scores["demo-001"] == 1.0  # QCM bonne réponse
    assert scores["demo-002"] == 1.0  # noté humain
    assert scores["demo-003"] == 0.5  # noté humain


def test_score_sans_resultats(tmp_path, items_demo_path):
    vide = tmp_path / "results"
    vide.mkdir()
    report = tmp_path / "report.md"
    code = main(["score", "--items", str(items_demo_path), "--results", str(vide), "--report", str(report)])
    assert code == 0
    assert "Aucun résultat" in report.read_text(encoding="utf-8")
