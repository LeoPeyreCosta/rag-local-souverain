# Historique des mesures

Les résultats de la **version actuelle** sont dans le
[README](README.md#résultats). Ce fichier garde,
du plus récent au plus ancien, les mesures des versions précédentes et des
essais qui n'ont pas été retenus. Chaque chiffre vaut pour la version de
l'époque : le modèle de langue, la consigne et les jeux de questions ont
changé depuis.

| Date | Changement | Décision |
|---|---|---|
| 15 décembre 2026 | [Recherche combinée, juge avec seuil, cinquième jeu de contrôle](#15-décembre-2026--recherche-combinée-juge-avec-seuil-cinquième-jeu-de-contrôle) | recherche combinée et seuil du juge à 0,7 retenus |
| 6 au 10 décembre 2026 | [Contrôle strict des valeurs calculées, quatrième jeu de contrôle](#6-au-10-décembre-2026--contrôle-strict-des-valeurs-calculées-quatrième-jeu-de-contrôle) | « signaler » retenu par défaut ; « écarter » en option |
| 6 décembre 2026 (soir) | [Relecture indépendante des chiffres publiés](#6-décembre-2026-soir--relecture-indépendante-des-chiffres-publiés) | temps par question corrigé, règle des jeux neufs précisée |
| 4 au 6 décembre 2026 | [Contrôle des valeurs, comparaisons données au juge, troisième jeu de contrôle](#4-au-6-décembre-2026--contrôle-des-valeurs-comparaisons-données-au-juge-troisième-jeu-de-contrôle) | contrôle des valeurs retenu ; comparaisons au juge non retenues |
| 4 décembre 2026 | [Phrase d'un autre cas, réponse redemandée, second jeu de contrôle](#4-décembre-2026-fin--phrase-dun-autre-cas-réponse-redemandée-second-jeu-de-contrôle) | garde-fou « autre cas » retenu ; réponse redemandée non retenue |
| 4 décembre 2026 | [ministral-3 8B, détecteur de refus strict, corpus élargi, prudence](#4-décembre-2026-suite--ministral-3-8b-détecteur-de-refus-strict-corpus-élargi-prudence) | ministral-3 8B et prudence « couverture » par défaut |
| 4 décembre 2026 | [Consigne renforcée, et départage de mistral-nemo et ministral-3 8B sur 106 questions neuves](#4-décembre-2026--consigne-renforcée-et-départage-sur-106-questions-neuves) | mistral-nemo reste par défaut ; consigne renforcée disponible |
| 3 décembre 2026 | [ministral-3 8B à la place de mistral-nemo](#3-décembre-2026--ministral-3-8b-à-la-place-de-mistral-nemo) | non retenu |
| 2 décembre 2026 | [Recherche hybride et taille des passages](#2-décembre-2026--recherche-hybride-et-taille-des-passages) | non retenus |
| 2 décembre 2026 | [Citation avant la réponse](#2-décembre-2026--citation-avant-la-réponse) | non retenu, disponible pour la mesure |
| 2 décembre 2026 | [Contexte élargi autour des passages](#2-décembre-2026--contexte-élargi-autour-des-passages) | non retenu, disponible en option |
| 2 décembre 2026 | [Fil des titres en tête des passages](#2-décembre-2026--fil-des-titres-en-tête-des-passages) | non retenu, disponible en option |
| 2 décembre 2026 | [mistral-nemo 12B à la place de mistral 7B, nouvelle consigne](#2-décembre-2026--mistral-nemo-12b-à-la-place-de-mistral-7b) | retenu |
| 28 novembre 2026 | [Contrôle des mots de la question](#28-novembre-2026--contrôle-des-mots-de-la-question) | non retenu, disponible en option |
| 26 novembre 2026 | [Vérification par citation, mise au point](#26-novembre-2026--vérification-par-citation) | retenu |
| 26 novembre 2026 | [bge-m3 à la place de nomic-embed-text ; réponses de mistral 7B](#26-novembre-2026--bge-m3-à-la-place-de-nomic-embed-text) | retenu |

## 15 décembre 2026 : recherche combinée, juge avec seuil, cinquième jeu de contrôle

Deux faiblesses visées, celles que les mesures précédentes montraient le
mieux. La recherche : sur les 205 fiches, le passage qui contient la réponse
n'était parmi les 4 transmis au modèle que pour deux questions sur trois
(76 sur 113 sur fp-c4). Et le juge de la prudence, qui accepte des réponses
dont il n'est pas sûr.

**Recherche combinée** (`--recherche combinee`, `RAG_RECHERCHE`). Deux
changements, sans appel au modèle de langue en plus :
- le vecteur d'un passage est calculé sur le passage **précédé du fil de ses
  titres** (« Décès d'un proche › Fonction publique hospitalière »). Le
  modèle de langue, lui, lit toujours le passage seul ;
- le score des **mots** communs avec la question (BM25, titres compris,
  ramené entre 0 et 1) s'ajoute à la similarité, avec un poids de 0,15.

**Ces deux idées avaient été écartées le 2 décembre.** Elles étaient alors
mesurées sur 22 à 34 questions et 37 fiches : le fil des titres était aussi
donné à lire au modèle, et les deux classements étaient fusionnés par les
rangs, ce qui donne autant de poids à un bon qu'à un mauvais score. Sur 205
fiches, où des dizaines de passages se ressemblent d'une fiche à l'autre,
et avec des questions dix fois plus nombreuses, la conclusion s'inverse.
Leçon : un essai écarté sur quelques dizaines de questions n'est pas une
idée réfutée.

Recherche seule, bon passage parmi les 4 premiers, jeux déjà vus. Le poids
et la forme ont été réglés sur fp-dev, fp-c et fp-c2, puis vérifiés sur
fp-c3 et fp-c4 :

| Recherche | Réglage (fp-dev, fp-c, fp-c2) | Vérification (fp-c3, fp-c4) |
|---|---|---|
| Par le sens, passage seul (version précédente) | 74,6 % | 66,2 % |
| **Combinée, titres compris** | **87,9 %** | **85,1 %** |

**Juge avec seuil** (`--seuil-juge`, `RAG_SEUIL_JUGE`). Le juge répond
« oui » ou « non » ; il tient pourtant ce « oui » pour plus ou moins
probable. Ollama donne la probabilité de chaque mot écrit : on lit celle du
« oui » face au « non », dans le même échange, sans coût de plus, et la
réponse n'est affichée qu'à partir d'un seuil. Réglage sur les 14 jeux déjà
vus hors fp-dev, avec la recherche combinée. Comptage automatique, réponses
justes / erreurs (fausses et inventées) :

| Configuration | 10 petits jeux (219 questions avec réponse, 91 sans) | fp-c et fp-c2 (226, 164) | fp-c3 et fp-c4, calculs (228, 162) | Ensemble (673, 417) |
|---|---|---|---|---|
| Version précédente | 151 / 5 | 87 / 12 | 73 / 25 | 311 / 42 |
| Recherche combinée, juge sans seuil | 153 / 6 | 125 / 18 | 98 / 32 | 376 / 56 |
| … seuil 0,6 | 151 / 5 | 123 / 16 | 91 / 26 | 365 / 47 |
| **… seuil 0,7 (retenu)** | **145 / 5** | **116 / 9** | **87 / 21** | **348 / 35** |
| … seuil 0,8 | 131 / 5 | 108 / 6 | 78 / 19 | 317 / 30 |
| … seuil 0,9 | 108 / 3 | 88 / 4 | 61 / 13 | 257 / 20 |

La meilleure recherche, seule, donne plus de réponses justes **et** plus
d'erreurs : le modèle répond plus souvent. Le seuil rend une partie du gain
pour repasser sous le nombre d'erreurs d'avant. Réglé d'abord sur fp-c et
fp-c2 seulement, il valait 0,8 ; sur les autres jeux, ce seuil écarte 23
réponses justes pour 2 erreurs de moins que 0,7, et sur les petits corpus il
n'en retire aucune. `RAG_SEUIL_JUGE=0.8` reste possible pour qui préfère se
taire plus souvent.

**Mesure sur un jeu neuf** `fp-c5` (113 questions sur les 205 fiches, 76
avec réponse et 37 sans ; voir
[`corpus/fonction-publique/README.md`](corpus/fonction-publique/README.md#cinquième-jeu-de-contrôle)).
Jeu versé au commit `c09b903`, code gelé au commit suivant, `f226899`.
Chaque version a été mesurée une seule fois, sur les mêmes questions.
Comptage automatique :

| Configuration | Bon passage en tête | Parmi les 4 transmis | Réponses justes | Refus à tort | Réponses fausses | Réponses inventées | Temps par question |
|---|---|---|---|---|---|---|---|
| Version précédente (code de `c09b903`) | 41/76 | 58/76 | 37/76 | 39 | 0 | 1/37 | 2,0 s |
| **Recherche combinée, seuil 0,7** (`f226899`) | **54/76** | **71/76** | **47/76** | **29** | **0** | **0/37** | 2,3 s |

Question par question, la nouvelle version gagne 16 réponses justes et en
perd 6.

Relecture des réponses affichées, fiche à l'appui, les deux versions mêlées
et sans dire laquelle avait écrit quoi :

| Configuration | Affichées | Correctes | Fausses | Inventées | Discutables |
|---|---|---|---|---|---|
| Version précédente | 38 | 34 | 0 | 1 | 3 |
| **Version actuelle** | **47** | **45** | **0** | **0** | **2** |

La réponse inventée de la version précédente déduit de « n'est soumis à
aucune cotisation » que le forfait télétravail n'est pas imposable, ce que
la fiche ne dit pas. Les deux discutables de la version actuelle répondent
juste à la question, puis ajoutent un détail faux ou trop large : une date
limite donnée au 11 mars au lieu du 12, une règle étendue à « toute demande ».

**Ce que le seuil change ici : presque rien.** Sur fp-c5, sans seuil, le
juge aurait laissé passer une réponse juste de plus et aucune erreur. Le
gain vient de la recherche. Le seuil sert sur les jeux où le juge se
trompe, ceux de calculs surtout.

**Ce que ce résultat ne dit pas.** Aucune erreur sur 47 réponses n'est pas
une garantie : avec si peu de réponses, le vrai taux d'erreur peut encore
aller jusqu'à 6 % environ. Et le jeu compte peu de calculs (12 questions) :
sur fp-c3 et fp-c4, déjà vus, la même version laisse passer 21 erreurs.

**Décision** : recherche combinée et seuil à 0,7 par défaut. Reproduire la
version précédente : `RAG_RECHERCHE=sens RAG_SEUIL_JUGE=0.5`, après
`rag-local indexer`.

**Essayé sur les jeux vus et écarté** :
- **Le fil des titres donné aussi à lire au modèle** : sur fp-c, 68 réponses
  justes au lieu de 65, mais 14 erreurs au lieu de 11.
- **La phrase d'appui désignée par son numéro**, au lieu d'être recopiée :
  11 réponses justes de plus, 7 erreurs de plus. Recopier la phrase est une
  épreuve en soi : une réponse mal fondée trouve moins souvent une phrase à
  recopier.
- **Deux juges de plus** (l'un compare l'objet de la question et celui de la
  réponse, l'autre relit tous les extraits) : 109 réponses justes et 2
  erreurs, ou 117 et 6, sur les mêmes questions, mais deux échanges de plus
  par réponse, et un réglage qui ne repose que sur 18 erreurs.
- **Un reclassement des passages par le modèle de langue** : ministral
  choisit 4 des 10 premiers passages. Le bon passage est transmis 91,7 % et 91,2 % du temps au
  lieu de 87,9 % et 85,1 %, pour 0,9 s de plus par question.
- **Six passages au lieu de quatre** : le bon passage est transmis plus
  souvent (91,7 % au lieu de 87,9 % sur fp-dev, fp-c et fp-c2), mais le modèle
  répond moins bien : 105 réponses justes et 8 erreurs sur fp-c et fp-c2, au
  lieu de 108 et 6.
- **Des règles sans modèle** : écarter une réponse sans valeur à une question
  qui en demande une (1 erreur retirée sur 18), écarter une réponse quand un
  sigle de la question manque à la partie citée (1 erreur), écarter un
  « Non » à une question ouverte (6 erreurs, mais 22 réponses justes :
  « Non, vous devez… » commence souvent une bonne réponse).

## 6 au 10 décembre 2026 : contrôle strict des valeurs calculées, quatrième jeu de contrôle

Le contrôle des valeurs écarte une réponse dont une date ou une valeur
chiffrée ne se retrouve ni dans les documents ni en refaisant le calcul.
Mais un calcul que le code sait refaire peut partir de la mauvaise règle
ou des mauvais nombres : sur fp-c3, déjà vu, écarter toute valeur calculée
par le modèle retirait 6 des 9 erreurs relues de la passe, et 6 réponses
correctes (voir la section du 4 au 6 décembre). À mesurer sur un jeu neuf.

**Contrôle strict** (`--valeurs-calculees`, `RAG_VALEURS_CALCULEES`, sans
modèle). Une date ou une valeur chiffrée de la réponse qui ne figure ni
dans la question ni dans les documents lus a été calculée par le modèle,
que le code sache ou non refaire le calcul ; une conversion exacte (2 ans,
24 mois) n'en est pas une. Trois modes :
- `accepter` (le fonctionnement d'avant) : la réponse est donnée si le
  code retrouve le calcul ;
- `signaler` : la réponse est donnée avec un avertissement, sur la page et
  en ligne de commande : « la réponse donne une valeur calculée par le
  modèle (…) : les documents ne la donnent pas telle quelle. Refaites le
  calcul à partir de la phrase citée avant de vous en servir. » ;
- `ecarter` : la réponse devient le refus, avec la raison et les passages
  lus.
Une valeur que le code ne retrouve pas est écartée dans les trois modes.

**Quatrième jeu de contrôle** `fp-c4`
([`corpus/fonction-publique/README.md`](corpus/fonction-publique/README.md#quatrième-jeu-de-contrôle)) :
193 questions (113 avec réponse, dont 56 à calcul ; 80 sans, dont 20 où
le calcul est impossible), écrites et relues comme fp-c3 par de nouveaux
rédacteurs et relecteurs, versées dans le dépôt (`08e6f07`) avant le
commit du code (`4a2718b`), mesurées une fois le 10 décembre.

**Une passe pour les trois modes.** Le mode `signaler` n'écarte rien de
plus que `accepter` et consulte le juge de la même façon : sa passe donne
exactement les réponses du mode `accepter`, défaut d'alors, et marque celles qui
contiennent une valeur calculée. Le mode `ecarter` aurait écarté ces
dernières, et seulement elles. Les trois modes se lisent donc sur les mêmes
réponses et la même relecture, sans l'écart d'une passe à l'autre. La
relecture à la main (fiche à l'appui, calculs et dates refaits) a été faite
par un relecteur qui ne savait pas quelles réponses étaient marquées.

Comptage automatique :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 66/113 | 11 | 36 | 41/80 | 39 | 75 | 1,7 s |
| prudence « couverture », valeurs `accepter` ou `signaler` | 41/113 | 64 | 8 | 73/80 | 7 | 15 | 2,4 s |
| la même passe, valeurs `ecarter` | 36/113 | 72 | 5 | 75/80 | 5 | 10 | – |

Relues une à une :

| Mode | Réponses affichées | Correctes | Fausses | Inventées | Discutables | Erreurs |
|---|---|---|---|---|---|---|
| `accepter` (défaut d'alors) | 56 | 38 | 8 | 5 | 5 | 13 |
| `signaler` (défaut retenu) : les mêmes, dont marquées | 56, dont 10 | 38, dont 5 | 8, dont 3 | 5, dont 1 | 5, dont 1 | 13, dont 4 |
| `ecarter` | 46 | 33 | 5 | 4 | 4 | 9 |

Ce qu'on a appris :
- **Le contrôle strict retire des erreurs, mais au moins autant de
  réponses correctes.** Des 10 réponses marquées, 4 sont des erreurs (une indemnité
  de départ comptée sur 24 années au lieu de 19, une durée d'assurance lue
  dans le tableau d'une autre catégorie, un délai de 30 jours appliqué au
  lieu de 2 mois, le plafond d'un autre corps appliqué à un adjoint
  administratif), 1 est discutable, et 5 sont correctes (un pourcentage
  d'un traitement, deux dates, une retenue de 75 %, et un plafond donné
  sans inventer le montant demandé).
- **Sur le jeu vu, il retirait 6 erreurs sur 9 ; sur le jeu neuf, 4 sur
  13.** Il ne voit pas un calcul faux qui recopie une valeur des documents
  ou de la question : « 4 semaines (soit 20 jours) » au lieu de 16 jours
  pour un agent à 4 jours par semaine, la date de la question au lieu du
  premier jour du mois suivant, « 5 représentants » au lieu de 3 (un
  nombre sans unité), un « non » tiré d'une comparaison à un seuil mal
  faite. 4 des 7 réponses fausses à calcul sont de cette sorte.
- **Les calculs restent le point faible** : aux 56 questions à calcul, la
  version par défaut affiche 16 réponses, dont 7 fausses et 2 discutables ;
  aux 137 autres, 40 réponses, dont 6 erreurs (1 fausse, 5 inventées) et
  3 discutables.
- **La version par défaut, sur ce jeu neuf** : 13 erreurs relues sur 56
  réponses affichées (9 sur 42 sur fp-c3), et 41 réponses justes sur 113.
  Sur quatre jeux neufs écrits de la même façon, les erreurs relues sont
  de 5, 10, 9 et 13 : un jeu de 200 questions ne suffit pas à lire un
  écart de quelques erreurs.
- Le comptage automatique compte justes 5 réponses discutables, et
  erronées 2 réponses correctes, dont une qui donne le plafond d'une
  indemnité sans inventer le montant demandé.
- Le temps par question (2,4 s en moyenne, 4,2 s pour neuf questions sur
  dix) est plus long que sur fp-c3 (1,9 s) : le contrôle strict n'appelle
  pas le modèle, l'écart vient du jeu et de la passe.

Décision, prise après la mesure : **`signaler` devient le défaut**
(`RAG_VALEURS_CALCULEES`), `ecarter` et `accepter` restent en option.
C'est un compromis entre erreurs et couverture : `ecarter` retire 4 erreurs
sur 13 et 5 réponses correctes sur 38 ; `signaler` garde toutes les
réponses mais en marque 10, dont la moitié sont fausses, inventées ou
discutables, et dit à l'agent de refaire le calcul. Le choix s'est fait sur
ce jeu, qui est désormais vu : il ne peut plus servir à le juger.

Reproduire : `rag-local evaluer --embeddings bge-m3 --documents-evaluation
corpus/fonction-publique/documents --questions
corpus/fonction-publique/questions/controle-4.jsonl --prudence couverture
--valeurs-calculees signaler --details` ; les réponses marquées sont
listées dans le détail (« valeurs calculées (…) »). Avec `--prudence non`
pour la première ligne.

## 6 décembre 2026 (soir) : relecture indépendante des chiffres publiés

Deux relecteurs sans contexte, qui ne connaissaient ni les conclusions ni
les corrections attendues, ont comparé chaque chiffre du README à ses
sources : fichiers de mesure, relectures à la main, historique git. Les
tableaux de résultats et les relectures concordent cellule par cellule.
Corrigé :

- **Le temps par question était surestimé d'environ 50 % avec la
  prudence.** La colonne additionnait trois moyennes calculées sur des
  nombres de questions différents : la réponse sur toutes les questions, la
  phrase d'appui sur les réponses vérifiées, le juge sur les réponses
  jugées. Les journaux de mesure, question par question, donnent 1,4 à
  1,5 s sans prudence et 1,9 à 2,0 s avec, au lieu de 1,5 à 1,7 s et 2,8 à
  3,1 s. Les tableaux de ce fichier et du README sont corrigés, et
  `rag-local evaluer` affiche désormais la durée totale moyenne par
  question.
- **« Versé avant le changement qu'il mesure »** : chaque jeu a bien été
  versé avant le commit du changement, et ses rédacteurs ne voyaient ni le
  code ni les résultats ; mais le changement était souvent mis au point en
  même temps sur les jeux vus. La prudence a tourné sur les jeux vus vingt
  minutes avant le commit de fp-c ; le garde-fou « autre cas » et le
  contrôle des valeurs existaient au banc d'essai avant fp-c2 et fp-c3. La
  règle du README est réécrite dans ces termes.
- **Les reformulations d'une passe à l'autre** : 51 réponses sur 197 entre
  deux passes de fp-c3, mais 7 entre deux autres. Le README en tirait « une
  réponse sur quatre » en général.
- Plus petits : aux 19 questions de fp-c3 où une donnée manque, la version
  précédente n'avait rien inventé (une réponse que les mots-clés comptent
  inventée est relue fausse) ; le total de 11 erreurs de la réponse
  redemandée comprend 2 erreurs disparues d'une passe à l'autre ;
  « l'outil répond à une question sur quatre » devient « répond juste » ;
  la recherche en Python pur prend 0,5 s sur 10 638 passages, désormais
  dit ; l'exemple du README a été reposé à la version actuelle (mêmes
  réponses), sans ses durées, qui ne venaient d'aucune mesure conservée ;
  l'audit d'accessibilité date du 27 novembre et n'a pas été repassé depuis
  le changement de la page du 4 décembre.
- La section suivante est datée du 4 au 6 décembre : les comparaisons
  données au juge et le contrôle des valeurs ont été essayés au banc dès le
  4.

Restent vérifiables seulement ici, faute de fichiers de mesure conservés :
les chiffres des mesures du 26 novembre au 2 décembre. Deux durées
anciennes du README (0,01 s contre 0,2 s), sans source, en sont retirées.

## 4 au 6 décembre 2026 : contrôle des valeurs, comparaisons données au juge, troisième jeu de contrôle

Sur fp-c2, 7 des 10 erreurs relues étaient des calculs, des dates ou des
comparaisons : 60 ans moins le tiers de 18 ans donnés « 52 ans », un délai
de 8 semaines traduit en une date qui ne vaut que pour une naissance le 30
novembre, 5 mois d'ancienneté comptés « supérieurs à 6 mois ». Le juge,
le même modèle que celui qui répond, refait mal ces calculs. L'idée : les
refaire par le code, sans modèle.

**Troisième jeu de contrôle** `fp-c3`
([`corpus/fonction-publique/README.md`](corpus/fonction-publique/README.md#troisième-jeu-de-contrôle)) :
197 questions (115 avec réponse, 82 sans) sur les mêmes 205 fiches,
écrites et relues comme les deux premiers, avec une part imposée de
calculs : 57 questions demandent un calcul, une date à calculer ou une
comparaison à un seuil, et 19 questions sans réponse un calcul dont une
donnée manque aux fiches. Versé dans le dépôt (`267af6f`) avant le code
qu'il mesure.

**Contrôle des valeurs** (`rag_local/calculs.py`, sans modèle). Une date
ou une valeur chiffrée suivie d'une unité (« 52 ans », « 26 janvier
2027 », « 75 % ») qui ne figure ni dans la question ni dans les documents
lus (la fiche citée et les passages transmis) a été calculée par le
modèle. Le code essaie de la retrouver à partir des nombres et des dates
de la question et de la phrase citée : une ou deux opérations (avec les
fractions, les pourcentages, « la moitié », « le tiers »), une date plus
ou moins une durée, le premier jour du mois suivant, le début ou la fin
d'un mois, à un jour près (« avant le », « au plus tard le »). Un mois sans
jour (« mars 2024 ») ne se décale que de mois ou d'années entiers. S'il
n'y arrive pas, la réponse est écartée (« valeur non retrouvée ») et la
page dit quelle valeur. Le contrôle passe après le garde-fou « autre cas »
et avant le juge, dans les prudences « appui » et « couverture ».

**Mise au point sur les jeux vus**, au banc d'essai (réponses recueillies
une fois, puis contrôles rejoués), sur les réponses que la prudence
publiée accepte (vus, fp-dev, fp-c et fp-c2) :

| Variante | Réponses justes acceptées | Erreurs acceptées |
|---|---|---|
| prudence publiée (juge v4) | 283 | 34 |
| **+ contrôle des valeurs** | **283** | **30** |
| juge v5 : v4 et les comparaisons faites par le code, après le contrôle des valeurs | 284 | 28 |

Étiquettes : la relecture quand elle existe (fp-c2, réponses relues
fausses des jeux vus), sinon les mots-clés.

- Le contrôle des valeurs écarte 4 erreurs (un âge, deux dates, un nombre
  d'heures) et aucune réponse juste. Il ne voit pas les erreurs de
  comparaison.
- **Les comparaisons données au juge** (juge v5) : le code compare chaque
  quantité de la question à chaque quantité de la phrase citée, dans la
  même dimension et le même ordre de grandeur (« 5 mois < 6 mois »,
  « 4 mois < 300 jours »), et les donne au juge, avec une règle : une
  réponse qui les contredit est « non ». Seules les réponses qui ont des
  comparaisons sont rejugées (76). Résultat : 4 erreurs retirées, mais 2
  ajoutées ; 2 réponses justes perdues, 3 gagnées. Le juge accepte encore
  une note de 4 sur 20 traitée comme au-dessus d'un seuil de 5, avec
  « 4 sur 20 < 5 sur 20 » sous les yeux. Des écarts dans les deux sens, à
  la taille du bruit du juge : non retenu.

Configuration figée : prudence publiée et contrôle des valeurs (commit
`8860a7b`).

**Mesure unique sur le jeu neuf fp-c3**, une passe par configuration. La
version précédente a été mesurée avec son propre code (celui de
`82b9e80`), dans une copie de travail au commit du jeu :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 67/115 | 13 | 35 | 56/82 | 26 | 61 | 1,5 s |
| prudence publiée (`82b9e80`) | 29/115 | 79 | 7 | 78/82 | 4 | 11 | 2,0 s |
| **+ contrôle des valeurs (`8860a7b`)** | **32/115** | 75 | **8** | **80/82** | **2** | **10** | 1,9 s |

**Relues une à une**, fiche à l'appui (calculs et dates refaits) :

| Configuration | Réponses affichées | Correctes | Fausses | Inventées | Discutables | Erreurs |
|---|---|---|---|---|---|---|
| prudence publiée | 40 | 28 | 6 | 3 | 3 | 9 |
| la même passe, avec le contrôle des valeurs appliqué à ses réponses | 39 | 28 | 5 | 3 | 3 | 8 |
| **+ contrôle des valeurs, sa propre passe** | **42** | **29** | **7** | **2** | **4** | **9** |

Par sorte de question, sans prudence (comptage automatique) : 24 réponses
justes et 26 fausses sur les 57 questions à calcul, 43 justes et 9
fausses sur les 58 autres questions avec réponse ; 5 réponses inventées
sur les 19 questions où le calcul est impossible, 21 sur les 63 autres.

**Ce qu'on a appris.**

- **Le contrôle des valeurs n'écarte que des erreurs**, sur les jeux vus
  (4 sur 4) comme sur le jeu neuf : dans sa passe, 4 réponses écartées,
  relues toutes fausses ou inventées (une retenue pour 5 jours de grève
  comptée sur 3 ; 593 euros convertis en 40 heures au lieu de 49 ; une
  date limite au 24 février au lieu du 16 février 2027 ; une durée de
  travail donnée à une question sans réponse). Sur les réponses de la
  passe publiée, il en retire 1 sur 9.
- **Mais il ne voit pas la plupart des calculs faux.** Les 6 réponses
  fausses à des questions à calcul qui restent (« 1er avril 2028 » pour
  le début du 19e mois après une entrée le 1er septembre 2026, au lieu du
  1er mars ; 7 × 1,25 % donnés « 7,5 % » ; 60 % de 15 jours donnés
  « 4 jours » ; 22 semaines et 32 jours donnés « 156 jours » au lieu de
  186 ; un apprenti de 20 ans traité comme ayant plus de 21 ans) ont des
  valeurs qui se retrouvent à partir de la question et de la fiche : le
  code vérifie qu'un nombre peut s'obtenir, pas que c'est le bon
  raisonnement. Sur les 20 réponses affichées aux questions à calcul, 6
  sont fausses et 3 discutables ; sur les 22 autres, 3 erreurs.
- **D'une passe à l'autre, le modèle ne répond pas pareil** : 51 réponses
  sur 197 formulées autrement entre la passe publiée et la nouvelle
  (7 seulement entre la passe sans prudence et la nouvelle). Des
  réponses fausses écartées dans une passe sont affichées dans l'autre
  (4 jours d'absence au lieu de 9, 156 jours au lieu de 186). Les deux passes comptent 9 erreurs relues chacune : l'effet du
  contrôle (1 erreur sur les mêmes réponses) est plus petit que ce bruit.
  Pour chiffrer un contrôle sans modèle, l'appliquer aux réponses d'une
  même passe.
- **Une piste plus stricte, chiffrée après coup** sur ce jeu désormais
  vu : écarter toute réponse qui contient une valeur calculée (absente de
  la question et des documents), même quand le code la retrouve. Sur les
  réponses affichées de la passe publiée, elle retirerait 4 erreurs sur
  9, mais 5 réponses correctes sur 28 ; sur la nouvelle passe, 6 erreurs
  sur 9 et 3 discutables, mais 6 correctes sur 29. Environ une réponse
  calculée affichée sur deux est fausse. Afficher ces réponses avec un
  avertissement (« valeur calculée, à vérifier ») plutôt que les écarter
  est une autre option. À mesurer sur un jeu neuf.

Décision : **le contrôle des valeurs est retenu** (`RAG_PRUDENCE=non` s'en
passe) : il ne coûte aucun appel au modèle et n'a écarté, sur tous les
jeux, que des réponses fausses ou inventées. **Les comparaisons données au
juge ne sont pas retenues.** Les trois jeux de contrôle sont désormais
vus : le prochain changement demande un nouveau jeu neuf.

Reproduire : `rag-local evaluer --embeddings bge-m3 --documents-evaluation
corpus/fonction-publique/documents --questions
corpus/fonction-publique/questions/controle-3.jsonl`, avec `--prudence non`
pour la première ligne ; la deuxième demande le code de `82b9e80`. Le
modèle ne répond pas toujours pareil d'une passe à l'autre (voir plus
haut).

## 4 décembre 2026 (fin) : phrase d'un autre cas, réponse redemandée, second jeu de contrôle

Après la prudence, les erreurs relues restaient de trois sortes : la règle
d'un autre cas, les calculs et les dates, et des « oui » ou « non » donnés
à une question qui demandait un délai ou un montant. Les 12 jeux étant
vus, un second jeu de contrôle a d'abord été écrit.

**Second jeu de contrôle** `fp-c2`
([`corpus/fonction-publique/README.md`](corpus/fonction-publique/README.md#second-jeu-de-contrôle)) :
195 questions (113 avec réponse, 82 sans) sur les mêmes 205 fiches,
écrites et relues comme le premier, par de nouveaux rédacteurs qui ne
connaissaient ni le code ni les erreurs des modèles. Versé dans le dépôt
(`8c05c66`) avant le code qu'il mesure ; ses limites sont dites dans son
README.

**Mise au point sur les 663 questions vues** (les 10 anciens jeux, fp-dev
et fp-c : 421 avec réponse, 242 sans), au banc d'essai : les réponses sont
recueillies une fois, puis chaque garde-fou est rejoué sur ces mêmes
réponses, avec le juge v4. Deux comptages : par mots-clés, puis avec le
verdict de la relecture pour les réponses déjà relues (les réponses
nouvelles, celles des consignes d'essai, ne sont pas relues) :

| Variante | Mots-clés : justes (sur 421) | erreurs | dont inventées | Après relecture : justes | erreurs |
|---|---|---|---|---|---|
| prudence publiée (appui, silence, juge v4) | 244 | 20 | 8 | 237 | 27 |
| **+ phrase d'un autre cas** | **241** | **17** | **8** | **234** | **24** |
| + phrase d'un autre cas, réponse redemandée | 240 | 17 | 9 | 238 | 19 |
| + phrase d'un autre cas, « oui » ou « non » à une question ouverte écarté | 210 | 13 | 8 | 208 | 15 |
| + phrase d'un autre cas, consigne « question ouverte » pour toutes les questions | 231 | 29 | 15 | non relues | |
| + phrase d'un autre cas, consigne « calculs écrits » pour toutes les questions | 227 | 12 | 5 | non relues | |
| + la même, calculs refaits par le code | 227 | 12 | 5 | non relues | |

- **Phrase d'un autre cas** (sans modèle) : le programme compare la
  question aux titres de la partie de fiche d'où vient la phrase citée. La
  réponse est écartée si la question nomme une seule fonction publique
  (État, territoriale, hospitalière) et la partie une autre ; si la
  question nomme un seul statut (fonctionnaire, contractuel) et la partie
  l'autre ; ou si la fiche ne s'applique qu'à partir du 1er janvier d'une
  année que la question n'atteint pas. La page dit alors pourquoi (« la
  phrase vient d'une partie sur la fonction publique hospitalière, la
  question porte sur la fonction publique de l'État »). Le juge v4 lisait
  déjà ces titres, mais laissait passer une partie de ces cas. Le prix :
  quand la même règle est écrite dans plusieurs parties et que le modèle
  cite la mauvaise, une réponse juste est écartée.
- **Réponse redemandée** : à une question ouverte (« combien », « quand »,
  « quel »…), une réponse qui commence par « oui » ou « non » annonce
  souvent une erreur. Le programme redemandait alors la réponse, avec une
  phrase de consigne en plus : ne commencer ni par « oui » ni par « non »,
  écrire les calculs en entier. Une question est dite ouverte si un mot
  interrogatif y vient avant toute inversion (« puis-je »), dans sa
  dernière phrase.
- **Écarter** ces réponses au lieu de les redemander retire des erreurs,
  mais beaucoup plus de réponses justes : non retenu.
- **La consigne « question ouverte » pour toutes les questions** ajoute des
  erreurs, et des réponses inventées : la consigne pousse le modèle à
  répondre plutôt qu'à se taire. Non retenu.
- **La consigne « calculs écrits »** (« Si tu fais un calcul, écris-le en
  entier, avec ses nombres et son résultat ») retire 5 erreurs, mais 14
  réponses justes. Refaire par le code les calculs écrits
  (« 30 × 3 € = 90 € ») n'écarte aucune réponse de plus. Faire extraire
  les calculs par le modèle, dans un échange à part, pour les refaire :
  au mieux une erreur retirée pour une réponse juste perdue. Non retenus.

Configuration figée : prudence publiée, phrase d'un autre cas et réponse
redemandée (commit `5711ee5`).

**Mesure unique sur le jeu neuf fp-c2**, une passe par configuration :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 74/113 | 10 | 29 | 53/82 | 29 | 58 | 1,4 s |
| prudence publiée (code de `7875b94`) | 44/113 | 61 | 8 | 78/82 | 4 | 12 | 2,0 s |
| + phrase d'un autre cas, réponse redemandée (`5711ee5`) | 43/113 | 63 | 7 | 78/82 | 4 | 11 | 2,0 s |
| **+ phrase d'un autre cas seule** | **42/113** | 64 | **7** | **79/82** | **3** | **10** | 2,0 s |

La dernière ligne n'est pas une passe de plus : le garde-fou, qui n'appelle
pas le modèle, a été appliqué aux réponses de la passe « prudence
publiée ». Il en écarte 4 sur 56 : 2 réponses correctes, 1 fausse, 1
inventée. Sur ce jeu, le passage qui contient la réponse est parmi les 4
transmis pour 90 questions sur 113 (en tête 57 fois).

**Relues une à une**, fiche à l'appui (calculs et dates refaits) :

| Configuration | Réponses affichées | Correctes | Fausses | Inventées | Discutables | Erreurs |
|---|---|---|---|---|---|---|
| prudence publiée | 56 | 42 | 8 | 4 | 2 | 12 |
| + phrase d'un autre cas, réponse redemandée | 54 | 40 | 7 | 4 | 3 | 11 |
| **+ phrase d'un autre cas seule** | **52** | **40** | **7** | **3** | **2** | **10** |

Le comptage automatique se trompe dans les deux sens : dans la passe
« prudence publiée », il compte fausses 2 réponses correctes (« les 2
premières années », que les mots-clés « 24 mois » ou « 2 ans » ne
reconnaissent pas) et justes 2 réponses fausses (1/151,67 du traitement
retenu pour 3 heures de grève au lieu de 3/151,67 ; une date limite qui ne
vaut que pour une naissance le 30 novembre).

**Ce qu'on a appris.**

- **Le jeu neuf ne confirme pas la réponse redemandée.** Sur fp-c2, elle
  ajoute 4 erreurs : deux dates fausses (une pension « au 1er juin 2027 »
  pour une cessation le 10 mars, au lieu du 1er avril ; 90 jours avant le
  1er avril comptés jusqu'au 1er décembre au lieu du 1er janvier) et deux
  réponses inventées, dont une à une question fermée prise pour ouverte :
  sans ses accents, « où » se confond avec la conjonction « ou ». Elle ne
  retire qu'une erreur, gagne une réponse juste et en perd une. Sur les
  jeux vus, son gain n'apparaissait qu'après relecture : au comptage par
  mots-clés, elle ne gagnait rien (240 justes et 17 erreurs au lieu de 241
  et 17). Elle remplaçait des réponses relues fausses par des réponses
  nouvelles, comptées par mots-clés seulement : un gain que rien ne
  vérifiait.
- **Le garde-fou « autre cas » échange une erreur contre une réponse
  juste**, sur les jeux vus (3 et 3) comme sur le jeu neuf (2 et 2,
  relues). Pour un service public, où une réponse fausse coûte plus qu'un
  renvoi aux passages, ce compromis est retenu.
- **Le second jeu neuf donne plus d'erreurs que le premier** : 12 erreurs
  relues pour la même prudence publiée, au lieu de 5 sur fp-c. Ses
  rédacteurs devaient en plus vérifier les autres fonctions publiques et
  les deux versions d'une règle (2026 et 2027), ce qui a pu donner des
  questions plus difficiles. Sur 195 questions, l'écart d'un jeu à l'autre
  dépasse donc de loin l'effet d'un garde-fou : un gain de 2 erreurs ne se
  lit pas sur un seul jeu.
- **Les erreurs restantes sont surtout des calculs, des dates et des
  comparaisons** (les 7 réponses fausses) : 60 ans moins le tiers de 18 ans donnés « 52 ans » au lieu
  de 54 ; 7 heures × 30/35 données « 5 heures » au lieu de 6 ; 5 mois
  d'ancienneté comptés « supérieurs à 6 mois » ; une note de 4 sur 20 jugée
  non éliminatoire, quand la règle citée élimine sous 5 ; une enfant née 4
  mois après un décès exclue d'une règle qui couvre les 300 jours. Les 3
  réponses inventées prennent la règle d'une autre procédure (un délai du
  contrôle des départs vers le privé), d'une autre cotisation (le taux
  salarial donné pour celui de l'employeur) ou d'un autre statut. Dans ce
  dernier cas, une fiche sur les fonctionnaires citée pour un contractuel,
  seul le titre de la fiche nomme le statut, et le garde-fou ne lit le
  statut que dans les titres des parties : une piste, à mesurer sur un jeu
  neuf.
- **Le modèle et son juge ne répondent pas toujours pareil** d'une passe
  à l'autre, malgré une température nulle : 2 erreurs de la passe « prudence
  publiée » ne se reproduisent pas dans l'autre passe, 1 réponse juste
  non plus.

Décision : **le garde-fou « phrase d'un autre cas » est retenu**, dans les
prudences « appui » et « couverture » (`RAG_PRUDENCE=non` s'en passe). **La
réponse redemandée est retirée** (son code reste dans le commit
`5711ee5`) ; les consignes « question ouverte » et « calculs écrits » ne
sont pas retenues. Les deux jeux de contrôle sont désormais vus : le
prochain changement demande un nouveau jeu neuf.

Pour reproduire (jeu neuf, une fois par configuration ; la réponse
redemandée demande le code de `5711ee5`) :

```sh
rag-local evaluer --questions corpus/fonction-publique/questions/controle-2.jsonl   --documents-evaluation corpus/fonction-publique/documents --embeddings bge-m3   --details --prudence couverture      # ou --prudence non
```

## 4 décembre 2026 (suite) : ministral-3 8B, détecteur de refus strict, corpus élargi, prudence

Objectif fixé ce jour-là : viser zéro erreur, et d'abord zéro réponse
inventée. Quatre changements, dans cet ordre.

**Détecteur de refus strict.** Le programme reconnaissait un refus à la
phrase imposée, mais aussi à des tournures comme « les extraits ne
mentionnent pas ». Une réponse qui en contenait une était comptée comme un
refus, et la page l'affichait comme tel, sans vérification ; or c'étaient
surtout des « non » tirés du silence des documents. Désormais, seule la
phrase imposée compte, précédée d'au plus six mots (« Désolé, je ne trouve
pas cette information… »). Ces réponses sont comptées pour ce qu'elles
sont, souvent des réponses inventées.

**ministral-3 8B par défaut**, avec la consigne renforcée, devenue celle du
programme. mistral-nemo reste possible avec son ancienne consigne
([`consignes/mistral-nemo.txt`](consignes/mistral-nemo.txt)). Avec le
détecteur strict et sans autre garde-fou, ministral fait sur les 310
questions déjà vues 197 réponses justes sur 219, mais 12 réponses fausses
et 17 inventées sur 91 : trop d'erreurs, d'où la prudence ci-dessous.
ministral met des mots en gras avec le Markdown (« **deux jours** ») : la
page les affiche en gras, la ligne de commande retire les marques.

**Corpus élargi** ([`corpus/fonction-publique/`](corpus/fonction-publique/README.md)) :
205 fiches de service-public.gouv.fr pour les agents publics, dont les 37
du corpus réel, 10 638 passages. 353 questions écrites à la lecture des
fiches seules, par des rédacteurs qui ne connaissaient ni le code ni les
erreurs des modèles, puis relues par un second lecteur (62 questions
corrigées, 7 retirées, 2 converties) : 158 de mise au point (`fp-dev`) et
195 de contrôle (`fp-c`). Versées dans le dépôt (`c92d3ce`) avant tout
réglage de la prudence. Sur fp-dev, le passage qui contient la réponse
n'est parmi les 4 transmis au modèle que 62 fois sur 89 : la recherche
reste la première limite sur une grande base.

**Prudence** (`RAG_PRUDENCE`, `--prudence`). Le programme retrouvait déjà
la phrase que le modèle cite à l'appui de sa réponse ; une réponse sans
phrase retrouvée était seulement signalée « non vérifiée ». Trois niveaux :

- `non` : comme avant ;
- `appui` : une réponse dont la phrase d'appui n'est pas retrouvée dans les
  passages est écartée ;
- `couverture` : en plus, une réponse qui dit que les extraits ne parlent
  pas du cas est écartée, et un second échange avec le modèle, le juge, lit
  la question, la réponse, la phrase citée et les titres de la section où
  elle se trouve, puis dit si la phrase justifie la réponse pour le cas
  posé.

Une réponse écartée n'est jamais montrée : la page et la ligne de commande
affichent le refus, la raison, et les passages lus, à vérifier par l'agent.

**Mise au point du juge, sur les jeux vus.** Les réponses et leurs phrases
d'appui ont été recueillies une fois, puis plusieurs consignes du juge
rejouées sur ces mêmes réponses (« erreurs » : réponses fausses ou
inventées qui passent encore) :

| Garde-fou | 310 questions vues : justes (sur 219) | erreurs, dont inventées | fp-dev : justes (sur 89) | erreurs, dont inventées |
|---|---|---|---|---|
| aucun | 196 | 31 | 63 | 36 |
| appui retrouvé | 172 | 23, dont 13 | 53 | 20, dont 11 |
| appui, et pas de réponse tirée du silence des extraits | 172 | 21, dont 11 | 53 | 20, dont 11 |
| + juge v0 (« la phrase couvre-t-elle le cas ? ») | 144 | 13, dont 5 | 48 | 15, dont 8 |
| + juge v1 (écrit ce qu'affirme la réponse et ce que dit la phrase) | 151 | 10, dont 4 | 46 | 12, dont 7 |
| + juge v3 (v1 et règles de vérification) | 148 | 8, dont 2 | 41 | 10, dont 5 |
| **+ juge v4 (v3 et titres de la section)** | **151** | **8, dont 2** | **41** | **8, dont 5** |

- **v0**, une question simple, laisse passer à peu près une erreur sur
  deux, et ses verdicts varient d'une passe à l'autre.
- **v1** fait écrire au juge, avant son verdict, ce qu'affirme la réponse
  et ce que dit la phrase, et pour quel cas.
- **v3** ajoute des règles de vérification : refaire les calculs et les
  comparaisons ; un « non » n'est justifié que si la phrase énonce
  l'interdiction ou l'exclusion ; une invitation n'est pas une obligation ;
  une autre fonction publique, un autre statut, une autre année que ceux de
  la question donnent « non ».
- **v4** donne en plus au juge les titres de la section de la phrase : sur
  les vraies fiches, ce sont eux qui disent à quelle fonction publique ou à
  quelle année la phrase s'applique.
- **Non retenu : redemander une phrase** quand le modèle n'en a pas cité,
  puis la juger. Plus de réponses justes gardées (164 au lieu de 151 sur
  les jeux vus, 44 au lieu de 41 sur fp-dev), mais une erreur de plus sur
  chacun.

Configuration figée : juge v4 et règle du silence, consigne du programme.

**Mesure de la configuration figée.** Sur les jeux vus, chaîne complète
(les chiffres diffèrent un peu du banc d'essai : le modèle n'est pas tout à
fait déterministe d'une passe à l'autre) :

| Jeux | Prudence | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs |
|---|---|---|---|---|---|---|---|
| 10 jeux vus (310 questions) | non | 197/219 | 10 | 12 | 74/91 | 17 | 29 |
| | appui | 171/219 | 39 | 9 | 80/91 | 11 | 20 |
| | couverture, juge v0 | 144/219 | 68 | 7 | 89/91 | 2 | 9 |
| | **couverture (figée)** | **151/219** | 64 | **4** | **90/91** | **1** | **5** |
| fp-dev (158 questions) | non | 63/89 | 13 | 13 | 49/69 | 20 | 33 |
| | **couverture (figée)** | **42/89** | 42 | **5** | **64/69** | **5** | **10** |

**Mesure unique sur le jeu neuf fp-c** (195 questions : 113 avec réponse,
82 sans), les deux configurations figées, code du commit `14e2b76` :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 79/113 | 13 | 21 | 50/82 | 32 | 53 | 1,4 s |
| **ministral-3 8B, prudence « couverture »** | **45/113** | 66 | **2** | **80/82** | **2** | **4** | 2,0 s |

La prudence a écarté 34 réponses comptées justes et 49 réponses fausses ou
inventées ; elle a laissé afficher 49 réponses. Relues une à une, fiche à
l'appui : 41 correctes, 3 fausses, 2 inventées et 3 discutables, soit **5
erreurs sur 195 questions**, une réponse affichée sur dix. Sur ce jeu, le
passage qui contient la réponse n'est parmi les 4 transmis que pour 83
questions sur 113 (en tête 50 fois).

**Ce qui reste**, sur le jeu neuf et les jeux vus après relecture :

- **des réponses qui se contredisent** : une première phrase fausse, puis
  la bonne règle (« la naissance ne donne pas droit à des jours
  d'absence », puis les trois jours ; « pas plus de six jours même si vous
  l'élevez seul », quand ce nombre est doublé) ; le juge s'arrête à la
  règle citée ;
- **des calculs et des dates** : 40 jours à 2,50 euros font « 110 euros » ;
  16 mois de traitement ramenés à un plafond qui ne joue pas ;
  un courrier du 2 mai, accusé de réception sous huit jours, « au plus
  tard le 12 mai » ; une date limite lue comme une date de début ;
- **la règle d'un autre cas** : la règle de 2027 pour un décès d'octobre
  2026, celle de l'État pour un infirmier hospitalier, celle des emplois
  sédentaires pour un égoutier (une demande six mois avant 67 ans, quand
  sa limite d'âge est 62 ans), un délai de la territoriale pour un agent
  de l'État ;
- **une lecture approximative** : une prolongation « d'un mois » au lieu
  de deux, un signalement « dans les 72 heures » au lieu d'immédiat ;
- **un « non » tiré du silence ou d'une lecture partielle** : « la commune
  ne rembourse pas l'abonnement internet », que la charte ne dit pas ;
  « vous ne pouvez pas changer de médiateur » ; le rachat d'études faites
  en Espagne refusé, quand la fiche l'ouvre aux études faites dans l'Union
  européenne.

**Le prix.** Sur les 10 anciens jeux vus, 46 réponses justes de moins
(151 au lieu de 197 sur 219) et 64 refus à tort au lieu de 10 ; sur fp-dev,
42 réponses justes au lieu de 63 sur 89. Chaque refus montre les passages
lus, où la réponse se trouve souvent. Le juge ajoute environ 1,1 à 1,3 s
par réponse jugée : 1,4 à 1,8 s par question au lieu de 0,8 à 1,1 s selon
les jeux (moyennes des journaux, corrigées le 6 décembre).

**Un comptage indulgent.** Les réponses sont notées par mots-clés : une
réponse qui contient le bon chiffre dans une affirmation fausse peut être
comptée juste. « De combien de temps la commune peut-elle prolonger sa
réponse à une demande complexe ? » → « d'un mois supplémentaire, soit deux
mois au total » est compté juste (le mot « deux »), alors que la fiche dit
« prolongé de deux mois ». Les 156 réponses que la prudence a
laissé passer sur les 10 anciens jeux vus ont donc été relues une à une,
fiche à l'appui : 137 correctes, 10 fausses, 1 inventée et 8 discutables
(juste sur le fond, mais une tournure qui peut tromper : « Vous ne
toucherez pas de forfait » avant d'en donner le montant). Le comptage
automatique ne voyait que 5 erreurs : il en manquait 6, que le juge a
aussi laissé passer.

Décision : **ministral-3 8B et la prudence « couverture » par défaut.**
L'objectif était d'abord de ne pas inventer : la prudence divise les
erreurs par dix sur le jeu neuf. Le prix, une réponse affichée pour une
question sur quatre, est dit dans le README ; `RAG_PRUDENCE=appui` ou `non`
rendent plus de réponses, avec plus d'erreurs. Le zéro n'est pas atteint :
les erreurs restantes (la règle d'un autre cas, les calculs, les réponses
qui se contredisent) demandent d'autres moyens, à mesurer sur un nouveau
jeu neuf, puisque les 12 jeux sont désormais vus.

Pour reproduire (jeu neuf, une fois par configuration) :

```sh
rag-local evaluer --questions corpus/fonction-publique/questions/controle.jsonl   --documents-evaluation corpus/fonction-publique/documents --embeddings bge-m3   --details --prudence couverture      # ou --prudence non
```

## 4 décembre 2026 : consigne renforcée et départage sur 106 questions neuves

Le 3 décembre, ministral-3 8B répondait juste plus souvent que
mistral-nemo, mais inventait davantage, et sur des questions déjà vues
seulement. Deux suites : renforcer la consigne contre ses erreurs, puis
départager les deux modèles sur des questions que personne n'avait vues.

**Consigne renforcée** (`consignes/renforcee.txt`, devenue la consigne du
programme le même jour, voir la section suivante),
trois ajouts à la consigne du programme :

- appliquer une règle au cas posé, « mais ne les étends pas à un cas voisin
  qu'elles ne couvrent pas (un autre membre de la famille, un autre objet,
  une autre période) » ;
- après un oui ou un non, donner la règle ; jamais de « oui » ou de « non »
  sec ;
- « Le silence des extraits ne vaut pas « non » : ne réponds « non » que si
  un extrait l'énonce (une interdiction, une exclusion, une condition non
  remplie). »

**Mise au point sur les 204 questions déjà vues** :

| Configuration | Réponses justes (sur 151) | Refus à tort | Réponses fausses | Réponses inventées (sur 53) |
|---|---|---|---|---|
| **mistral-nemo, consigne du programme (version actuelle)** | 129 | 20 | **2** | **2** |
| mistral-nemo, consigne renforcée | 124 | 26 | 1 | 2 |
| ministral-3 8B, consigne du programme | 136 | 4 | 11 | 7 |
| ministral-3 8B, « jamais un simple oui ou non » (3 décembre) | 144 | 3 | 4 | 8 |
| ministral-3 8B, consigne renforcée | **145** | 3 | 3 | 5 |

Les deux mesures du 3 décembre n'ont pas gardé leur journal : elles n'ont
pas pu être vérifiées pour le défaut de comptage décrit plus bas.
Avec mistral-nemo, la consigne renforcée ajoute des refus sans retirer
d'inventions : non retenue pour lui. Avec ministral, elle retire 4 erreurs
sur 12. Deux configurations figées pour le départage : mistral-nemo avec la
consigne du programme, ministral-3 8B avec la consigne renforcée.

**Départage sur 106 questions neuves.** Trois jeux écrits pour l'occasion
par un agent qui ne connaissait pas les erreurs des modèles, versés avant
toute mesure (`8baa2b1`) et mesurés une seule fois :
[`corpus/controle-5/`](corpus/controle-5/questions.jsonl) (corpus fictif,
40 questions),
[`controle-2.jsonl`](corpus/service-public/questions/controle-2.jsonl) et
[`controle-3.jsonl`](corpus/service-public/questions/controle-3.jsonl) du
corpus réel (36 et 30 questions). Les annotations ont été relues avant la
mesure, une fois les configurations figées.

| Configuration | Réponses justes (sur 68) | Refus à tort | Réponses fausses | Réponses inventées (sur 38) | Erreurs, dont signalées « non vérifiée » | Temps par question |
|---|---|---|---|---|---|---|
| **mistral-nemo, consigne du programme** | 36 | 21 | 11 | **4** | **15**, dont 0 | 1,4 à 1,7 s |
| ministral-3 8B, consigne renforcée | **52** | 6 | 10 | 12 | 22, dont 6 | 1,2 à 1,4 s |

- **Sur les questions qui ont leur réponse, ministral est meilleur** :
  16 réponses justes de plus, et pas plus de réponses fausses (10 contre
  11). **Sur les questions sans réponse, mistral-nemo l'est** : 4 réponses
  inventées sur 38 contre 12. Ce sont, chez ministral, toujours des « non »
  tirés du silence des documents (« Les personnes inscrites sont-elles
  prévenues par SMS ? → Non, […] le directeur du CCAS informe uniquement
  les agents mobilisables par SMS »), malgré la consigne renforcée. Une des
  12 est défendable (un aménagement qui n'existe qu'à partir de 2027,
  demandé pour 2026).
- **Les jeux vus flattent les deux modèles.** mistral-nemo répond juste à
  85 % des questions vues, 53 % des neuves ; ministral à 96 % et 76 %.
- **Un défaut de comptage, trouvé en lisant les réponses.** Le programme
  reconnaît un refus à la phrase imposée, mais aussi à des tournures comme
  « les extraits ne mentionnent pas ». Cinq réponses de ministral qui en
  contiennent une ont été comptées comme des refus : quatre « non »
  argumentés et une réponse juste. Les chiffres ci-dessus les recomptent à
  la main ; le script de mesure les liste désormais. mistral-nemo n'est pas
  touché : ses refus reprennent tous la phrase imposée. Le même défaut
  existe dans la page : une telle réponse s'affiche comme un refus, sans
  vérification. À corriger avant tout passage à ministral.
- **Sur le corpus réel, la recherche devient la première limite** : sur les
  18 questions avec réponse du dernier jeu, le bon passage n'est parmi les
  4 transmis que 10 fois (19 sur 26 pour l'autre jeu). Aucun modèle ne peut
  répondre juste à une question dont il ne lit pas la réponse.
- **Les deux se trompent sur les calculs et les dates** : 90 euros au lieu
  des 75 dépensés (plafond pris pour le montant), un délai donné sans
  calculer la date, 110 euros au lieu de 100 pour 40 jours de télétravail.

Décision : **mistral-nemo reste par défaut**, parce qu'il fait moins
d'erreurs (15 contre 22) et invente trois fois moins quand la réponse
manque. ministral-3 8B avec la consigne renforcée répond juste bien plus
souvent : c'est l'autre compromis possible, à choisir en connaissance de
cause, et après correction du détecteur de refus. Pour le mesurer :
`LLM_MODEL=ministral-3:8b rag-local evaluer --consigne consignes/renforcee.txt …`
(aujourd'hui : la consigne du programme, sans option).
Ces trois jeux sont désormais vus.

## 3 décembre 2026 : ministral-3 8B à la place de mistral-nemo

Idée : changer de modèle de langue, puisque les réglages autour du modèle
(contexte, citation, recherche) n'ont rien gagné. Contraintes : tenir avec
bge-m3 dans les 10 Go de la carte de test, licence libre.
`ministral-3:8b` (Mistral, fin 2025, licence Apache 2.0) pèse 6,0 Go
quantifié, contre 7,1 Go pour mistral-nemo ; la version 14B (9,1 Go) ne
tiendrait pas sur la carte avec bge-m3.

Mise au point sur les 204 questions déjà vues, réglages actuels, sans
toucher au jeu de contrôle neuf du corpus réel :

| Modèle, consigne | Réponses justes (sur 151) | Refus à tort | Réponses fausses | Réponses inventées (sur 53) | Temps par question, vérification comprise |
|---|---|---|---|---|---|
| **mistral-nemo, consigne actuelle (version actuelle)** | 129 | 20 | **2** | **2** | 1,5 à 2 s |
| ministral-3 8B, consigne actuelle | 136 | 4 | 11 | 7 | 0,7 à 1,1 s |
| ministral-3 8B, consigne « jamais un simple oui ou non » | **144** | 3 | 4 | 8 | 0,9 à 1,2 s |

- **ministral répond plus, et se trompe plus.** Les refus à tort tombent
  de 20 à 4, mais il donne 11 réponses fausses au lieu de 2. Son travers :
  un « Oui. » ou un « Non. » sec, dans 11 de ses 18 erreurs, y compris à
  « combien de jours… ? » ou « que se passe-t-il si… ? ». La consigne lui
  demande de répondre par oui ou par non « quand une règle des extraits
  tranche » : il garde le oui ou non et oublie la condition. Une réponse
  comptée fausse est défendable : « Oui. » à « Les clés USB sont-elles
  protégées ? », quand la question attend « chiffrées ».
- **Une phrase de consigne corrige ce travers** : « …puis donne cette
  règle. Ne réponds jamais par un simple « oui » ou « non » sans la règle
  qui le justifie. » Les réponses fausses tombent à 4, dont une
  défendable (« signaler sur l'intranet » quand la question attend « fiche
  de signalement »). Cette phrase n'a pas été essayée avec mistral-nemo.
- **Les réponses inventées restent : 8 sur 53.** Ce sont surtout des
  « non » tirés du silence des documents : « Le poste 2300 est-il joignable
  le samedi ? → Non, […] il est indiqué comme joignable uniquement de
  7 h 30 à 18 h » ; « Combien de jours d'absence pour le PACS de ma fille ?
  → Non, […] accordés qu'à l'agent concerné ».
- **La vérification par citation en signale une partie** : 5 des 12
  réponses fausses ou inventées s'affichent « réponse non vérifiée »,
  contre 0 sur 4 avec mistral-nemo. Il en reste 7 qui s'affichent comme
  vérifiées, contre 4.
- **Plus rapide** : environ 1 s par question au lieu de 1,5 à 2, pour un
  modèle de 8 milliards de paramètres au lieu de 12.

Non retenu par défaut : 15 réponses justes de plus sur 151, mais quatre
fois plus de réponses inventées quand la réponse n'est pas dans les
documents (8 sur 53 au lieu de 2). C'est le même compromis que la citation
d'abord avec mistral-nemo, mais avec beaucoup moins d'inventions (8 au lieu
de 21). Le jeu neuf n'a pas été mesuré : il servira si l'on choisit ce
compromis. Le modèle se mesure avec la consigne actuelle par
`LLM_MODEL=ministral-3:8b rag-local evaluer …` ; la phrase d'essai n'est
pas dans le code.

## 2 décembre 2026 : recherche hybride et taille des passages

Mesure de la recherche seule, sans le modèle de langue, sur les 151
questions avec réponse des jeux déjà vus (34 sur le corpus réel, 117 sur
le corpus fictif).

**Recherche hybride.** Un second classement par les mots (BM25, mots
ramenés à leurs premières lettres, mots outils ignorés), fusionné par les
rangs avec celui de bge-m3 (*reciprocal rank fusion*). Le but : rattraper
« Aucun report n'est possible », classé 53e pour « Les jours d'absence pour
enfant malade non utilisés peuvent-ils être reportés ? ».

| Recherche | Corpus réel : bon passage en tête, parmi les 4 | Corpus fictif : en tête, parmi les 4 |
|---|---|---|
| **Par le sens seul (bge-m3, version actuelle)** | **29**, 32 | 101, **117** |
| Hybride, deux classements à poids égaux | 24, 32 | 99, 117 |
| Hybride, classement par les mots à 35 % du poids | 27, 32 | 103, 117 |

Les autres réglages essayés (mots coupés à 4, 5 ou 6 lettres, ou entiers ;
poids de 20 à 50 %) donnent sur le corpus réel 24 à 27 bons passages en
tête, jamais 29. Le passage classé 53e remonte (11e à 40e selon les
réglages), sans entrer dans les 4 premiers. bge-m3 rapproche déjà bien les
mots d'une même famille ; compter les mots communs ajoute surtout du bruit
sur ce corpus. Le gain de 1 à 2 questions sur le corpus fictif ne
compense pas la perte sur le corpus réel.

**Taille des passages** (bge-m3, recherche par le sens) :

| Taille | Corpus réel : en tête, parmi les 4 | Corpus fictif : en tête, parmi les 4 |
|---|---|---|
| 350 caractères | 22, 29 | 96, 108 |
| **500 caractères (version actuelle)** | **29, 32** | **101, 117** |
| 700 caractères | 23, 30 | 101, 113 |

Ni l'un ni l'autre n'a progressé sur la recherche : les réponses n'ont pas
été mesurées, et le jeu neuf ne l'a pas été. La recherche hybride reste
mesurable : `rag-local evaluer --hybride --sans-reponses`.

## 2 décembre 2026 : citation avant la réponse

Idée : aujourd'hui, le modèle répond, puis on lui demande dans un second
échange la phrase qui justifie sa réponse. L'inverse, dans un seul
échange : il recopie d'abord la ou les phrases des extraits qui tranchent
la question, puis répond. La réponse est contrainte par un schéma JSON
(`{"citation": …, "reponse": …}`), dont Ollama respecte l'ordre : la règle
est écrite avant la conclusion. La réponse reste lisible au fil de l'eau :
le code extrait la valeur de « reponse » du JSON à mesure qu'il arrive.
Une variante « vérifiée » ajoute entre les deux un champ « cas_couvert »
(oui ou non) : la citation s'applique-t-elle au cas posé, ou seulement à un
cas voisin ? « non » impose le refus. L'exemple donné dans la consigne (le
décès d'un ami) ne figure dans aucun jeu de questions.

Mise au point sur les 204 questions déjà vues, avec mistral-nemo, sans
toucher au jeu de contrôle neuf du corpus réel :

| Mode | Réponses justes (sur 151) | Refus à tort | Réponses fausses | Réponses inventées (sur 53) | Temps par question, vérification comprise |
|---|---|---|---|---|---|
| **Réponse, puis citation (version actuelle)** | 129 | 20 | 2 | **2** | 1,5 à 2 s |
| Citation d'abord | **145** | 2 | 4 | 21 | 1,1 à 1,5 s |
| Citation d'abord, cas vérifié | 143 | 4 | 4 | 19 | 1,3 à 1,7 s |

- **Le modèle change de comportement, pas de qualité.** Quand il commence
  par recopier une règle, il répond presque toujours : les refus à tort
  disparaissent (20 → 2), mais les réponses inventées reviennent au niveau
  de mistral 7B (2 → 21 sur 53). Ce sont les mêmes cas voisins : « mariage
  de mon frère » cite « Mariage ou PACS de l'agent : cinq jours
  ouvrables » et conclut cinq jours ; « décès d'un grand-parent » cite la
  règle du décès d'un parent.
- **Lui faire juger sa citation ne le rend pas prudent** : 19 réponses
  inventées au lieu de 21. Il écrit « oui » au cas couvert, comme mistral
  7B répondait « oui » quand on lui demandait si la phrase citée répondait
  à la question (voir le contrôle des mots).
- **Pas de signal simple pour combiner les deux modes.** Garder la réponse
  prudente, et ne passer à la citation d'abord que pour les refus dont le
  score de recherche est élevé ? Les scores des refus à tort (0,54 à 0,74)
  et des refus justifiés (0,37 à 0,71) se mêlent : aucun seuil ne récupère
  les bonnes réponses sans ramener autant de réponses inventées.
- **Ce qu'on gagnerait** : un seul échange au lieu de deux, donc environ
  0,4 s par question, et 16 réponses justes de plus. Pour un service
  public, 19 réponses inventées de plus coûtent davantage.

Non retenu. Le jeu neuf n'a pas été mesuré. Le mode reste disponible pour
la mesure : `rag-local evaluer --citation-avant oui` (ou `verifiee`).

## 2 décembre 2026 : contexte élargi autour des passages

Idée : chercher avec des passages courts, plus précis, mais donner au
modèle ce qui les entoure : la section d'où vient chaque passage (d'un
titre au suivant), dans la limite d'un nombre de caractères, précédée du
fil des titres dont elle relève. Sur le corpus réel, un passage de 500
caractères sépare souvent un tableau de son en-tête, ou une règle du titre
qui dit à qui elle s'applique (État, territoriale, hospitalière). Le fil
des titres n'est pas vectorisé cette fois : l'essai précédent avait montré
qu'il dégradait la recherche. Deux passages voisins d'un même document
donnent un seul morceau, pour que le modèle ne lise pas deux fois le même
texte.

Un nouveau jeu de contrôle du corpus réel (36 questions, commit `c9dca9d`)
a été versé avant toute mesure. Mise au point sur les 204 questions déjà
vues (sept jeux), avec mistral-nemo, sans toucher à ce jeu :

| Ce que lit le modèle | Réponses justes (sur 151) | Refus à tort | Réponses fausses | Réponses inventées (sur 53) |
|---|---|---|---|---|
| **Le passage seul (version actuelle)** | **129** | 20 | 2 | **2** |
| Le passage précédé de son fil des titres | 128 | 21 | 2 | 8 |
| La section, jusqu'à 800 caractères | 127 | 20 | 4 | 5 |
| La section, jusqu'à 1 500 caractères | 129 | 18 | 4 | 6 |

- **Ce que l'élargissement corrige** : le modèle lit le tableau entier.
  « Ma fille de vingt ans est décédée » (tableau « enfant de moins de
  25 ans ») et « le décès de son enfant âgé de 30 ans » trouvent leur
  réponse, et le forfait télétravail de 100 jours est calculé (à 1 500
  caractères).
- **Ce qu'il défait** : avec plus de texte autour, le modèle retrouve de
  quoi extrapoler. « Combien de jours de congé pour le mariage de mon
  frère ? » → cinq jours ; « Le remplacement d'un badge cassé est-il
  payant ? » → 15 euros ; « Combien de jours de congés annuels pour un
  agent à temps partiel ? » → 25 jours. Ce sont précisément les erreurs que
  le passage à mistral-nemo avait fait disparaître. Sur le corpus fictif,
  dont les documents font 1 400 à 1 800 caractères, une section de 1 500
  caractères est presque le document entier.
- **Le fil des titres seul fait le plus inventer** (8 sur 53), y compris
  sur le corpus fictif, sans rien élargir. Hypothèse : un titre comme
  « Autres autorisations d'absence » laisse croire au modèle que le
  passage couvre le cas demandé.
- **Sur le corpus réel seul** (46 questions), les écarts sont d'une
  question : 27 à 28 réponses justes sur 34, 0 à 1 inventée sur 12. Trop
  peu pour conclure.

Aucune variante ne faisant mieux sur la mise au point, aucune n'a été
mesurée sur le jeu neuf : il reste disponible pour la prochaine
correction. Le réglage reste dans le code, désactivé (`RAG_CONTEXTE`,
nombre de caractères ; `rag-local evaluer --contexte`). L'index garde
désormais la position de chaque passage dans son document, ce qui le
permet ; un index d'avant est reconstruit.

À la lecture de ce que voit le modèle, une erreur d'annotation est apparue
dans le contrôle du corpus réel : la question sur les jours de
fractionnement ne précisait pas la fonction publique, et la réponse
« 2 jours », comptée fausse, est celle de la fonction publique
hospitalière. La question a été précisée (voir
[`corpus/service-public/README.md`](corpus/service-public/README.md)).

## 2 décembre 2026 : fil des titres en tête des passages

Idée : commencer chaque passage par le fil des titres dont il relève (« Décès
d'un proche › Fonction publique hospitalière (FPH) »), pour qu'un passage
coupé au milieu d'une fiche dise encore à qui il s'applique. Sur la mise au
point, avec mistral-nemo : 88 réponses justes sur 105 au lieu de 93, 2
inventées au lieu de 1, et sur le corpus réel, le bon passage parmi les 4
premiers 10 fois sur 12 au lieu de 12. Il a donc été laissé de côté avant
la mesure finale, qui le confirme : sur le contrôle du corpus réel, bon
passage en tête 14 fois sur 22 au lieu de 19, et 14 réponses justes au
lieu de 16. Hypothèse : le titre de la fiche, long et répété dans chacun
de ses passages, les rend tous semblables et noie ce qui les distingue. Il
reste disponible (`RAG_EN_TETES=1`).

## 2 décembre 2026 : mistral-nemo 12B à la place de mistral 7B

Le point faible de la version précédente était l'extrapolation : sur une
question sans réponse dans les documents, mistral 7B tirait des passages
proches une conclusion qu'ils ne donnent pas. Deux leviers ont été essayés
sur les jeux déjà vus (développement, trois premiers contrôles,
développement du corpus réel), sans toucher aux deux jeux neufs :

| Mise au point, jeux déjà vus | Réponses justes (sur 105) | Réponses inventées (sur 33) |
|---|---|---|
| mistral 7B, consigne précédente | 103 | 11 |
| mistral-nemo 12B, consigne précédente | 56 | 1 |
| **mistral-nemo 12B, nouvelle consigne** | **93** | **1** |
| mistral 7B, nouvelle consigne | 101 | 11 |

mistral-nemo n'invente presque jamais, mais avec la consigne précédente il
était trop littéral : il refusait dès que les extraits employaient d'autres
mots que la question, ou qu'il fallait appliquer une règle générale à un
cas (« les policiers municipaux ont-ils droit au télétravail ? », quand la
charte exclut « la police municipale »). La nouvelle consigne le lui
demande explicitement, avec deux exemples tirés des jeux de mise au point.

**Mesure unique sur les deux jeux neufs** :

| | Contrôle 4 (fictif) : justes, inventées | Corpus réel : justes, inventées | Ensemble |
|---|---|---|---|
| Version précédente (mistral 7B, commit `ed1d919`) | 22/24, 8/12 | 20/22, 3/8 | 42/46, **11/20** |
| **mistral-nemo 12B (retenu)** | 20/24, 0/12 | 16/22, 1/8 | 36/46, **1/20** |
| mistral 7B avec la nouvelle consigne | 22/24, 9/12 | 18/22, 3/8 | 40/46, 12/20 |

- **Le gain tient sur les jeux neufs** : 1 réponse inventée sur 20 au lieu
  de 11. Les réponses erronées données comme des réponses (fausses ou
  inventées) passent de 15 à 3 sur 66 questions. Le gain vient du modèle,
  pas de la consigne : mistral 7B avec la nouvelle consigne invente autant.
- **Le prix : des refus.** 8 questions sur 46 dont la réponse est dans les
  documents reçoivent « Je ne trouve pas cette information » (aucune avec
  la version précédente). Ce sont surtout des cas où il faut appliquer une
  règle (« Je suis arrivé dans mon poste il y a quatre mois : puis-je
  demander le télétravail ? », quand il faut six mois d'ancienneté) ou
  relier deux mots (« voiture personnelle », « véhicule personnel »). Pour
  un service public, un refus coûte moins qu'une réponse fausse affirmée :
  la page affiche toujours les passages consultés, que l'agent peut lire.
- **Plus lourd** : environ 0,7 à 0,9 s par réponse et 0,9 s pour la
  citation (0,5 à 0,8 s, et 0,6 à 0,8 s, avec mistral 7B), et 8,3 Go de mémoire graphique
  avec bge-m3 au lieu de 5,6. `LLM_MODEL=mistral` reste possible sur une
  carte plus petite.
- **La citation suit** : sur l'ensemble des jeux, la phrase qui appuie la
  réponse est retrouvée pour 122 réponses justes sur 129.

## 28 novembre 2026 : contrôle des mots de la question

Essayé avec mistral 7B, avant le changement de modèle.

La vérification par citation ne repère pas une réponse inventée, puisque la
phrase citée existe. Un contrôle supplémentaire a été essayé pour combler ce
manque :

1. le code liste les mots de la question que le passage cité n'emploie sous
   aucune forme (« frère », face à « Mariage ou PACS de l'agent : cinq jours
   ouvrables ») ; les mots outils, les mots interrogatifs et les verbes
   courants des questions sont ignorés ;
2. pour chacun, le modèle doit recopier l'expression du passage qui désigne
   la même chose sous un autre nom (« paie » pour « salaire »), ou rien ;
3. une expression qui ne figure pas dans le passage ne compte pas : le
   modèle en invente parfois (« lettre électronique » pour « courriel »).

S'il reste un mot, la réponse est affichée avec un avertissement : « le
passage cité ne parle pas de « frère », même sous un autre nom ».

**Mise au point**, sur les trois premiers jeux et sur 18 questions
« déplacées » ([`corpus/developpement/deplacees.jsonl`](corpus/developpement/deplacees.jsonl) :
« le mariage de ma sœur » au lieu de « mon mariage », « une nuit d'hôtel à
Londres » au lieu de « à Paris »). Mesuré seul, sur le passage qui contient
la preuve : 11 questions déplacées signalées sur 18, et 3 questions
d'origine signalées à tort sur 71. Trois autres formulations avaient
échoué :

- demander au modèle si la phrase citée répond à la question : il répond
  « oui » à chaque fois (0 réponse erronée signalée sur 21) ;
- le faire d'abord raisonner sur l'écart entre la question et la phrase :
  12 signalées sur 21, mais 8 réponses justes signalées sur 68, et 0,9 s
  par contrôle ;
- lui faire juger chaque mot « présent ou absent » : 19 signalées sur 21,
  mais 27 réponses justes signalées sur 68 (il refuse que « paie » désigne
  le salaire).

**Mesure indépendante**, sur le troisième contrôle versé avant le code du
contrôle (commits `4347ba6` puis `d9748de`), une seule fois, sur les mêmes
réponses (bge-m3) :

| | Citation seule | Citation et contrôle |
|---|---|---|
| Réponses fausses ou inventées signalées | 2/8 | 4/8 |
| Réponses justes signalées à tort | – | 5/13 |

**Le gain ne tient pas sur ce jeu neuf.** Deux réponses erronées de plus
signalées sur huit, c'est trop peu pour conclure ; cinq réponses justes
sur treize signalées, c'est trop pour un avertissement que l'agent doit
prendre au sérieux (sur la mise au point : 3 sur 71). Les fausses alertes
viennent de mots de la question qui ne désignent pas ce qu'elle demande
(« tombe » dans « si le 27 tombe un dimanche », « technicien »,
« collègue ») et que la liste des mots ignorés, écrite sur les questions de
mise au point, ne couvrait pas. Les réponses inventées non signalées
viennent de rapprochements trop larges du modèle (« stagiaire », « taxi »).
Avec nomic-embed-text : 0 réponse erronée signalée sur 5, 5 réponses justes
sur 14 signalées à tort.

Le contrôle reste donc **désactivé par défaut** ; il s'active avec
`RAG_CONTROLE_MOTS=1` (page web) ou `rag-local demander --controle`, et
`rag-local evaluer` le mesure toujours. Il coûte 0,3 s par réponse
contrôlée. Le corriger demanderait un nouveau jeu de contrôle : celui-ci a
été vu.

## 26 novembre 2026 : vérification par citation

Mesures avec mistral 7B et bge-m3, sur le corpus fictif.

| Jeu | Réponses justes appuyées | dont appui contenant la preuve | Réponses fausses ou inventées signalées |
|---|---|---|---|
| Développement | 33/34 | 32/33 | 0/1 |
| Contrôle | 15/16 | 14/15 | aucune à signaler |
| Second contrôle | 20/21 | 17/20 | 0/2 |
| Troisième contrôle | 13/18 | 13/13 | 2/8 |

- **La phrase affichée est le plus souvent là** : 68 réponses justes sur
  71 ont un appui retrouvé sur les trois premiers jeux, 13 sur 18 sur le
  troisième contrôle (le modèle y a récrit 5 citations : « Le nouvel agent
  remet son relevé d'identité bancaire à la direction des ressources
  humaines » n'est pas dans le document). L'appui retrouvé contient 76 fois
  sur 81 la phrase de preuve annotée. Les autres fois, c'est la phrase voisine (pour l'assurance sans
  ordre de mission signé : « L'usage du véhicule personnel doit être
  autorisé sur l'ordre de mission ») ou un morceau de la bonne phrase.
- **Peu de fausses alertes** : 3 réponses justes sur 71 sont signalées
  « non vérifiées », parce que le modèle a récrit sa citation (« l'agent
  préviendra » pour « l'agent prévient », « Le maire décide de déclencher »
  pour « Le plan est déclenché par le maire ») ou l'a composée avec des
  phrases d'autres documents.
- **Ce que la vérification ne fait pas : repérer une réponse inventée.**
  Les 9 réponses inventées citent toutes une phrase réelle (« Mariage ou
  PACS de l'agent : cinq jours ouvrables »). Une citation retrouvée prouve
  que la phrase existe, pas que la réponse en découle. L'intérêt est de
  mettre cette phrase sous les yeux de l'agent : l'écart entre « de
  l'agent » et « de mon frère » se voit d'un coup d'œil.
- Avec nomic-embed-text : 58 réponses justes appuyées sur 60, et 1 réponse
  erronée signalée sur 6.

**Mesure avant correction, puis corrections.** La première mesure du code
de vérification (commit `5172cad`) donnait 32/34, 15/16 et, sur le second
contrôle, seule mesure indépendante, 18/21 réponses justes appuyées et 3/6
refus corrects. Deux défauts sont apparus, corrigés ensuite (commit
`8b4b152`) :

- le modèle assemble parfois des phrases non contiguës d'un même passage
  (la première et la troisième ; 3 fois sur les trois premiers jeux) : chaque phrase
  est maintenant cherchée à part, et le surlignage va de la première à la
  dernière ;
- « Le numéro à appeler … n'est pas spécifié dans les documents fournis »
  n'était pas reconnu comme un refus, et comptait comme une réponse
  inventée.

Ces corrections ont été faites après avoir vu le second contrôle : les
chiffres d'après ne sont plus une mesure indépendante.

**Ce qui a changé pendant la mise au point.**

- La détection du refus ne reconnaissait d'abord que la phrase imposée ; le
  modèle dit parfois la même chose avec ses mots (« La cantine du personnel
  n'est pas mentionnée dans les extraits »), ce qui était compté à tort comme
  une réponse inventée. Quelques tournures précises sont maintenant
  reconnues ; un test vérifie qu'une simple négation (« les amendes ne sont
  pas remboursées ») n'est pas prise pour un refus.
- Le recouvrement entre deux passages voisins repartait du premier mot
  venu : un passage pouvait commencer par « jours », fin d'un titre coupé.
  Il repart maintenant d'un début de ligne quand il y en a un. Mesures avec
  l'ancien découpage (34 passages au lieu de 33) : bge-m3 en tête 31/34 et
  15/16, réponses justes 34/34 et 16/16, refus corrects 5/6 et 3/5 ;
  nomic-embed-text réponses justes 26/34 et 15/16.
- **Le temps par question est passé de 4,7 s à 0,5 s** en joignant Ollama
  sur `127.0.0.1` au lieu de `localhost`. Sous Windows, `localhost` essaie
  d'abord l'IPv6 (`::1`), où Ollama n'écoute pas, et chaque connexion perdait
  environ 2 secondes ; une question en ouvre deux (vecteur, réponse). Le
  découvrir a demandé de mesurer le temps passé dans Ollama (0,5 s pour la
  citation) et de le comparer au temps total (2,9 s).
- À température 0, les réponses varient encore légèrement d'un passage à
  l'autre : sur le développement, avec nomic-embed-text, une question passe
  de « fausse » à « refus à tort » entre deux mesures.

## 26 novembre 2026 : bge-m3 à la place de nomic-embed-text

### Recherche

| Embeddings | Développement : en tête / parmi les 4 | Contrôle | Second contrôle | Troisième contrôle | Quatrième contrôle |
|---|---|---|---|---|---|
| nomic-embed-text (version précédente) | 17/34, 27/34 | 7/16, 12/16 | 10/21, 20/21 | 12/22, 21/22 | non mesuré |
| **bge-m3 (retenu)** | 30/34, **34/34** | 14/16, **16/16** | 17/21, **21/21** | 20/22, **22/22** | 20/24, **24/24** |

Corpus réel, bge-m3 : 10/12 en tête et 12/12 parmi les 4 en mise au point,
19/22 et 20/22 au contrôle.

La version précédente de ce dépôt utilisait `nomic-embed-text`, entraîné
surtout sur de l'anglais : pour 7 questions de développement sur 34, le
passage utile n'était même pas transmis au modèle. `bge-m3`, multilingue, le
transmet à chaque fois.

### Réponses avec mistral 7B

Mesures de la version d'alors : mistral 7B, consigne précédente, corpus
fictif.

| Embeddings, jeu | Questions avec réponse : justes | Refus à tort | Questions sans réponse : refus correct | Réponses inventées |
|---|---|---|---|---|
| nomic-embed-text, développement | 27/34 | 4 | 6/6 | 0 |
| nomic-embed-text, contrôle | 13/16 | 2 | 5/5 | 0 |
| nomic-embed-text, second contrôle | 20/21 | 0 | 5/6 | 1 |
| **bge-m3, développement** | **34/34** | 0 | 5/6 | 1 |
| **bge-m3, contrôle** | **16/16** | 0 | 5/5 | 0 |
| **bge-m3, second contrôle** | **21/21** | 0 | 4/6 | 2 |
| nomic-embed-text, troisième contrôle | 18/22 | 3 | 8/12 | 4 |
| **bge-m3, troisième contrôle** | **18/22** | 2 | 6/12 | **6** |

Environ 0,5 seconde par question (recherche et réponse) sur une RTX 3080,
plus 0,6 seconde pour la vérification par citation.

- **Avec bge-m3, le passage utile est toujours transmis au modèle** (93
  questions sur 93, les quatre jeux réunis). Sur les trois premiers jeux,
  les 71 réponses sont justes, contre 60 sur 71 avec nomic-embed-text, dont
  les échecs viennent surtout de passages utiles jamais transmis.
- **Le troisième contrôle est plus dur : 18 réponses justes sur 22.** Les
  4 échecs sont des questions où il faut appliquer une règle à un cas :
  « Que se passe-t-il si je dépose ma demande trois mois après la mission
  ? » (le délai est de deux mois) et « Puis-je changer mes jours de
  télétravail d'une semaine à l'autre ? » (ils sont fixes) donnent un refus
  à tort ; « Ma fille de vingt ans est décédée » donne trois jours au lieu
  de cinq (le document prévoit cinq jours pour un enfant de moins de
  vingt-cinq ans), et dix jours de congé pris en février n'ouvrent pas,
  selon le modèle, les deux jours de fractionnement.
- **Le risque d'extrapolation demeure**, et le second contrôle le montre
  mieux que les deux premiers jeux : 2 réponses inventées sur 6 questions
  sans réponse, contre 1 sur 11 auparavant. Ses questions sans réponse
  frôlent des faits présents : « Combien de jours de congé pour le mariage
  de mon frère ? » → « Cinq jours ouvrables » (c'est le mariage de l'agent) ;
  « Puis-je lire mes courriels professionnels sur mon téléphone personnel ?
  » → « Non… ». La recherche fournit des passages proches du sujet, et un
  modèle de 7 milliards de paramètres en tire une conclusion que les
  documents ne donnent pas.
- **Le troisième contrôle le confirme nettement : 6 réponses inventées sur
  12** questions sans réponse, presque toutes écrites pour frôler un fait
  présent. « Le remplacement d'un badge cassé est-il payant ? » → « Oui,
  15 euros » (le document ne parle que de perte et de vol) ; un stagiaire
  aurait droit à un badge, les taxis seraient remboursés sur justificatif,
  les agents mobilisés pendant une canicule toucheraient une prime, la
  salle Jean-Moulin ouvrirait de 12 h à 18 h en grand froid (ces horaires
  sont ceux de la canicule). C'est la principale limite de l'outil.
- **bge-m3 est gardé par défaut** : manquer 11 réponses sur 71 qui sont
  dans les documents rend l'outil inutile pour l'agent.

## Les jeux de questions

| Jeu | Questions (avec réponse / sans) | Versé dans le dépôt | Rôle aujourd'hui |
|---|---|---|---|
| `corpus/developpement/` | 40 (34 / 6) | avec le corpus | mise au point |
| `corpus/controle/` | 21 (16 / 5) | après le gel du code (`ca44386`) | vu, mise au point |
| `corpus/controle-2/` | 27 (21 / 6) | avant la vérification par citation (`036aaf6`) | vu, mise au point |
| `corpus/controle-3/` | 34 (22 / 12) | avant le contrôle des mots (`4347ba6`) | vu, mise au point |
| `corpus/controle-4/` | 36 (24 / 12) | avant le changement de modèle (`e557ba8`) | mesuré une fois (mistral-nemo, 2 décembre), vu |
| `corpus/service-public/questions/developpement.jsonl` | 16 (12 / 4) | avec le corpus réel (`ed1d919`) | mise au point |
| `corpus/service-public/questions/controle.jsonl` | 30 (22 / 8) | avant le changement de modèle (`ed1d919`) | mesuré une fois (mistral-nemo, 2 décembre), vu |
| `corpus/service-public/questions/controle-2.jsonl` | 36 (26 / 10) | avant la correction suivante (`c9dca9d`) | **mesuré une fois** (départage du 4 décembre), vu |
| `corpus/service-public/questions/controle-3.jsonl` | 30 (18 / 12) | avant le départage de deux modèles (`8baa2b1`) | **mesuré une fois** (départage du 4 décembre), vu |
| `corpus/controle-5/` | 40 (24 / 16) | avant le départage de deux modèles (`8baa2b1`) | **mesuré une fois** (départage du 4 décembre), vu |
| `corpus/fonction-publique/questions/developpement.jsonl` | 158 (89 / 69) | avec le corpus élargi, avant le commit de la prudence (`c92d3ce`) | mise au point de la prudence |
| `corpus/fonction-publique/questions/controle.jsonl` | 195 (113 / 82) | avec le corpus élargi, avant le commit de la prudence (`c92d3ce`) | **mesuré une fois** (prudence, 4 décembre), vu |
| `corpus/fonction-publique/questions/controle-2.jsonl` | 195 (113 / 82) | avant le commit du garde-fou « autre cas » (`8c05c66`) | **mesuré une fois** (garde-fou « autre cas », 4 décembre), vu |
| `corpus/fonction-publique/questions/controle-3.jsonl` | 197 (115 / 82), dont 57 à calcul | avant le commit du contrôle des valeurs (`267af6f`) | **mesuré une fois** (contrôle des valeurs, 6 décembre), vu |
| `corpus/fonction-publique/questions/controle-4.jsonl` | 193 (113 / 80), dont 56 à calcul | avant le commit du contrôle strict des valeurs (`08e6f07`) | **mesuré une fois** (contrôle strict des valeurs, 10 décembre), vu |
| `corpus/fonction-publique/questions/controle-5.jsonl` | 113 (76 / 37), dont 12 à calcul | avant le commit de la recherche combinée et du seuil du juge (`c09b903`) | **mesuré une fois** (15 décembre), vu |

## Tous les essais, en un tableau

| Date | Changement | Mesure sur un jeu neuf | Décision |
|---|---|---|---|
| 26/11/2026 | Embeddings bge-m3 à la place de nomic-embed-text | passage utile transmis 16/16 au lieu de 12/16 (contrôle) | retenu |
| 26/11/2026 | Ollama joint sur `127.0.0.1` au lieu de `localhost` | 0,5 s par question au lieu de 4,7 s (Windows essayait d'abord l'IPv6) | retenu |
| 26/11/2026 | Vérification par citation | 18 réponses justes appuyées sur 21 (second contrôle) ; ne repère pas les réponses inventées, qui citent une phrase réelle | retenu |
| 28/11/2026 | Contrôle des mots de la question | réponses erronées signalées 4/8 au lieu de 2/8, mais 5 réponses justes sur 13 signalées à tort (troisième contrôle) | non retenu, en option |
| 02/12/2026 | mistral-nemo 12B à la place de mistral 7B, nouvelle consigne | réponses inventées 1/20 au lieu de 11/20 ; réponses justes 36/46 au lieu de 42/46 (contrôle 4 et corpus réel) | retenu |
| 02/12/2026 | Fil des titres en tête des passages | corpus réel : bon passage en tête 14/22 au lieu de 19/22, réponses justes 14/22 au lieu de 16/22 | non retenu, en option |
| 02/12/2026 | Contexte élargi : le modèle lit la section autour de chaque passage, ou son fil des titres | pas mesuré sur le jeu neuf : sur les 204 questions déjà vues, aucune variante ne fait mieux que le passage seul (127 à 129 réponses justes sur 151 au lieu de 129 ; 5 à 8 réponses inventées sur 53 au lieu de 2) | non retenu, en option |
| 02/12/2026 | Citation avant la réponse, dans un seul échange | pas mesuré sur le jeu neuf : sur les 204 questions déjà vues, 145 réponses justes sur 151 au lieu de 129, mais 21 réponses inventées sur 53 au lieu de 2 ; même avec un champ « la citation couvre-t-elle le cas ? », 19 | non retenu, option de mesure |
| 02/12/2026 | Recherche hybride (par les mots et par le sens), autres tailles de passages | pas mesuré sur le jeu neuf : sur le corpus réel, bon passage en tête 24 à 27 fois sur 34 en hybride, 22 ou 23 avec des passages de 350 ou 700 caractères, au lieu de 29 | non retenus |
| 03/12/2026 | ministral-3 8B (Mistral, fin 2025) à la place de mistral-nemo | pas mesuré sur le jeu neuf : sur les 204 questions déjà vues, avec une phrase de consigne contre les « oui » ou « non » secs, 144 réponses justes sur 151 au lieu de 129, mais 8 réponses inventées sur 53 au lieu de 2 | non retenu |
| 04/12/2026 | Consigne renforcée (pas de « oui » ou « non » sec, le silence des extraits ne vaut pas « non ») ; départage de ministral-3 8B avec cette consigne et de mistral-nemo | 106 questions neuves : ministral 52 réponses justes sur 68 au lieu de 36, mais 12 réponses inventées sur 38 au lieu de 4, et 22 erreurs au lieu de 15. Avec mistral-nemo, la consigne renforcée ajoute des refus (jeux vus) | mistral-nemo reste par défaut, le temps de corriger le détecteur de refus |
| 04/12/2026 | Détecteur de refus strict : la phrase imposée seule, pas ses reformulations | pas de jeu neuf : corrige le comptage, et la page n'affiche plus comme un refus un « non » tiré du silence des documents | retenu |
| 04/12/2026 | ministral-3 8B et la consigne renforcée par défaut, avec la prudence « couverture » (un second échange juge si la phrase citée justifie la réponse pour le cas posé) | 195 questions neuves sur 205 fiches : 4 erreurs au lieu de 53 (comptage automatique ; 5 après relecture), mais 45 réponses justes sur 113 au lieu de 79 | retenu ; `RAG_PRUDENCE=non` pour s'en passer |
| 04/12/2026 | Redemander une phrase d'appui quand le modèle n'en cite pas, puis la juger | pas mesuré sur le jeu neuf : sur les jeux vus, 13 réponses justes de plus sur 219, mais une erreur de plus | non retenu |
| 04/12/2026 | Garde-fou « autre cas » : réponse écartée quand la partie de fiche citée vise une autre fonction publique, un autre statut ou une autre année que la question | 195 questions neuves (fp-c2), après relecture : 10 erreurs au lieu de 12, 40 réponses correctes au lieu de 42 | retenu |
| 04/12/2026 | Réponse redemandée quand une question ouverte (« combien », « quand ») reçoit un « oui » ou un « non » | même jeu, après relecture : 4 erreurs ajoutées (dates fausses, réponses inventées), 1 retirée, et 2 disparues d'une passe à l'autre ; au total 11 erreurs et 40 réponses correctes. Le gain vu sur les jeux vus venait de réponses nouvelles comptées par mots-clés seulement | non retenu |
| 04/12/2026 | Consigne « calculs écrits », avec les calculs refaits par le code ; consigne « question ouverte » pour toutes les questions | pas mesuré sur le jeu neuf : sur les 663 questions vues, « calculs écrits » retire 5 erreurs mais 14 réponses justes, le code ne trouve aucun calcul faux de plus ; « question ouverte » ajoute 12 erreurs | non retenus |
| 04/12/2026 | Comparaisons faites par le code (« 5 mois < 6 mois ») données au juge | pas mesuré sur le jeu neuf : sur les jeux vus, 2 erreurs de moins et 1 réponse juste de plus, avec des écarts dans les deux sens ; le juge accepte encore une note de 4 sur 20 traitée comme au-dessus d'un seuil de 5, la comparaison sous les yeux | non retenu |
| 06/12/2026 | Contrôle des valeurs : réponse écartée quand une date ou une valeur chiffrée ne se retrouve ni dans la question ni dans les documents, et que le code ne sait pas la recalculer | 197 questions neuves centrées sur les calculs (fp-c3), après relecture : 4 réponses écartées dans sa passe, toutes fausses ou inventées ; sur les mêmes réponses que la version précédente, 8 erreurs au lieu de 9, aucune correcte perdue ; d'une passe à l'autre, 9 erreurs de chaque côté | retenu |
| 10/12/2026 | Contrôle strict des valeurs : toute valeur calculée par le modèle (absente de la question et des documents) signalée ou écartée, même quand le code sait refaire le calcul | 193 questions neuves (fp-c4), après relecture, sur les mêmes réponses : `ecarter` retire 4 erreurs sur 13, mais 5 réponses correctes sur 38 ; `signaler` marque 10 réponses, dont 4 erreurs et 1 discutable | `signaler` retenu par défaut (choisi après la mesure) ; `ecarter` en option |
| 15/12/2026 | Recherche par le sens et par les mots, titres compris dans le vecteur du passage ; réponse affichée seulement si le juge dit « oui » à 70 % au moins | 113 questions neuves (fp-c5) : bon passage transmis 71/76 au lieu de 58/76, 47 réponses justes au lieu de 37 ; après relecture, aucune erreur sur 47 réponses affichées au lieu d'une sur 38 | retenu |

## Erreurs relevées jusqu'au 10 décembre 2026

Relevé des versions précédentes ; « le dernier jeu neuf » est ici fp-c4.

Les erreurs que la prudence laisse passer, sur les jeux neufs et sur les
jeux vus, après relecture :

- **Des calculs, des dates et des comparaisons** : 7 des 8 réponses
  fausses du dernier jeu neuf, 6 des 7 du précédent. Sur fp-c4 : 4
  semaines de congés reportables données « 20 jours » au lieu de 16 pour un
  agent à 4 jours par semaine ; 5 représentants du personnel, puis 4,
  annoncés pour 87 agents au lieu de 3 ; une indemnité de départ comptée sur 24
  années au lieu de 19 ; la date de réception d'une décision donnée au lieu
  du premier jour du mois suivant ; deux conditions de ressources lues
  comme cumulatives, quand l'une suffit. L'avertissement sur les valeurs
  calculées n'en marque que 3 sur 7. Sur fp-c3 : le début du 19e mois après une entrée le
  1er septembre 2026 donné « 1er avril 2028 » au lieu du 1er mars ; une
  date décalée d'un mois de la même façon ; 7 × 1,25 % donnés « 7,5 % » au
  lieu de 8,75 % ; 60 % de 15 jours donnés « 4 jours » au lieu de 9 ;
  22 semaines et 32 jours donnés « 156 jours » au lieu de 186 ; un apprenti de 20 ans
  traité comme au-delà d'une limite d'âge qu'il n'atteint pas. Le contrôle
  des valeurs ne les voit pas : chaque nombre de la réponse se retrouve à
  partir de ceux de la question et de la fiche, c'est le raisonnement qui
  est faux. Sur les jeux précédents : 60 ans moins le tiers de 18 ans
  donnés « 52 ans » au lieu de 54 (que le contrôle écarte désormais) ;
  5 mois d'ancienneté comptés « supérieurs à 6 mois » ; une note de 4 sur
  20 jugée non éliminatoire, quand la règle citée élimine sous 5.
- **La règle d'un autre cas** : le délai de réponse à un congé de
  formation (30 jours) appliqué à un congé de transition professionnelle
  (2 mois) ; la durée d'assurance de la catégorie sédentaire donnée pour un
  emploi en catégorie active ; le plafond de prime d'un autre corps
  appliqué à un adjoint administratif ; la durée de validité d'une liste
  d'aptitude de concours appliquée aux emplois réservés ; le délai de l'agent qui reçoit un don de
  jours appliqué à celui qui donne ; le taux de cotisation salariale donné pour
  celui de l'employeur ; un délai pris au contrôle des départs vers le
  privé ; la règle des fonctionnaires appliquée à un contractuel (le
  garde-fou « autre cas » ne lit le statut que dans les titres des parties
  d'une fiche, pas dans son titre) ; sur les jeux vus, la règle des emplois
  sédentaires pour un égoutier. Le garde-fou écarte désormais la visite de
  l'État donnée à un infirmier hospitalier, ou la règle de 2027 appliquée à
  un décès d'octobre 2026.
- **Un « oui » ou un « non » tiré du silence ou d'une lecture partielle** :
  un « non » pour l'envoi des bulletins de paie par courriel, dont les
  fiches ne parlent pas ; un « oui » au report de la limite d'âge pour un
  agent en congé de longue maladie, que la fiche exclut ; un « non » pour
  le service civique, dont la fiche ne parle pas ; un
  « oui » tiré d'« emploi différent » pour un autre établissement ; le
  délai général de 15 jours donné quand la personne aidée est décédée, cas
  où la fiche le ramène à 8 ;
  « vous ne pouvez pas changer de médiateur », que la fiche ne dit pas ; le rachat
  d'études faites en Espagne refusé, quand la fiche ouvre ce rachat aux
  études faites dans l'Union européenne.
- **Des réponses qui se contredisent** : une première phrase fausse, puis
  la bonne règle (« la naissance ne donne pas droit à des jours
  d'absence », puis les trois jours). Le juge s'arrête à la règle citée.

Le juge est le même petit modèle que celui qui répond : il refait mal les
calculs, et accepte une réponse dès que la phrase citée est la bonne, même
quand la réponse en tire autre chose.
