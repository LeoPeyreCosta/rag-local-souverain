# Corpus réel : fiches pratiques de service-public.gouv.fr

37 fiches pratiques destinées aux agents publics, publiées par la Direction
de l'information légale et administrative (DILA) sur service-public.gouv.fr,
pour mesurer l'outil sur de vrais documents administratifs, et pas
seulement sur le corpus fictif de la commune.

## Source et licence

- Jeu de données « Fiches pratiques et ressources de Service-Public.gouv.fr
  Particuliers » (data.gouv.fr), producteur : Premier ministre, Direction de
  l'information légale et administrative.
- Archive : `https://lecomarquage.service-public.gouv.fr/vdd/3.5/part/zip/vosdroits-latest.zip`
  (version du 2 décembre 2026, 24,4 Mo, XML).
- Licence Ouverte. La date de mise à jour de chaque fiche est rappelée à la
  fin du document converti.

## Contenu

| Dossier | Identifiant | Fiches |
|---|---|---|
| Congés dans la fonction publique | N19978 | 24 |
| Conditions de travail dans la fonction publique | N431 | 13 |

`documents/` contient les 37 fiches converties en Markdown (665 000
caractères, 1 829 passages ; le corpus fictif en compte 33). Elles ont été
produites par [`outils/service_public.py`](../../outils/service_public.py),
sans retouche :

```sh
python outils/service_public.py vosdroits-latest.zip --dossiers N19978,N431 \
  --sortie corpus/service-public/documents
```

Le convertisseur garde les titres de situation (fonction publique d'État,
territoriale ou hospitalière ; fonctionnaire ou contractuel) et ne reprend
ni les liens, ni les références juridiques, ni le glossaire, ni les
adresses.

## Ce qui rend ce corpus plus difficile

- **La même règle, trois fois, avec des écarts.** Une fiche donne souvent
  les règles de la fonction publique d'État, puis de la territoriale, puis
  de l'hospitalière, presque mot pour mot. Le décès d'un partenaire de
  Pacs donne 2 jours dans la fonction publique d'État et 3 dans
  l'hospitalière ; un passage découpé sous le titre « Fonction publique
  hospitalière » ne contient plus ce titre.
- **Deux versions des mêmes règles.** La fiche F39774 décrit les
  autorisations d'absence applicables à partir du 1er janvier 2027 ; les
  fiches F34544 (mariage), F34545 (décès), F489 (enfant malade) restent
  valables jusqu'au 31 décembre 2026.
- **Des calculs.** Jours de congés au prorata, jours de fractionnement,
  plafond annuel du forfait télétravail.

## Questions

Écrites à la lecture des fiches, et versées avant toute mesure sur ce
corpus, au même format que le corpus fictif (voir
[`../README.md`](../README.md)) :

| Fichier | Rôle |
|---|---|
| `questions/developpement.jsonl` | 16 questions (12 avec réponse, 4 sans), pour la mise au point |
| `questions/controle.jsonl` | 30 questions (22 avec réponse, 8 sans), mesurées une seule fois. Plusieurs précisent la fonction publique ou la date, dont dépend la réponse ; 5 demandent un calcul ou d'appliquer une règle à un cas |
| `questions/controle-2.jsonl` | 36 questions (26 avec réponse, 10 sans), versées avant toute mesure de la correction qui suit le passage à mistral-nemo, pour la mesurer une seule fois. Elles portent sur 24 fiches que les deux autres jeux n'interrogent pas ou peu : 10 faits simples, 8 réponses qui dépendent de la situation précisée (fonction publique, statut, date), 4 lues dans un tableau, 4 calculs ou règles à appliquer. Les questions sans réponse frôlent presque toutes un fait présent (cancer du conjoint, quand la fiche ne parle que de celui d'un enfant) |
| `questions/controle-3.jsonl` | 30 questions (18 avec réponse, 12 sans), écrites sans connaître les erreurs des modèles, pendant que la consigne était mise au point sur les jeux déjà vus, et versées avant toute mesure, une fois figées les deux configurations à départager. Les questions avec réponse portent sur 17 fiches et sur des faits que les autres jeux n'interrogent pas : 6 faits directs, 6 règles à appliquer à un cas (date limite, calcul au prorata, indemnité compensatrice), 6 questions fermées (3 « oui », 3 « non »), en précisant la fonction publique, le statut ou l'année quand la réponse en dépend. Les 12 sans réponse frôlent un fait présent (autre fonction publique, autre année, autre situation) : 6 fermées, 6 demandent une durée, un nombre ou un montant |

**Correction après mesure.** `sp-c-12` (« J'ai pris 6 jours de congés
annuels en février : combien de jours de fractionnement ? ») attendait
1 jour, d'après le tableau de la fonction publique d'État ; mais dans la
fonction publique hospitalière, 6 jours en donnent 2. La question, ambiguë,
précise depuis le 2 décembre 2026 « fonctionnaire de l'État ». Les mesures
publiées avant cette date la posent sans cette précision.

Une question « sans réponse » porte sur un sujet que les 37 fiches
n'abordent pas (vérifié par recherche dans le texte) : forfait mobilités
durables, don du sang, permis de conduire, garde alternée… Plusieurs
frôlent un fait présent (le mariage de son fils, quand la fiche ne parle
que de son propre mariage).
