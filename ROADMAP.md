# Roadmap publique

## v0 — le socle (objectif : 2 semaines)

- [ ] Schéma des items + 4 catégories définies
- [ ] 40+ items seed proposés
- [ ] Harness : mode manuel bout en bout (export → réponses → score → rapport)
- [ ] Backends API (Anthropic, OpenAI) + backend claude-cli
- [ ] CI verte (lint + tests)
- [ ] Premiers items validés par des locuteurs natifs

## v0.5 — premières mesures

- [x] Outillage de validation : `stats` (progression par catégorie) + `validate` (trace qui/quand)
- [ ] 100+ items validés
- [ ] Mesures sur 3+ modèles (chiffres réels publiés)
- [x] Leaderboard markdown auto-généré
- [ ] Appel public à contributions (LinkedIn + communauté tech Douala/Yaoundé)

## v1 — le benchmark cité

- [x] Juge LLM pour les réponses ouvertes (`judge`, scored_by=judge)
- [x] Accord inter-juges mesuré (`agreement` : accord exact + kappa de Cohen)
- [ ] Corréler juge LLM et notes humaines sur un lot réel (le juge n'est fiable qu'une fois cet accord validé)
- [ ] 300+ items, plusieurs contributeurs locuteurs natifs
- [ ] Site leaderboard public
- [ ] Extension : vocaux (ASR) ? autres pays francophones ? — décidé par les résultats
