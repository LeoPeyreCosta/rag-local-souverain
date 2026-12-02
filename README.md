# RAG local souverain

[![Tests](https://github.com/LeoPeyreCosta/rag-local-souverain/actions/workflows/tests.yml/badge.svg)](https://github.com/LeoPeyreCosta/rag-local-souverain/actions/workflows/tests.yml)

**Interroger ses documents internes avec un modèle de langue qui tourne
entièrement sur sa machine, depuis une page web ou en ligne de commande.**

Cas d'usage : un service (mairie, établissement de santé, cabinet, PME) veut
poser des questions en langage courant sur ses procédures internes, notes de
service et guides, **sans envoyer ces documents dans le cloud**. Le programme
retrouve les passages utiles (RAG : *retrieval-augmented generation*) et les
donne à un modèle local, qui rédige la réponse en s'appuyant sur eux
seulement.

**En bref**

- **Mesuré** sur 204 questions d'agents : 158 sur 8 documents fictifs d'une
  commune, 46 sur 37 vraies fiches de service-public.gouv.fr pour les agents
  publics. 151 questions ont leur réponse dans les documents, 53 non. Chaque
  jeu de contrôle a été versé avant la modification qu'il mesure.
- **Ce qui a changé** : le modèle de langue est passé de mistral 7B à
  mistral-nemo 12B, qui invente beaucoup moins quand la réponse n'est pas
  dans les documents. Sur les deux derniers jeux de contrôle, mesurés une
  seule fois : **1 réponse inventée sur 20** au lieu de 11. En contrepartie,
  36 réponses justes sur 46 au lieu de 42 : le modèle refuse plus souvent
  quand la réponse est là, et la page affiche alors les passages consultés.
- **Ensemble des jeux, version actuelle** : 129 réponses justes sur 151,
  2 réponses inventées sur 53 ; la phrase qui appuie la réponse est
  retrouvée dans les documents pour 122 réponses justes sur 129. Environ
  1,5 à 2 secondes par question sur une RTX 3080, vérification comprise.
- **Lancer** : `pip install -e .`, `ollama pull mistral-nemo`, `ollama pull
  bge-m3`, puis `rag-local serveur --documents corpus/documents`, ouvrir
  http://127.0.0.1:8000 et cliquer « Mettre à jour l'index »
  ([Installation](#installation)).
- **Limites** : questions écrites par l'auteur ; le modèle refuse environ
  une question sur six dont la réponse est pourtant dans les documents,
  surtout quand il faut appliquer une règle à un cas ; il confond parfois
  les règles en vigueur et celles de l'an prochain, et lit mal un tableau
  ([Limites](#limites)).
- **Accessibilité** : page vérifiée au clavier, dans l'arbre
  d'accessibilité et critère RGAA par critère ; ni audit ni essai au lecteur
  d'écran pour l'instant ([ACCESSIBILITE.md](ACCESSIBILITE.md)).

## Exemple (réponses réelles)

Sur le corpus d'évaluation (huit documents internes d'une commune fictive),
avec mistral-nemo et bge-m3 :

```text
Question : Combien de jours de télétravail par semaine pour un temps plein ?
Réponse  : Le télétravail est limité à deux jours par semaine pour un
           agent à temps complet.                                       (0,3 s)
Appui    : « Le télétravail est limité à deux jours par semaine pour un
           agent à temps complet » (03-charte-teletravail.md)

Question : Quel est le montant de la prime de Noël ?
Réponse  : Je ne trouve pas cette information dans les documents.       (0,4 s)

Question : Combien de jours de congé pour le mariage de mon frère ?
Réponse  : Je ne trouve pas cette information dans les documents.       (0,4 s)
```

Les documents ne prévoient rien pour le mariage d'un frère, seulement pour
celui de l'agent. L'ancienne version (mistral 7B) répondait « Cinq jours
ouvrables », en citant « Mariage ou PACS de l'agent : cinq jours
ouvrables » : une phrase réelle, qui ne répond pas à la question. C'est
l'erreur que le changement de modèle a fait presque disparaître (voir
l'évaluation). Quand une réponse est donnée, la phrase qui l'appuie reste
affichée : c'est elle qui rend la vérification rapide.

Dans la page web, la réponse s'écrit au fil de l'eau ; la phrase qui
l'appuie s'affiche dessous et est surlignée dans son passage, déplié
automatiquement. Une réponse sans appui retrouvé est signalée « non
vérifiée », un refus est affiché comme tel. La page liste aussi les
documents, permet d'en ajouter et de mettre l'index à jour.

![Page web : la question, la réponse, la phrase qui l'appuie, puis les passages consultés, le premier déplié avec cette phrase surlignée ; à droite, les documents et la mise à jour de l'index](captures/interface.png)

## Fonctionnement

```text
  Page web (HTML, CSS, JS sans bibliothèque)        Ligne de commande
        │  question                                        │
        ▼                                                  ▼
  API FastAPI (127.0.0.1:8000) ─────────────── rag_local ────────────────
        │
        ├─► vecteur de la question ──► Ollama (bge-m3)        [GPU local]
        │
        ├─► 4 passages les plus proches dans l'index (index.json, cosinus)
        │
        ├─► consigne + passages + question ──► Ollama (mistral-nemo) [GPU local]
        │
        └─► « recopie la phrase qui justifie ta réponse » ──► Ollama (mistral-nemo)
              puis le code cherche cette citation dans les 4 passages
                                                     │
          réponse en flux NDJSON : passages, texte, appui (trouvé ?), fin (refus ?)

  ── Tout le trafic reste sur la machine (127.0.0.1:11434 et 127.0.0.1:8000). ──
```

- **Index incrémental.** Chaque document est découpé en passages d'environ
  500 caractères qui se chevauchent. L'index garde l'empreinte de chaque
  document : une mise à jour ne recalcule que les documents nouveaux ou
  modifiés.
- **Les sources viennent de la recherche, pas du modèle.** Un petit modèle
  local numérote mal ses références ; le programme affiche
  donc lui-même les passages consultés, dans l'ordre de la recherche.
- **Un refus reconnaissable.** Quand les extraits ne contiennent pas la
  réponse, la consigne impose une phrase fixe (« Je ne trouve pas cette
  information dans les documents. »), que le code reconnaît, ainsi que ses
  reformulations courantes.
- **Une phrase des documents à l'appui de chaque réponse.** Une fois la
  réponse écrite, le modèle doit recopier la phrase des passages qui la
  justifie. Le code la cherche dans les passages, mot à mot, à quelques
  différences près (ressemblance d'au moins 0,8, au moins 4 mots) : le
  modèle recopie rarement à la lettre. Une citation qui assemble des
  phrases non contiguës d'un même passage est vérifiée phrase par phrase.
  Retrouvée, c'est **le texte du document** qui est affiché et surligné
  dans son passage, pas la copie du modèle (une citation où le modèle a
  écrit « 110 euros » au lieu de « 90 euros » montre bien « 90 euros »).
  Introuvable, la réponse est signalée comme non vérifiée. La demande est
  posée à la suite de la réponse, dans le même échange : Ollama réutilise
  les passages déjà lus (0,01 s de lecture au lieu de 0,2 s mesurées dans
  un échange séparé). Une citation retrouvée prouve que la phrase existe,
  pas que la réponse en découle (voir l'évaluation).
- **Un contrôle des mots de la question, en essai, désactivé par défaut**
  (`RAG_CONTROLE_MOTS=1` pour l'activer) : il signale une réponse dont le
  passage cité ne parle pas de ce que demande la question. Mesuré sur un
  jeu neuf, il signale trop de réponses justes pour être activé d'office
  (voir l'évaluation).

## Souveraineté : les garanties

- **Aucun appel externe.** Le programme ne parle qu'au serveur Ollama
  (`http://127.0.0.1:11434`), et la page ne charge aucune ressource
  extérieure (pas de police, de bibliothèque ni de statistique en ligne ;
  un test le vérifie).
- **Fonctionne hors ligne.** Une fois les modèles téléchargés, l'indexation
  et les questions n'ont pas besoin d'Internet. Pour le vérifier : couper le
  réseau et poser une question ; ou surveiller le trafic (pare-feu,
  Wireshark).
- **Accès local par défaut.** Le serveur web écoute sur `127.0.0.1` :
  seule la machine elle-même y accède. Il n'y a pas d'authentification ;
  l'ouvrir au réseau (`--hote 0.0.0.0`) donne accès aux documents à toute
  personne qui atteint la machine, et le programme le rappelle au démarrage.
- **Les données restent chez soi.** Documents, index et réponses ne sont
  écrits que sur le disque local ; le `.gitignore` exclut `docs/` et
  `index.json`, qui contient le texte des documents.

## Évaluation

Deux corpus, avec des questions d'agents annotées :

- **fictif** : huit documents internes d'une commune (accueil des agents,
  frais de déplacement, télétravail, congés, sécurité informatique, accueil
  du public, protection des données, plan canicule), voir
  [`corpus/README.md`](corpus/README.md) ;
- **réel** : 37 fiches pratiques de service-public.gouv.fr sur les congés et
  les conditions de travail dans la fonction publique (DILA, Licence
  Ouverte), voir [`corpus/service-public/README.md`](corpus/service-public/README.md).
  1 829 passages au lieu de 33, des règles qui diffèrent selon la fonction
  publique (État, territoriale, hospitalière), et deux versions des mêmes
  règles : celles de 2026 et celles qui s'appliquent à partir du 1er janvier
  2027.

Pour chaque question, on mesure :

- **la recherche** : le passage qui contient la réponse arrive-t-il en tête,
  ou au moins parmi les 4 passages donnés au modèle ?
- **la réponse** : juste, refus à tort (« je ne trouve pas » alors que
  l'information est là), ou fausse ; et pour les questions dont la réponse
  n'est **pas** dans les documents : refus correct, ou réponse inventée ;
- **l'appui** : pour une réponse juste, une phrase des passages a-t-elle été
  retrouvée, et contient-elle la preuve annotée ? Une réponse fausse ou
  inventée est-elle signalée « non vérifiée » ?

Quatre jeux de questions : `developpement/` (40 questions, dont 6 sans
réponse) a servi à la mise au point ; `controle/` (21 questions, dont 5 sans
réponse) a été écrit et versé après le gel du code (commit `ca44386`) ;
`controle-2/` (27 questions, dont 6 sans réponse), sur des faits qu'aucune
autre question n'interroge, a été versé (commit `036aaf6`) avant d'écrire la
vérification par citation et avant toute mesure ; `controle-3/` (34
questions, dont 12 sans réponse) a été versé (commit `4347ba6`) avant
d'écrire le contrôle des mots et avant toute mesure, puis mesuré une seule
fois. Ses questions avec réponse portent sur des faits qu'aucune autre
question n'interroge, et la plupart de ses questions sans réponse frôlent un
fait présent. `controle-4/` (36 questions, dont 12 sans réponse, commit
`e557ba8`) et le contrôle du corpus réel (30 questions, dont 8 sans
réponse, commit `ed1d919`) ont été versés avant le changement de modèle de
langue et de consigne, puis mesurés une seule fois (code gelé au commit
`8b66640`). Modèles rechargés avant chaque jeu.

### Modèle de langue : mistral-nemo 12B à la place de mistral 7B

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
| **Version actuelle (mistral-nemo 12B)** | 20/24, 0/12 | 16/22, 1/8 | 36/46, **1/20** |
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

### Ce que le corpus réel a montré

Version actuelle sur le contrôle du corpus réel : 16 réponses justes sur 22,
4 refus à tort, 2 réponses fausses, 1 inventée sur 8. Les erreurs sont
celles qu'on attendait d'une vraie base documentaire :

- **Deux versions des mêmes règles** : « Mon partenaire de Pacs est décédé
  en octobre 2026 et je suis fonctionnaire de l'État » donne 5 jours (la
  règle de 2027) au lieu de 2. La date d'application n'est écrite qu'en
  tête de la fiche ; une fois la fiche découpée, le passage ne dit plus
  quand il s'applique.
- **Un tableau mal lu** : 6 jours de congé pris hors saison donnent 1 jour
  de fractionnement (tableau « 5, 6 ou 7 : 1 ; 8 et plus : 2 ») ; les deux
  modèles répondent 2.
- **Une recherche manquée** : « Les jours d'absence pour enfant malade
  non utilisés peuvent-ils être reportés ? » ; la phrase « Aucun report
  n'est possible d'une année sur l'autre » arrive 53e sur 1 829 passages,
  noyée parmi ceux qui parlent du report des congés annuels.
- **La réponse inventée** : « À partir de 2027, combien de jours d'absence
  pour le mariage de mon fils ? » → 5 jours ; la fiche ne parle que du
  mariage de l'agent. mistral 7B fait la même erreur.

Recherche sur le corpus réel (bge-m3) : bon passage parmi les 4 premiers
pour 32 questions sur 34 (12/12 en mise au point, 20/22 au contrôle),
contre 117 sur 117 sur le corpus fictif.

### Fil des titres en tête des passages (essai, désactivé par défaut)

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

### Réponses avec mistral 7B (version précédente)

Les tableaux qui suivent, jusqu'au contrôle des mots, portent sur la
version précédente (mistral 7B, consigne précédente), mesurée sur le corpus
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

### Vérification par citation (mistral 7B, bge-m3)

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

### Contrôle des mots de la question (essai, désactivé par défaut)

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

## Accessibilité

La page vise les règles d'accessibilité attendues d'un service public
(RGAA) :

- lien d'évitement vers la question, structure de titres sans saut,
  étiquette visible pour chaque champ, utilisation complète au clavier et
  focus visible ;
- erreurs de saisie écrites sous le champ concerné et reliées à lui ; une
  panne du serveur s'affiche à la place de la réponse ;
- la réponse est annoncée aux lecteurs d'écran une fois complète, et non
  morceau par morceau pendant qu'elle s'écrit, avec la phrase qui l'appuie
  ou l'avertissement « réponse non vérifiée » ; le surlignage n'est pas le
  seul signal (la phrase est aussi recopiée en toutes lettres sous la
  réponse) ;
- contrastes d'au moins 4,5:1 pour le texte et 3:1 pour les bordures, en
  thème clair comme en thème sombre (suivi des préférences du système) ;
  lecture possible sur 320 px de large.

Deux niveaux de vérification : des tests unitaires, lancés à chaque envoi
([`tests/test_accessibilite.py`](tests/test_accessibilite.py) : structure,
étiquettes, références ARIA, contrastes calculés), et un script qui pilote
la page dans Edge
([`outils/audit_accessibilite.py`](outils/audit_accessibilite.py) : axe-core,
parcours au clavier, cas d'erreur, 320 px, espacement du texte). Le script
réussit ses 17 vérifications. Sur la version précédente de la page, il n'en
réussissait que 9, alors qu'axe-core n'y relevait aucune violation : les
défauts étaient dans les parcours (erreurs, panne, noms de boutons
identiques), et ils sont corrigés.

Le détail, critère RGAA par critère, et ce qui reste à faire (essai avec un
lecteur d'écran, contraste élevé de Windows, validateur du W3C) sont dans
[ACCESSIBILITE.md](ACCESSIBILITE.md). Ce n'est pas un audit : il n'y a pas
de déclaration de conformité.

## Installation

Prérequis : Python 3.10 ou plus récent, [Ollama](https://ollama.com).

```sh
git clone https://github.com/LeoPeyreCosta/rag-local-souverain.git
cd rag-local-souverain
python -m pip install -e .
ollama pull mistral-nemo   # modèle de langue (7,1 Go)
ollama pull bge-m3      # embeddings multilingues (1,2 Go)
rag-local verifier
```

## Utilisation

```sh
# Interface web : http://127.0.0.1:8000
rag-local serveur

# En ligne de commande : déposer ses documents (.txt, .md, .pdf) dans docs/, puis
rag-local indexer
rag-local demander "Combien de jours de congés pour un mariage ?"

# Essayer sur le corpus d'exemple
rag-local serveur --documents corpus/documents

# Mesurer la recherche, les réponses, leur appui et le contrôle des mots
rag-local evaluer --questions corpus/controle-4/questions.jsonl --embeddings bge-m3 --details
# Sur le corpus réel
rag-local evaluer --embeddings bge-m3 --documents-evaluation corpus/service-public/documents   --questions corpus/service-public/questions/controle.jsonl
# Avec mistral 7B, pour comparer
LLM_MODEL=mistral rag-local evaluer --questions corpus/controle-4/questions.jsonl --embeddings bge-m3
rag-local evaluer --questions corpus/controle-3/questions.jsonl --sans-appui   # sans la citation
# Plusieurs jeux à la fois, et le contrôle seul sur les questions déplacées
rag-local evaluer --embeddings bge-m3 --sans-reponses   --questions corpus/developpement/questions.jsonl,corpus/controle/questions.jsonl,corpus/controle-2/questions.jsonl   --deplacees corpus/developpement/deplacees.jsonl
```

Réglages par variables d'environnement : `LLM_MODEL` (défaut `mistral-nemo` ;
`mistral` pour le modèle 7B, plus léger mais qui invente davantage),
`EMBED_MODEL` (défaut `bge-m3`), `OLLAMA_URL`, `RAG_DOCUMENTS`, `RAG_INDEX`,
`RAG_CONTROLE_MOTS` et `RAG_EN_TETES` (`1` pour activer le contrôle des mots
ou le fil des titres, deux essais qui n'ont pas tenu, voir l'évaluation).
Changer de modèle d'embeddings impose de réindexer ; le programme le signale.

## Stack

| Élément | Choix | Pourquoi |
|---|---|---|
| Serveur de modèles | Ollama | local, simple, tourne sur la carte graphique |
| Modèle de langue | mistral-nemo 12B (quantifié) | invente beaucoup moins que mistral 7B quand la réponse n'est pas dans les documents ; tient avec bge-m3 dans 10 Go de mémoire graphique |
| Embeddings | bge-m3 | multilingue ; voir l'évaluation |
| Recherche | Python pur (cosinus) | quelques milliers de passages : une base vectorielle n'apporte rien |
| API web | FastAPI, uvicorn | flux de réponse, dépôt de fichiers, peu de code |
| Page | HTML, CSS, JavaScript sans framework | rien à télécharger, rien à compiler, fonctionne hors ligne |
| Lecture PDF | pypdf | texte des PDF numériques |

## Quel matériel pour faire tourner ça ?

**La règle :** les modèles doivent tenir dans la mémoire de la carte
graphique. Ici, `mistral-nemo` 12B quantifié pèse environ 7,1 Go et `bge-m3`
1,2 Go : ensemble 8,3 Go, qui tiennent dans les 10 Go de la machine de test.
Avec une carte de 8 Go, `LLM_MODEL=mistral` (7B, 4,4 Go) tient, au prix de
plus de réponses inventées (voir l'évaluation).
Plus de mémoire permet des modèles plus gros ou plusieurs utilisateurs
simultanés.

| Usage | Matériel type | Mémoire | Prix indicatif | Ce que ça permet |
|---|---|---|---|---|
| Découverte | PC existant, sans carte graphique (16 Go de RAM) | — | 0 € | Fonctionne sur le processeur, mais nettement plus lent (non mesuré ici) |
| Poste individuel | RTX 3060 12 Go | 12 Go | carte ~300–350 € · PC complet ~900–1 200 € *(estimation)* | Modèles 7–12B à l'aise |
| Poste confortable | RTX 5060 Ti 16 Go | 16 Go | carte ~450–600 € · PC complet ~1 100–1 500 € *(estimation)* | Modèles 7–14B |
| **Machine de test** | **RTX 3080 10 Go** | 10 Go | — | **Mesuré : environ 0,7 à 0,9 s par question, plus 0,9 s pour la citation** (mistral-nemo 12B, réponses courtes) |
| Petite équipe | RTX 3090 24 Go d'occasion | 24 Go | carte ~800–1 200 € d'occasion, très variable | Modèles 14–32B, plusieurs utilisateurs (avec un serveur adapté comme vLLM) |
| Alternative silencieuse | Mac mini M4 Pro 48 Go | 48 Go unifiée | ~2 900–3 200 € | Gros modèles, faible consommation (non testé ici) |

Au-delà (service pour toute une structure, dizaines d'utilisateurs) :
serveur équipé de cartes professionnelles, sur devis.

> **Prix relevés mi-novembre 2026** chez des revendeurs français. Le marché
> est tendu (pénurie de mémoire en 2026) : les prix varient fortement, à
> revérifier avant tout achat. Les prix de PC complets sont des estimations,
> pas des relevés.

## Limites

- **Des refus quand la réponse est là** : avec mistral-nemo, environ une
  question sur six dont la réponse est dans les documents reçoit « Je ne
  trouve pas cette information » (8 sur 46 sur les jeux neufs), surtout
  quand il faut appliquer une règle à un cas. La page montre alors les
  passages consultés.
- **Des réponses encore inventées, plus rares** : 2 sur 53 questions sans
  réponse avec mistral-nemo (22 sur 53 avec mistral 7B). La vérification
  par citation en signale peu : elle montre la phrase sur laquelle la
  réponse s'appuie, que l'agent doit lire. Le contrôle des mots et le fil
  des titres essayés n'ont pas tenu (voir l'évaluation).
- **Les dates d'application** : quand une base contient l'ancienne et la
  nouvelle version d'une règle, le modèle peut appliquer la mauvaise ; un
  passage découpé ne dit plus à quelle période il se rapporte.
- **Tableaux et calculs** fragiles (jours de fractionnement, plafond
  annuel d'une indemnité).
- **Questions écrites par l'auteur**, sur deux corpus de taille modeste :
  8 documents fictifs et 37 fiches réelles (1 829 passages). Une base plus
  grande aura plus de passages proches à départager.
- **Deux modèles de langue mesurés**, de 7 et 12 milliards de paramètres ;
  un plus gros ferait sans doute moins d'erreurs, au prix du temps et de la
  mémoire.
- **Pas d'authentification ni de droits par document** : outil local pour
  un poste, pas un service partagé.
- **PDF** : seul le texte numérique est lu ; un document scanné doit d'abord
  passer par une reconnaissance de caractères.
- **Accessibilité** vérifiée mais pas auditée, et pas encore essayée avec
  un lecteur d'écran ([ACCESSIBILITE.md](ACCESSIBILITE.md)).

## Structure

```text
src/rag_local/
  config.py       réglages (variables d'environnement)
  documents.py    lecture des .txt, .md, .pdf et découpage en passages
  ollama.py       embeddings et réponse en flux via Ollama
  index.py        index incrémental, recherche par similarité cosinus
  reponse.py      consigne, refus reconnu, recherche, réponse, citation retrouvée,
                  contrôle des mots de la question
  web.py          API FastAPI
  static/         page HTML, CSS, JavaScript
  evaluation.py   mesure de la recherche, des réponses et de leur appui
  __main__.py     ligne de commande rag-local
tests/            tests unitaires, API et accessibilité (sans GPU ni Ollama)
outils/           vérification d'accessibilité dans le navigateur, conversion
                  des fiches de service-public.gouv.fr
corpus/           documents fictifs, fiches réelles, questions annotées, guide
docs/             vos documents (non versionnés)
ACCESSIBILITE.md  ce qui a été vérifié, critère RGAA par critère, et ce qui reste
```

## Tests et qualité

```sh
python -m pip install -e ".[dev]"
python -m pytest --cov
```

88 tests, sans GPU ni réseau : un faux client remplace Ollama. Ils couvrent
l'index incrémental, le découpage (avec ou sans fil des titres), la
conversion des fiches de service-public.gouv.fr, la recherche, la
reconnaissance du refus, la
recherche de la citation (recopie imparfaite, phrases non contiguës,
citation introuvable ou illisible), le contrôle des mots (mots absents,
expression inventée par le modèle, réponse illisible, désactivé par
défaut), les mesures, l'API web
(flux de réponse, dépôt de fichiers, noms de fichiers assainis),
l'accessibilité de la page, la ligne de commande, et le contrat avec Ollama
(requêtes d'embeddings par lots, lecture du flux de réponse, réponse
contrainte par un schéma JSON, erreur signalée en cours de flux). La CI (Python 3.10 à 3.13) exécute aussi une
analyse statique (pyflakes), une vérification des types (mypy) et exige au
moins 85 % de couverture (96 % aujourd'hui).

## Projets liés

Quatre outils d'IA locale, construits et évalués de la même façon (corpus
fictifs annotés, corpus de contrôle versé avant la mesure) :

- [pseudonymisation-locale](https://github.com/LeoPeyreCosta/pseudonymisation-locale) :
  masquer les données personnelles d'un document ;
- [tri-demandes-local](https://github.com/LeoPeyreCosta/tri-demandes-local) :
  orienter les demandes d'usagers d'une mairie et repérer les urgences ;
- [compte-rendu-local](https://github.com/LeoPeyreCosta/compte-rendu-local) :
  transcrire une réunion et en rédiger le compte rendu ;
- rag-local-souverain (ce dépôt).

## Licence

MIT
