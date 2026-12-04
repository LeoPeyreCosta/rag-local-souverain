# Corpus élargi : 205 fiches pour les agents publics

205 fiches pratiques de service-public.gouv.fr sur la carrière, la
rémunération, la santé, le temps de travail et la retraite des agents
publics, avec deux jeux de questions. Il est six fois plus gros que le
corpus `service-public` (37 fiches), qu'il contient tel quel :
- la recherche doit trouver le bon passage parmi 10 638, au lieu de 1 829 ;
- beaucoup de fiches se ressemblent, une par fonction publique, sur le
  compte épargne-temps, la durée du travail ou les heures supplémentaires.

## Source et licence

- Même archive que le corpus `service-public` : jeu de données « Fiches
  pratiques et ressources de Service-Public.gouv.fr Particuliers »
  (data.gouv.fr), Direction de l'information légale et administrative,
  version du 2 décembre 2026, sous Licence Ouverte.
- La date de mise à jour de chaque fiche est rappelée à la fin du document
  converti.

| Dossier | Identifiant | Fiches |
|---|---|---|
| Congés dans la fonction publique | N19978 | 24 |
| Retraite d'un agent public | N379 | 23 |
| Maladie ou accident du travail dans la fonction publique | N512 | 21 |
| Formation professionnelle dans la fonction publique | N186 | 20 |
| Carrière dans la fonction publique | N505 | 17 |
| Recrutement dans la fonction publique | N500 | 17 |
| Temps de travail dans la fonction publique | N20276 | 17 |
| Rémunération dans la fonction publique | N511 | 16 |
| Conditions de travail dans la fonction publique | N431 | 13 |
| Quitter la fonction publique | N515 | 12 |
| Mobilité dans la fonction publique | N31057 | 11 |
| Conflits du travail dans la fonction publique | N102 | 5 |
| Représentants du personnel dans la fonction publique | N503 | 4 |
| Rentes et capitaux versés en cas de décès d'un agent public | N32578 | 3 |
| Pension de réversion et pension d'orphelin au décès d'un fonctionnaire | N32575 | 2 |

`documents/` contient les fiches converties en Markdown, sans retouche
(3,9 millions de caractères). Elles ont été produites par
[`outils/service_public.py`](../../outils/service_public.py) :

```sh
python outils/service_public.py vosdroits-latest.zip \
  --dossiers N19978,N379,N512,N186,N505,N500,N20276,N511,N431,N515,N31057,N102,N503,N32578,N32575 \
  --sortie corpus/fonction-publique/documents
```

Les 37 fiches des dossiers N19978 et N431 sont identiques à celles de
`corpus/service-public/documents/`.

## Questions

| Fichier | Rôle |
|---|---|
| `questions/developpement.jsonl` | 158 questions (89 avec réponse, 69 sans), pour la mise au point |
| `questions/controle.jsonl` | 195 questions (113 avec réponse, 82 sans), mesurées une seule fois, sur une configuration figée |

Les deux jeux ont été écrits le 4 décembre 2026, au format du corpus fictif
(voir [`../README.md`](../README.md)). Les fiches ont été réparties en
quatre groupes :
- congés, droits syndicaux et discipline ;
- retraite, décès et départ ;
- santé, temps de travail et rémunération ;
- carrière, recrutement et formation.

Chaque groupe a eu son rédacteur. Les rédacteurs n'avaient accès qu'aux
fiches : ni au code, ni aux autres jeux de questions, ni aux résultats ou
aux erreurs des modèles.

Les jeux ont été écrits pendant que le détecteur de refus était corrigé et
que l'option de prudence (voir HISTORIQUE.md) était écrite. Ils ont été
versés avant toute mesure sur ce corpus et avant tout réglage de cette
option.

- **Questions avec réponse.** Elles portent sur 140 fiches, de 17 à 46
  par groupe. Elles se partagent à parts à peu près égales entre trois sortes :
  - faits directs ;
  - règles à appliquer à un cas (calcul, date limite, seuil) ;
  - questions fermées, avec autant de « oui » que de « non ».

  Elles précisent la fonction publique, le statut ou la date quand la
  réponse en dépend.
- **Questions sans réponse.** Elles frôlent toutes un fait présent : une
  autre fonction publique, un autre statut, une autre personne, une autre
  période. La moitié sont fermées ; les autres demandent un montant, une
  durée, un nombre ou un contact.

  Pour chacune, le rédacteur a vérifié par recherche dans le texte des
  205 fiches que la réponse n'y figure pas et ne se déduit pas d'une règle
  générale ou d'une liste fermée.

**Relecture.** Chaque groupe a été relu par un second lecteur, qui a refait
lui-même les recherches d'absence et les calculs.
- **62 questions corrigées** :
  - surtout des mots-clés trop sévères (« années » refusé quand on
    attendait « ans ») ;
  - ou trop permissifs : « pas » seul acceptait « Oui, vous n'avez pas
    besoin de… », un nombre court se retrouvait dans une réponse fausse ;
  - quelques questions précisées : la réponse dépendait du travail de nuit,
    de la région ou de l'affectation outre-mer.
- **7 questions retirées** : leur réponse se déduisait d'une règle générale
  ou d'une liste fermée.
- **2 questions changées** de « sans réponse » en « avec réponse ».

Les décomptes ci-dessus sont ceux d'après la relecture.

**Limites.**
- Pour une question fermée dont la réponse est « oui », les mots-clés
  n'acceptent souvent que « oui » : une réponse juste qui ne le dit pas est
  comptée fausse.
- Une dizaine de questions sans réponse restent limites : la réponse ne se
  tirerait que du silence des fiches, ou en combinant deux fiches. Les
  relecteurs les ont gardées en le signalant.
