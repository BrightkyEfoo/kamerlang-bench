"""CLI du harness kamerlang-bench.

Sous-commandes (conformes à la SPEC) :
  eval    — évalue des items avec un backend (API/CLI) ; mode manuel : renvoie la consigne
  export  — mode manuel : génère les prompts à coller (markdown numéroté)
  import  — mode manuel : réimporte un fichier de réponses OU un fichier de notation
  score   — agrège les résultats en un rapport markdown (leaderboard)

Tout est en français. Aucune clé requise pour export/import/score.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .agreement import charger_notes, comparer_tous, rendre_rapport_markdown
from .backends import BackendIndisponible, obtenir_backend
from .judge import juger_lot
from .manual_io import exporter_prompts, importer_reponses
from .models import Item, Result, charger_items, charger_resultats, ecrire_resultats
from .report import ecrire_rapport
from .scoring import (
    generer_fichier_notation,
    parser_fichier_notation,
    scorer_automatiquement,
)
from .validation import appliquer_validation, rendre_stats_markdown, statistiques


def _slug(nom: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in nom).strip("-") or "modele"


def _run_id() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%SZ")


def _est_fichier_notation(chemin: Path) -> bool:
    try:
        debut = chemin.read_text(encoding="utf-8")[:200]
    except OSError:
        return False
    return "Notation humaine" in debut


# --------------------------------------------------------------------------- #
# Commandes                                                                   #
# --------------------------------------------------------------------------- #


def cmd_export(args: argparse.Namespace) -> int:
    items = charger_items(args.items)
    sortie = Path(args.out)
    exporter_prompts(items, args.model, sortie)
    print(f"{len(items)} prompt(s) exporté(s) vers {sortie}")
    print("Colle les réponses du modèle entre les balises, puis :")
    print(f"  python -m kamerlang import --responses {sortie} --items {args.items} --out results/")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    fichier = Path(args.responses)
    if not fichier.is_file():
        print(f"Erreur : fichier introuvable : {fichier}", file=sys.stderr)
        return 1

    out = Path(args.out)

    # Cas 1 : fichier de NOTATION humaine (réponses ouvertes déjà notées).
    if _est_fichier_notation(fichier):
        resultats = parser_fichier_notation(fichier)
        model = resultats[0].model if resultats else "inconnu"
        chemin = ecrire_resultats(resultats, out / _slug(model) / f"{_run_id()}-humain.jsonl")
        print(f"{len(resultats)} note(s) humaine(s) importée(s) vers {chemin}")
        return 0

    # Cas 2 : fichier de RÉPONSES (export manuel rempli).
    items = charger_items(args.items)
    par_id: dict[str, Item] = {it.id: it for it in items}
    model, reponses = importer_reponses(fichier)

    resultats: list[Result] = []
    a_noter: list[tuple[Item, str]] = []
    inconnus: list[str] = []

    for item_id, reponse in reponses.items():
        item = par_id.get(item_id)
        if item is None:
            inconnus.append(item_id)
            continue
        auto = scorer_automatiquement(item, reponse)
        if auto is not None:
            score, scored_by = auto
            resultats.append(
                Result(item_id=item_id, model=model, response=reponse, score=score, scored_by=scored_by)
            )
        else:
            a_noter.append((item, reponse))

    if inconnus:
        print(f"Attention : {len(inconnus)} id inconnu(s) ignoré(s) : {', '.join(inconnus)}", file=sys.stderr)

    if resultats:
        chemin = ecrire_resultats(resultats, out / _slug(model) / f"{_run_id()}-qcm.jsonl")
        print(f"{len(resultats)} QCM scoré(s) automatiquement -> {chemin}")

    if a_noter:
        notation = fichier.with_suffix(".notation.md")
        generer_fichier_notation(a_noter, model, notation)
        print(f"{len(a_noter)} réponse(s) ouverte(s) à noter à la main -> {notation}")
        print("Remplis les scores (0 / 0.5 / 1) puis réimporte :")
        print(f"  python -m kamerlang import --responses {notation} --out results/")

    if not resultats and not a_noter:
        print("Aucune réponse exploitable trouvée dans le fichier.", file=sys.stderr)
        return 1
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    items = charger_items(args.items)
    backend = obtenir_backend(args.backend, args.model)

    ok, message = backend.disponible()
    if not ok:
        print(message, file=sys.stderr)
        # Le mode manuel n'est pas une erreur fatale : on oriente vers export.
        return 0 if args.backend.replace("_", "-") == "manual" else 2

    out = Path(args.out)
    resultats: list[Result] = []
    a_noter: list[tuple[Item, str]] = []

    for item in items:
        try:
            reponse = backend.generer(item.prompt)
        except BackendIndisponible as exc:
            print(f"Interruption : {exc}", file=sys.stderr)
            return 2
        auto = scorer_automatiquement(item, reponse)
        if auto is not None:
            score, scored_by = auto
            resultats.append(
                Result(item_id=item.id, model=args.model, response=reponse, score=score, scored_by=scored_by)
            )
        else:
            a_noter.append((item, reponse))
        print(f"  [{item.id}] évalué")

    run = _run_id()
    if resultats:
        chemin = ecrire_resultats(resultats, out / _slug(args.model) / f"{run}-qcm.jsonl")
        print(f"{len(resultats)} QCM scoré(s) -> {chemin}")
    if a_noter:
        notation = out / _slug(args.model) / f"{run}.notation.md"
        generer_fichier_notation(a_noter, args.model, notation)
        print(f"{len(a_noter)} réponse(s) ouverte(s) à noter -> {notation}")
        print(f"  python -m kamerlang import --responses {notation} --out {out}")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    items = charger_items(args.items)
    stats = statistiques(items)
    print("Progression de validation (locuteurs natifs) :")
    print(rendre_stats_markdown(stats))
    glob = stats[-1]
    restants = glob.total - glob.valides
    if restants:
        print(f"\nReste {restants} item(s) à valider avant de publier des mesures.")
    else:
        print("\nTous les items sont validés. Prêt pour des mesures publiables.")
    return 0


def _ids_depuis_args(args: argparse.Namespace) -> list[str]:
    ids: list[str] = list(args.id or [])
    if args.ids_file:
        chemin = Path(args.ids_file)
        if not chemin.is_file():
            raise FileNotFoundError(f"Fichier d'ids introuvable : {chemin}")
        for ligne in chemin.read_text(encoding="utf-8").splitlines():
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#"):
                ids.append(ligne)
    # Dédoublonnage en conservant l'ordre.
    vus: set[str] = set()
    uniques: list[str] = []
    for i in ids:
        if i not in vus:
            vus.add(i)
            uniques.append(i)
    return uniques


def cmd_validate(args: argparse.Namespace) -> int:
    ids = _ids_depuis_args(args)
    if not ids:
        print("Aucun id fourni. Utilise --id cmf-001 [--id ...] ou --ids-file fichier.txt", file=sys.stderr)
        return 1

    bilan = appliquer_validation(args.items, ids, args.by)

    if bilan.valides:
        print(f"{len(bilan.valides)} item(s) validé(s) par {args.by} : {', '.join(bilan.valides)}")
    if bilan.deja_valides:
        print(f"{len(bilan.deja_valides)} déjà validé(s), ignoré(s) : {', '.join(bilan.deja_valides)}")
    if bilan.fichiers_modifies:
        print(f"Fichiers mis à jour : {', '.join(bilan.fichiers_modifies)}")
    if bilan.introuvables:
        print(f"Attention : id introuvable(s) : {', '.join(bilan.introuvables)}", file=sys.stderr)
        return 1
    if not bilan.valides and not bilan.deja_valides:
        print("Rien à valider.", file=sys.stderr)
        return 1
    return 0


def cmd_agreement(args: argparse.Namespace) -> int:
    fichiers = list(args.files)
    if len(fichiers) < 2:
        print("Fournis au moins deux fichiers de juges (notation .md ou résultats .jsonl).", file=sys.stderr)
        return 1

    etiquettes = args.label or []
    annotations: dict[str, dict[str, float]] = {}
    for i, chemin in enumerate(fichiers):
        p = Path(chemin)
        if not p.is_file():
            print(f"Erreur : fichier introuvable : {p}", file=sys.stderr)
            return 1
        nom = etiquettes[i] if i < len(etiquettes) else p.stem
        annotations[nom] = charger_notes(p)

    paires = comparer_tous(annotations)
    if all(p.n_communs == 0 for p in paires):
        print("Aucun item commun entre les juges — vérifie qu'ils ont noté les mêmes items.", file=sys.stderr)
        return 1

    print(rendre_rapport_markdown(paires))
    if args.report:
        Path(args.report).write_text(rendre_rapport_markdown(paires) + "\n", encoding="utf-8")
        print(f"\nRapport écrit : {args.report}")
    return 0


def cmd_judge(args: argparse.Namespace) -> int:
    fichier = Path(args.responses)
    if not fichier.is_file():
        print(f"Erreur : fichier introuvable : {fichier}", file=sys.stderr)
        return 1

    items = charger_items(args.items)
    par_id: dict[str, Item] = {it.id: it for it in items}
    model, reponses = importer_reponses(fichier)

    backend = obtenir_backend(args.judge_backend, args.judge_model)
    ok, message = backend.disponible()
    if not ok:
        print(message, file=sys.stderr)
        return 2

    a_juger: list[tuple[Item, str]] = []
    inconnus: list[str] = []
    for item_id, reponse in reponses.items():
        item = par_id.get(item_id)
        if item is None:
            inconnus.append(item_id)
            continue
        if item.type != "qcm":
            a_juger.append((item, reponse))

    if inconnus:
        print(f"Attention : {len(inconnus)} id inconnu(s) ignoré(s) : {', '.join(inconnus)}", file=sys.stderr)
    if not a_juger:
        print("Aucune réponse ouverte à juger (les QCM sont scorés en exact match).", file=sys.stderr)
        return 1

    resultats, echecs = juger_lot(a_juger, backend)

    out = Path(args.out)
    if resultats:
        chemin = ecrire_resultats(
            resultats, out / _slug(model) / f"{_run_id()}-juge-{_slug(args.judge_model)}.jsonl"
        )
        print(f"{len(resultats)} réponse(s) notée(s) par le juge « {args.judge_model} » -> {chemin}")
    for item_id, raison in echecs:
        print(f"Échec juge sur '{item_id}' : {raison}", file=sys.stderr)
    if not resultats:
        return 1
    print("Astuce : compare le juge aux notes humaines avec `kamerlang agreement`.")
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    items = charger_items(args.items)
    resultats = charger_resultats(args.results)
    chemin = ecrire_rapport(items, resultats, args.report)
    print(f"Rapport écrit : {chemin} ({len(resultats)} résultat(s), {len(items)} item(s))")
    return 0


# --------------------------------------------------------------------------- #
# Parseur                                                                     #
# --------------------------------------------------------------------------- #


def construire_parseur() -> argparse.ArgumentParser:
    parseur = argparse.ArgumentParser(
        prog="kamerlang",
        description="Harness d'évaluation du français camerounais par les LLM (kamerlang-bench).",
    )
    parseur.add_argument("--version", action="version", version=f"kamerlang {__version__}")
    sous = parseur.add_subparsers(dest="commande", required=True, metavar="commande")

    p_eval = sous.add_parser("eval", help="Évalue des items avec un backend.")
    p_eval.add_argument("--items", required=True, help="Fichier .jsonl ou répertoire d'items.")
    p_eval.add_argument(
        "--backend", required=True,
        choices=["manual", "anthropic", "openai", "claude-cli"],
        help="Backend d'inférence.",
    )
    p_eval.add_argument("--model", required=True, help="Nom du modèle (étiquette du run).")
    p_eval.add_argument("--out", default="results/", help="Répertoire de sortie des résultats.")
    p_eval.set_defaults(func=cmd_eval)

    p_exp = sous.add_parser("export", help="Mode manuel : génère les prompts à coller.")
    p_exp.add_argument("--items", required=True, help="Fichier .jsonl ou répertoire d'items.")
    p_exp.add_argument("--format", default="md", choices=["md"], help="Format d'export (md).")
    p_exp.add_argument("--model", default="modele-manuel", help="Nom du modèle évalué.")
    p_exp.add_argument("--out", default="prompts.md", help="Fichier markdown de sortie.")
    p_exp.set_defaults(func=cmd_export)

    p_imp = sous.add_parser("import", help="Mode manuel : réimporte réponses ou notation.")
    p_imp.add_argument("--responses", required=True, help="Fichier de réponses OU de notation.")
    p_imp.add_argument("--items", default="data/items/", help="Items (nécessaires pour scorer les QCM).")
    p_imp.add_argument("--out", default="results/", help="Répertoire de sortie des résultats.")
    p_imp.set_defaults(func=cmd_import)

    p_sta = sous.add_parser("stats", help="Progression de validation des items par catégorie.")
    p_sta.add_argument("--items", default="data/items/", help="Fichier .jsonl ou répertoire d'items.")
    p_sta.set_defaults(func=cmd_stats)

    p_val = sous.add_parser("validate", help="Marque des items comme validés (locuteur natif).")
    p_val.add_argument("--items", default="data/items/", help="Fichier .jsonl ou répertoire d'items.")
    p_val.add_argument("--id", action="append", help="Id d'un item à valider (répétable).")
    p_val.add_argument("--ids-file", help="Fichier texte : un id par ligne (# = commentaire).")
    p_val.add_argument("--by", required=True, help="Nom du locuteur natif qui valide.")
    p_val.set_defaults(func=cmd_validate)

    p_jug = sous.add_parser("judge", help="Note les réponses ouvertes via un juge LLM (scored_by=judge).")
    p_jug.add_argument("--responses", required=True, help="Fichier de réponses (issu de export, rempli).")
    p_jug.add_argument("--items", default="data/items/", help="Items (rubriques + catégories).")
    p_jug.add_argument(
        "--judge-backend", required=True,
        choices=["manual", "anthropic", "openai", "claude-cli"],
        help="Backend du juge LLM.",
    )
    p_jug.add_argument("--judge-model", required=True, help="Modèle juge (étiquette du run).")
    p_jug.add_argument("--out", default="results/", help="Répertoire de sortie des résultats.")
    p_jug.set_defaults(func=cmd_judge)

    p_agr = sous.add_parser("agreement", help="Mesure l'accord inter-juges (accord exact + kappa).")
    p_agr.add_argument("files", nargs="+", help="Fichiers de juges (notation .md ou résultats .jsonl).")
    p_agr.add_argument("--label", action="append", help="Étiquette d'un juge (répétable, dans l'ordre des fichiers).")
    p_agr.add_argument("--report", help="Écrit aussi le rapport markdown dans ce fichier.")
    p_agr.set_defaults(func=cmd_agreement)

    p_sco = sous.add_parser("score", help="Agrège les résultats en un rapport markdown.")
    p_sco.add_argument("--items", default="data/items/", help="Items (pour connaître les catégories).")
    p_sco.add_argument("--results", required=True, help="Fichier .jsonl ou répertoire de résultats.")
    p_sco.add_argument("--report", default="report.md", help="Fichier rapport de sortie.")
    p_sco.set_defaults(func=cmd_score)

    return parseur


def main(argv: list[str] | None = None) -> int:
    parseur = construire_parseur()
    args = parseur.parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
