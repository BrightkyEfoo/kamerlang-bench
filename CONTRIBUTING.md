# Contribuer à kamerlang-bench 🇨🇲

Merci d'être là ! Ce projet mesure si les IA comprennent vraiment le français qu'on parle au Cameroun. Pour ça, on a besoin de **toi** — surtout si tu es locuteur natif.

Pas besoin de savoir coder. Tes deux contributions les plus précieuses sont toutes simples :

1. **proposer une expression réelle** (avec son vrai sens) ;
2. **valider ou corriger** les expressions déjà proposées.

## 1. Proposer une expression réelle

C'est le cœur du projet. Une bonne proposition tient en **4 lignes** :

- **Expression** : la phrase ou le mot, tel qu'on le dit vraiment.
- **Sens exact** : ce que ça veut dire, en français simple. Précise si c'est familier, moqueur, affectueux…
- **Exemple d'usage** : une phrase où l'expression apparaît naturellement.
- **Région** : où on l'entend (Douala, Yaoundé, Ouest, partout…) et éventuellement le milieu (jeunes, marché, WhatsApp…).

**Exemple :**

> - **Expression** : « je wanda »
> - **Sens exact** : je suis étonné, ça me dépasse (de l'anglais *to wonder*)
> - **Exemple** : « Il a réussi sans réviser ? Je wanda ! »
> - **Région** : partout, camfranglais courant

Envoie-la de la façon qui t'arrange :
- ouvre une **issue** GitHub (le plus simple), ou
- une **Pull Request** qui ajoute une ligne dans le bon fichier `data/items/…jsonl` (voir le format dans [`data/README.md`](data/README.md)).

Tu n'es pas obligé de rédiger le QCM ou le barème toi-même : donne-nous l'expression et son sens, on met en forme.

## 2. Valider un item existant (locuteurs natifs)

Tous les items de départ ont `"validated": false` : ce sont des **propositions à vérifier**. Si tu es locuteur natif, tu peux les faire passer à `true`.

Pour chaque item, vérifie **trois choses** :

1. **L'expression est-elle réelle et bien orthographiée ?**
2. **Le sens attendu (`expected`) est-il juste ?** Sinon, propose la correction.
3. **Le barème (`rubric`) est-il applicable ?**

Puis dis-nous simplement, par item (via une issue ou un commentaire de PR) :
- ✅ **OK** → on passe `validated: true`
- ✏️ **À corriger** → indique quoi (bon sens, bonne orthographe, variante régionale)
- ❌ **À retirer** → explique pourquoi (n'existe pas, contresens, trop rare)

**Règle d'or : on ne marque jamais un item `validated: true` sans le feu vert d'un locuteur natif.** En cas de désaccord entre locuteurs, on garde le sens le plus largement partagé et on note les variantes régionales.

## Quelques repères de qualité

- Une expression **réelle**, pas une supposition — on préfère 10 items sûrs à 100 inventés.
- Un **sens honnête** : si tu n'es pas certain, dis-le, on le note « à confirmer ».
- Respecte la vie privée : **pas de vrais numéros, noms ou références** de transaction dans les exemples.
- Les données sont publiées sous **CC BY-SA 4.0** : en contribuant, tu acceptes que ton apport soit partagé sous cette licence.

## Code de conduite (3 lignes)

- On se respecte : toutes les langues, régions et façons de parler sont les bienvenues, aucune n'est « mauvaise ».
- On critique les idées, jamais les personnes.
- On reste bienveillant et patient — beaucoup ici contribuent sur leur temps libre.

---

Une question ? Ouvre une issue, ou écris à Brightky. **On est ensemble.** 🙏
