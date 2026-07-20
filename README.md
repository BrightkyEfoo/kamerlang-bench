# kamerlang-bench

**Les IA comprennent-elles le français camerounais ?** On mesure, avec un benchmark ouvert.

Les grands modèles de langue sont évalués sur du français de Paris. Mais le français qu'on parle à Douala — le camfranglais, les expressions locales, les contextes Mobile Money et commerce de quartier — personne ne mesure si les IA le comprennent. Ce projet construit ce jeu d'évaluation, en public.

## État : en construction 🚧

Projet démarré en juillet 2026, construit en public — suivez l'avancement épisode par épisode sur LinkedIn : [@BrightkyEfoo](https://linkedin.com/in/brightkyefoo).

## Comment ça marche

- `data/` — les items de test (camfranglais, expressions, commerce, contexte local), chacun validé par des locuteurs natifs avant d'entrer au benchmark
- `src/kamerlang/` — le harness d'évaluation : export des prompts, backends API ou mode manuel sans budget, scoring, leaderboard
- `results/` — les mesures réelles, reproductibles

## Utilisation du harness

```bash
pip install -e .

# 1. Où en est la validation des items (par des locuteurs natifs) ?
python -m kamerlang stats --items data/items/

# 2. Valider des items (trace qui valide et quand)
python -m kamerlang validate --items data/items/ --id cmf-001 --id com-001 --by Brightky

# 3. Évaluer un modèle
#    - mode sans budget : export -> tu colles les réponses -> import
python -m kamerlang export --items data/items/ --model mon-modele --out prompts.md
python -m kamerlang import --responses prompts.md --items data/items/ --out results/
#    - ou avec un backend : manual | anthropic | openai | claude-cli
python -m kamerlang eval --items data/items/ --backend claude-cli --model claude --out results/

# 4. Noter les réponses ouvertes par un juge LLM (jalon v1)
python -m kamerlang judge --responses prompts.md --items data/items/ \
    --judge-backend claude-cli --judge-model claude --out results/

# 5. Mesurer l'accord entre deux correcteurs (accord exact + kappa de Cohen)
python -m kamerlang agreement results/mon-modele/juge.jsonl results/mon-modele/humain.jsonl \
    --label juge --label humain

# 6. Générer le leaderboard markdown
python -m kamerlang score --items data/items/ --results results/ --report report.md
```

Un score n'est publiable que si (a) les items concernés sont `validated: true` et
(b) l'accord entre correcteurs sur les réponses ouvertes est mesuré et suffisant.

## Contribuer

Tu parles camerounais ? Ta contribution la plus précieuse est une expression réelle avec son sens exact — voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Code : MIT · Données : CC BY-SA 4.0

---

*Coder ? Pas un art, pas un métier, mais une vie.* — `brightky@douala:~`
