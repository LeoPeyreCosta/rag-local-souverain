# Corpus élargi : 205 fiches pour les agents publics

205 fiches pratiques de service-public.gouv.fr sur la carrière, la
rémunération, la santé, le temps de travail et la retraite des agents
publics, avec six jeux de questions. Il est six fois plus gros que le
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
| `questions/controle-2.jsonl` | 195 questions (113 avec réponse, 82 sans), écrites après la mesure de `controle.jsonl` (voir plus bas), mesurées une seule fois, sur une configuration figée |
| `questions/controle-3.jsonl` | 197 questions (115 avec réponse, dont 57 à calcul ; 82 sans, dont 19 où le calcul est impossible), centrées sur les calculs et les dates (voir plus bas), mesurées une seule fois, sur une configuration figée |
| `questions/controle-4.jsonl` | 193 questions (113 avec réponse, dont 56 à calcul ; 80 sans, dont 20 où le calcul est impossible), écrites comme le troisième jeu (voir plus bas), mesurées une seule fois, sur une configuration figée |
| `questions/controle-5.jsonl` | 113 questions (76 avec réponse, dont 12 à calcul ; 37 sans, dont 4 où le calcul est impossible), pour mesurer un changement de la recherche (voir plus bas) ; versé avant ce changement, mesuré une seule fois avec chacune des deux versions |

Les deux premiers jeux ont été écrits le 4 décembre 2026, au format du corpus fictif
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

## Second jeu de contrôle

Une fois `controle.jsonl` mesuré, ses questions étaient vues : un réglage
fait ensuite pouvait leur être ajusté. `questions/controle-2.jsonl` a donc
été écrit le même jour, de la même façon : les quatre mêmes groupes de
fiches, un nouveau rédacteur et un nouveau relecteur par groupe, sans
accès au code, aux résultats ni aux erreurs des modèles. La consigne
reprenait ce que la première relecture avait appris :
- ne demander aucun fait déjà demandé dans les autres jeux du dépôt, que
  les rédacteurs ont lus pour cela ;
- ne jamais accepter « pas » seul comme mot-clé d'une réponse « non » ;
- vérifier qu'aucune autre fiche, d'une autre fonction publique ou de
  l'autre version d'une règle (2026 ou 2027), ne donne une autre réponse
  au cas posé.

Le jeu a été écrit pendant que le code qu'il mesure était mis au point sur
les jeux vus (voir HISTORIQUE.md), et versé avant lui. Les questions n'ont
pas été lues par celui qui règle le programme avant la mesure. Limite :
les comptes rendus des rédacteurs, lus pendant la mise au point, citaient
les sujets de quelques questions sans réponse.

**Relecture**, refaite comme pour le premier jeu (recherches d'absence et
calculs refaits par le relecteur) :
- **51 questions corrigées** : surtout des mots-clés trop sévères ou trop
  permissifs ; une dizaine de questions précisées, parce que le statut,
  l'employeur, le cadre d'emplois ou une exception changeait la réponse ;
- **7 questions remplacées** par une question du même type : 5 demandaient
  un fait déjà demandé dans un autre jeu, 2 avaient une réponse qui se
  déduisait d'une règle générale d'une autre fiche ;
- **5 questions retirées** : leur réponse se déduisait d'une liste fermée
  ou d'une règle générale ;
- **1 question changée** de « sans réponse » en « avec réponse ».

