# kamerlang-bench

**Les IA comprennent-elles le français camerounais ?** On mesure, avec un benchmark ouvert.

Les grands modèles de langue sont évalués sur du français de Paris. Mais le français qu'on parle à Douala — le camfranglais, les expressions locales, les contextes Mobile Money et commerce de quartier — personne ne mesure si les IA le comprennent. Ce projet construit ce jeu d'évaluation, en public.

## État : en construction 🚧

Projet démarré en juillet 2026, construit en public — suivez l'avancement épisode par épisode sur LinkedIn : [@BrightkyEfoo](https://linkedin.com/in/brightkyefoo).

## Comment ça marche

- `data/` — les items de test (camfranglais, expressions, commerce, contexte local), chacun validé par des locuteurs natifs avant d'entrer au benchmark
- `src/kamerlang/` — le harness d'évaluation : export des prompts, backends API ou mode manuel sans budget, scoring, leaderboard
- `results/` — les mesures réelles, reproductibles

## Contribuer

Tu parles camerounais ? Ta contribution la plus précieuse est une expression réelle avec son sens exact — voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Code : MIT · Données : CC BY-SA 4.0

---

*Coder ? Pas un art, pas un métier, mais une vie.* — `brightky@douala:~`
