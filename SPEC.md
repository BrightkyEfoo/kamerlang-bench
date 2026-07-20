# SPEC — kamerlang-bench v0

## Objectif

Benchmark open source mesurant la compréhension du français camerounais (camfranglais, expressions locales, contextes commerce/Mobile Money) par les modèles de langue. Porté par Brightman Efo'o (@BrightkyEfoo). Licence MIT (code) / CC BY-SA 4.0 (données).

## Contrats d'interface (FIGÉS — ne pas dévier)

### Format d'un item de test (data/items/*.jsonl, un JSON par ligne)

```json
{
  "id": "cmf-001",
  "category": "camfranglais | expressions | commerce | contexte_local",
  "type": "comprehension | traduction | qcm",
  "prompt": "texte envoyé au modèle",
  "expected": "réponse attendue (pour traduction/comprehension) OU lettre correcte (qcm)",
  "choices": ["A ...", "B ...", "C ...", "D ..."],
  "rubric": "critères de notation 0/0.5/1 pour le juge humain ou LLM",
  "source": "origine réelle de l'expression (validée locuteur natif)",
  "validated": false
}
```

`choices` uniquement pour type=qcm. `validated` passe à true après validation par un locuteur natif (Brightky au départ).

### Format d'un résultat (results/<model>/<run-id>.jsonl)

```json
{"item_id": "cmf-001", "model": "claude-sonnet-5", "response": "...", "score": 1.0, "scored_by": "exact|human|judge", "timestamp": "ISO8601"}
```

### CLI du harness

```
python -m kamerlang eval --items data/items/ --backend manual|anthropic|openai|claude-cli --model <nom> --out results/
python -m kamerlang export --items data/items/ --format md   # mode manuel : génère les prompts à coller
python -m kamerlang import --responses <fichier> --out results/  # mode manuel : réimporte les réponses
python -m kamerlang score --results results/ --report report.md  # scoring + leaderboard markdown
```

## Organisation

- **Données** : data/ — schéma, items seed, README data, CONTRIBUTING (racine)
- **Harness** : src/kamerlang/, tests/, .github/ — data/items/exemple-format.jsonl contient 3 items factices marqués "demo" pour les tests

## Critères d'acceptation v0

1. `pip install -e . && pytest` vert
2. Mode manuel bout en bout : export → fichier de réponses → import → score → report.md avec tableau par catégorie
3. Backends anthropic/openai implémentés mais optionnels (clé absente = message clair, pas de crash)
4. Backend claude-cli : appelle `claude -p "<prompt>"` si le binaire existe (abonnement Max), sinon message clair
5. ≥ 40 items seed répartis sur les 4 catégories, tous `validated: false` (validation Brightky ensuite)
6. Scoring : exact match pour qcm ; les types ouverts partent en scored_by=human via un fichier de notation généré (le juge LLM est un jalon v1, pas v0)

## Contraintes

- Python 3.10+, stdlib au maximum (requests/httpx et pytest seuls extras autorisés)
- Aucune donnée inventée présentée comme validée : les items seed sont des propositions à faire valider par des locuteurs natifs
- Tout en français (docs, messages CLI)

## Extensions v0.5 / v1 (additives — les contrats v0 restent valides)

Les ajouts ci-dessous n'altèrent aucun champ existant ; ils sont rétro-compatibles
(un item ou un outil v0 continue de fonctionner tel quel).

### Champs d'item optionnels (traçabilité de validation)

```json
{ "validated": true, "validated_by": "Brightky", "validated_at": "2026-07-20T10:00:00Z" }
```

`validated_by` / `validated_at` ne sont émis que lorsqu'un item est validé. Un item
non validé conserve exactement le format seed d'origine (ces clés sont absentes).

### Sous-commandes ajoutées

```
python -m kamerlang stats     --items data/items/                 # progression de validation par catégorie
python -m kamerlang validate  --items data/items/ --id <id> --by <nom>   # marque des items validés (trace qui/quand)
python -m kamerlang judge     --responses <fichier> --judge-backend <b> --judge-model <m> --out results/
                              # note les réponses ouvertes via un juge LLM (scored_by=judge)
python -m kamerlang agreement <fichier_juge_a> <fichier_juge_b> [--label ...] [--report x.md]
                              # accord inter-juges : accord exact + kappa de Cohen
```

Le juge LLM ne remplace pas la notation humaine : il n'est fiable qu'une fois son
accord avec les humains mesuré (via `agreement`). C'est la garantie méthodologique
avant toute publication de chiffres.
