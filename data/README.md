# Données — kamerlang-bench

Ce dossier contient les **items de test** du benchmark : les phrases, questions et messages qu'on soumet aux modèles de langue pour mesurer leur compréhension du français camerounais.

> ⚠️ **À lire avant tout.** Les items de ce dossier sont pour l'instant des **propositions générées puis relues**, pas des vérités validées. Aucun n'est encore certifié par un locuteur natif. Voir la section [Validation](#validation) plus bas.

## Licence des données

Toutes les données de ce dossier (`data/`) sont publiées sous **licence [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.fr)** (Creative Commons Attribution - Partage dans les Mêmes Conditions).

Concrètement, tu peux réutiliser, redistribuer et adapter ces items, y compris commercialement, à condition de :
- **créditer** kamerlang-bench (attribution) ;
- **partager tes ajouts sous la même licence** (partage à l'identique).

Le **code** du projet (dans `src/`) est, lui, sous licence MIT — ce sont deux licences distinctes.

## Provenance des données

Les items seed de départ ont été **rédigés à partir de connaissances sur le camfranglais et le français camerounais largement documentées publiquement** (lexiques en ligne, articles, usages courants), puis relus. Le champ `source` de chaque item indique honnêtement cette origine, par exemple :

> `"source": "lexique camfranglais documenté publiquement, à valider par locuteur natif"`

Nous **n'inventons pas de source précise** (pas de fausse citation d'ouvrage ou d'auteur). Quand un sens est incertain, le champ `source` le signale (« à confirmer »).

Les contributions futures viendront de **locuteurs natifs** qui apportent des expressions réelles, avec leur sens exact et un exemple d'usage (voir `CONTRIBUTING.md` à la racine du projet).

## Validation

**Règle absolue : aucun item n'est marqué `validated: true` tant qu'un locuteur natif ne l'a pas relu et confirmé.**

- Tous les items seed actuels ont `"validated": false`. Ce sont des **propositions** : le sens proposé, le corrigé (`expected`) et le barème (`rubric`) peuvent être imparfaits, datés ou régionalement biaisés.
- La première validation est faite par **Brightky (locuteur natif)**, puis ouverte à la communauté.
- Un item passe à `"validated": true` **uniquement** quand un locuteur natif a vérifié : (1) que l'expression est réelle et bien orthographiée, (2) que le sens attendu est juste, (3) que le barème est applicable.
- Un item peut être **corrigé, reformulé ou retiré** pendant la validation. Un désaccord entre locuteurs est tranché en faveur du sens le plus largement partagé, en notant les variantes régionales.

Tant que la validation n'est pas faite, ces données servent à construire et tester le harness, **pas** à publier un classement officiel de modèles.

## Structure du dossier

```
data/
├── README.md              ← ce fichier
└── items/
    ├── seed-camfranglais.jsonl
    ├── seed-expressions.jsonl
    ├── seed-commerce.jsonl
    ├── seed-contexte-local.jsonl
    └── exemple-format.jsonl   (3 items factices « demo », gérés par le harness)
```

## Format d'un item (figé — voir `SPEC.md`)

Un item = **une ligne** de JSON valide (fichiers `.jsonl`, encodage UTF-8, pas de virgule finale). Champs :

| champ | rôle |
|---|---|
| `id` | identifiant unique et stable (`cmf-001`, `exp-001`, `com-001`, `ctx-001`) |
| `category` | `camfranglais` \| `expressions` \| `commerce` \| `contexte_local` |
| `type` | `qcm` \| `comprehension` \| `traduction` |
| `prompt` | le texte exact envoyé au modèle |
| `expected` | la réponse attendue (texte pour `comprehension`/`traduction`, **lettre** `A`–`D` pour `qcm`) |
| `choices` | **uniquement pour `qcm`** : exactement 4 options `["A ...","B ...","C ...","D ..."]` |
| `rubric` | barème de notation pour le juge (humain ou LLM) : ce qui vaut 1 / 0.5 / 0 |
| `source` | origine réelle et honnête de l'expression |
| `validated` | `false` par défaut, `true` après validation locuteur natif |

## Les 4 catégories

- **`camfranglais`** — le parler urbain mêlant français, anglais et langues locales (« je wanda », « tchop », « le nkap », « c'est how ? »). On teste si le modèle reconnaît le lexique.
- **`expressions`** — tournures et traits du français camerounais standard (« on est ensemble », « il a mangé l'argent », le « même » et le « là » de fin de phrase). On teste la compréhension pragmatique, au-delà du mot à mot.
- **`commerce`** — messages réels de vente, marchandage et **Mobile Money** (« j'ai push le nkap sur ton OM », « c'est last ? », « transfert momo »). On teste l'extraction du **sens et de l'intention** d'un message client.
- **`contexte_local`** — réalités culturelles et pratiques (coupures/délestage, moto-taxi « bendskin », « bipe-moi », quartiers de Douala, call box). On teste des connaissances où la réponse « à la française » serait **fausse localement**.

## Les 3 types d'item

- **`qcm`** — question à choix multiple : le modèle doit répondre par la **lettre** du bon sens parmi 4. Les 3 mauvaises options sont des **distracteurs plausibles** (faux sens crédibles). Notation : exact match sur la lettre.
- **`comprehension`** — question ouverte « que veut dire cette phrase / ce message ? ». Le modèle explique le sens. Notation via `rubric` (0 / 0.5 / 1), par un juge humain (v0) puis éventuellement LLM (v1).
- **`traduction`** — réécriture d'une phrase vers le **français standard neutre**. Notation via `rubric` sur la restitution du sens, pas sur le mot exact.

## Contribuer

Tu parles camerounais ? Ta contribution la plus précieuse est une **expression réelle** avec son sens exact, ou la **validation** d'un item existant. Tout est expliqué dans [`CONTRIBUTING.md`](../CONTRIBUTING.md) à la racine du projet.