**Limites.**
- Quelques fiches se contredisent (le nombre de trimestres accordés par
  enfant, la date de départ d'une pension de réversion) ; les rédacteurs
  ont évité d'interroger ces points.
- Trois questions sans réponse restent limites, signalées par les
  relecteurs : la réponse ne se tirerait que du silence des fiches ou en
  combinant deux fiches.
- La relecture des réponses mesurées (voir HISTORIQUE.md) a trouvé des
  mots-clés trop indulgents pour trois questions (`fp-c2-012`, `021`,
  `187` : une réponse qui contient le bon mot dans une affirmation
  fausse) et trop sévères pour une (`fp-c2-156` : « les 2 premières
  années » n'est pas reconnu). Ils sont laissés tels quels, pour que la
  mesure reste reproductible ; les chiffres relus sont donnés à côté.

## Troisième jeu de contrôle

Après la mesure de `controle-2.jsonl`, les erreurs relues restantes étaient
surtout des calculs, des dates et des comparaisons à un seuil.
`questions/controle-3.jsonl` a été écrit le 4 et le 5 décembre 2026 pour
mesurer un contrôle de ces calculs : mêmes quatre groupes de fiches, un
nouveau rédacteur et un nouveau relecteur par groupe, sans accès au code,
aux résultats ni aux erreurs des modèles, et la même consigne que pour le
second jeu, avec une répartition imposée :
- par groupe, 14 questions « à calcul » sur 28 avec réponse, à parts à peu
  près égales : un petit calcul (proportion, pourcentage, durée cumulée),
  une date à calculer à partir d'une date précise, une comparaison à un
  seuil ou une ligne de barème, une conversion d'unités ;
- des nombres choisis pour qu'une seule réponse soit juste, quelle que soit
  la convention de calcul (un mois de 30 jours ou non, un délai compté du
  jour même ou du lendemain) ;
- des mots-clés qui portent sur le résultat, jamais sur un nombre de la
  question ou de la règle, qu'une réponse fausse recopierait aussi ;
- 5 questions sans réponse « calcul impossible » par groupe : la fiche donne
  la forme de la règle, mais pas une donnée indispensable (un taux, un
  montant, un barème), et aucune autre fiche ne la donne.

Le jeu a été versé dans le dépôt (`267af6f`) avant le code qu'il mesure.
Celui qui règle le programme n'a pas lu les questions avant la mesure ; les
comptes rendus des rédacteurs et des relecteurs ne donnaient que des
décomptes et des identifiants. Le premier rédacteur du groupe « congés »
s'est arrêté avant d'écrire ; le groupe a été écrit par un second
rédacteur.

**Relecture**, refaite comme pour les deux premiers jeux (recherches
d'absence et calculs refaits deux fois par le relecteur) :
- **38 questions corrigées** : surtout des mots-clés trop sévères ou trop
  permissifs (dont des réponses « non » où la phrase de la fiche contient
  elle-même « non ») ; 4 questions dont le résultat dépendait de la façon
  de compter un délai ont été reprises, et 6 précisées (statut, condition
  ou cas que la question ne disait pas) ;
- **16 questions remplacées** par une question de la même sorte : 14
  demandaient un fait déjà demandé dans un autre jeu, 1 reposait sur une
  prémisse fausse, 1 avait une réponse dans une fiche que le rédacteur
  n'avait pas trouvée ;
- **3 questions retirées** : leur réponse se déduisait d'une règle
  générale ;
- **3 questions changées** de « sans réponse » en « avec réponse ».

Les décomptes ci-dessus sont ceux d'après la relecture. Le groupe
« congés » a été le plus corrigé (27 questions touchées sur 50, contre 6,
14 et 13 dans les autres).

**Limites.**
- Une question sans réponse reste limite, signalée par son relecteur : la
  fiche donne une liste sans dire qu'elle est complète.
- Les questions à calcul sont plus difficiles que celles des deux premiers
  jeux : les chiffres des trois jeux ne se comparent pas directement.

## Quatrième jeu de contrôle

`questions/controle-4.jsonl` a été écrit et relu du 6 au 10 décembre 2026 pour
mesurer un contrôle plus strict des valeurs calculées par le modèle. Il suit
la même consigne que le troisième jeu : mêmes quatre groupes de fiches, la
même répartition (par groupe, 14 questions « à calcul » sur 28 avec réponse,
et 5 questions sans réponse « calcul impossible » sur 22), un nouveau
rédacteur et un nouveau relecteur par groupe, sans accès au code, aux
résultats, aux erreurs des modèles ni aux dossiers de rédaction des jeux
précédents. Les rédacteurs devaient lire les questions des jeux existants,
troisième jeu compris, pour ne pas interroger les mêmes faits.

Le jeu a été versé dans le dépôt avant le code qu'il mesure. Celui qui
règle le programme n'a pas lu les questions avant la mesure ; les comptes
rendus des rédacteurs et des relecteurs ne donnaient que des décomptes et
des identifiants. Trois rédacteurs et un relecteur ont été interrompus par
une coupure de l'outil, puis ont repris leur travail là où il s'était
arrêté.

**Relecture**, faite comme pour les jeux précédents (recherches d'absence et
calculs refaits deux fois par le relecteur ; les 56 calculs ont été
trouvés justes) :
- **39 questions corrigées** : surtout des mots-clés trop sévères (25) ou
  trop permissifs (5) ; 5 questions précisées (une condition, un statut ou
  une situation que la question ne disait pas), 2 preuves complétées, et 2
  questions dont le résultat dépendait de la façon de compter un délai
  (l'une reprise, l'autre dont les mots-clés acceptent les deux décomptes) ;
- **6 questions remplacées** par une question de la même sorte : 5
  demandaient un fait déjà demandé dans un autre jeu, 1 question sans
  réponse avait une réponse qui se déduisait des fiches ;
- **7 questions retirées** : leur réponse se déduisait d'une règle générale
  ou d'une liste présentée comme complète, ou figurait en partie dans une
  autre fiche ;
- **1 question changée** de « sans réponse » en « avec réponse ».

Les décomptes ci-dessus sont ceux d'après la relecture.

**Limites.**
- Le groupe le plus relu a perdu 5 questions sans réponse sur 22 : ces
  questions sont les plus difficiles à écrire sur des fiches déjà très
  interrogées, et le jeu en compte moins que les précédents (80 au lieu
  de 82).
- Comme pour le troisième jeu, les chiffres ne se comparent pas
  directement à ceux des deux premiers jeux.

## Cinquième jeu de contrôle

`questions/controle-5.jsonl` a été écrit et relu le 15 décembre 2026 pour
mesurer un changement de la recherche (titres et mots des passages) :
113 questions, 76 avec réponse et 37 sans, sur les mêmes 205 fiches. Deux
groupes de fiches au lieu de quatre, un rédacteur et un relecteur par
groupe, sans accès au code, aux résultats, aux erreurs des modèles ni aux
dossiers de rédaction des jeux précédents. Contrairement aux troisième et
quatrième jeux, il revient à une répartition ordinaire : 12 questions « à
calcul » sur 76 avec réponse, le reste en faits directs et en questions
fermées (à peu près autant de « oui » que de « non »), et 4 questions « calcul
impossible » sur 37 sans réponse.

Le jeu a été versé dans le dépôt avant le code qu'il mesure. Celui qui
règle le programme n'a pas lu les questions avant la mesure ; les comptes
rendus des rédacteurs et des relecteurs ne donnaient que des décomptes et
des identifiants.

**Relecture**, faite comme pour les jeux précédents (recherches d'absence
et calculs refaits ; les calculs ont été trouvés justes) :
- **31 questions corrigées ou transformées** : surtout des mots-clés trop
  sévères (27), et un résultat qui dépendait de la façon de compter les
  jours ;
- **21 questions remplacées** : presque toutes demandaient un fait déjà
  demandé dans un autre jeu ;
- **7 questions retirées** : 4 doublons, 2 dont la réponse se trouvait dans
  une fiche ou s'en déduisait, 1 ambiguë.

**Limites.**
- Le jeu est plus petit que les quatre précédents (113 questions au lieu de
  193 à 197) : une réponse y vaut plus d'un point, et un écart de deux ou
  trois réponses ne dit rien.
- Après 938 questions sur les mêmes fiches, les faits encore libres se font
  rares : les questions portent sur des détails que les premiers jeux
  avaient laissés de côté.
- Il contient moins de calculs que les troisième et quatrième jeux : ses
  chiffres ne se comparent pas directement aux leurs. L'ancienne version
  du programme est donc mesurée sur le même jeu.
