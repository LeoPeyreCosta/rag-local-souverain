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

- **Résultats** (version actuelle : ministral-3 8B, bge-m3, recherche par le
  sens et par les mots, prudence), sur 113 questions neuves posées à 205
  vraies fiches de service-public.gouv.fr, mesurées une seule fois :
  **47 réponses justes sur 76** questions qui ont leur réponse dans les
  fiches (37 pour la version précédente, sur les mêmes questions) et
  **aucune réponse inventée sur 37** questions sans réponse.
  Relues une à une, les 47 réponses affichées sont 45 correctes et 2
  discutables, aucune fausse. Ce n'est pas une garantie : sur si peu de
  réponses, le vrai taux d'erreur peut aller jusqu'à 6 % environ.
- **Le point faible : les calculs.** Ce jeu en compte peu (12 questions).
  Sur les deux jeux précédents, où la moitié des questions qui ont une
  réponse demandent un calcul, une date ou une comparaison, l'outil laisse
  encore passer 21 erreurs pour 87 réponses justes (390 questions, jeux déjà
  vus ; 25 pour 73 avec la version précédente). Une valeur calculée par le
  modèle est affichée avec un avertissement ([Résultats](#résultats)).
- **La prudence.** Avant d'afficher une réponse, le programme vérifie que
  la phrase citée existe dans les documents, qu'elle vise le même cas que la
  question (fonction publique, statut, année), que les dates et les valeurs
  se retrouvent ou se recalculent, puis demande au modèle si cette phrase
  justifie la réponse. Sinon il affiche « Je ne trouve pas », la raison et
  les passages lus.
- **Mesuré** sur trois corpus et 1 361 questions annotées. Chaque jeu de
  contrôle est écrit à l'aveugle, versé dans le dépôt avant le commit du
  changement qu'il mesure, puis mesuré une seule fois. Les versions
  précédentes et les essais non retenus sont dans
  [HISTORIQUE.md](HISTORIQUE.md).
- **Temps** : 2,3 secondes par question en moyenne sur une RTX 3080,
  vérification comprise ; moins de 3,7 s pour neuf questions sur dix.
- **Lancer** : `pip install -e .`, `ollama pull ministral-3:8b`, `ollama
  pull bge-m3`, puis `rag-local serveur --documents corpus/documents`,
  ouvrir http://127.0.0.1:8000 et cliquer « Mettre à jour l'index »
  ([Installation](#installation)).
- **Limites** : l'outil se tait encore pour plus d'une question sur trois
  qui a sa réponse dans les fiches ; les questions sont écrites pour le
  projet ([Limites](#limites)).
- **Accessibilité** : page vérifiée au clavier, dans l'arbre
  d'accessibilité et critère RGAA par critère ; ni audit ni essai au lecteur
  d'écran pour l'instant ([ACCESSIBILITE.md](ACCESSIBILITE.md)).

## Exemple (réponses réelles)

Sur le corpus d'évaluation (huit documents internes d'une commune fictive),
avec la version actuelle (ministral-3 8B, bge-m3, prudence « couverture » ;
réponses obtenues à nouveau le 15 décembre 2026) :

```text
Question : Combien de jours de télétravail par semaine pour un temps plein ?
Réponse  : Pour un agent à temps complet, le télétravail est limité à deux
           jours par semaine. Ce nombre est fixé dans l'arrêté individuel
           et ne peut pas dépasser cette limite.
Appui    : « Le télétravail est limité à deux jours par semaine pour un
           agent à temps complet » (03-charte-teletravail.md › Charte du
           télétravail › Combien de jours)

Question : Combien de jours de congé pour le mariage de mon frère ?
Réponse  : Je ne trouve pas cette information dans les documents.

Question : Les personnes inscrites sur le registre canicule sont-elles
           prévenues par SMS du déclenchement du plan ?
Réponse  : Je ne trouve pas cette information dans les documents.
           Réponse du modèle écartée : la phrase citée par le modèle ne
           dit pas, pour votre cas, ce qu'affirmait sa réponse.
```

Les documents ne prévoient rien pour le mariage d'un frère, seulement pour
celui de l'agent : mistral 7B, le premier modèle essayé, répondait « Cinq
jours ouvrables », en citant une phrase réelle qui ne répond pas à la
question. Pour le registre canicule, le modèle avait écrit « Non, les
personnes inscrites ne sont pas prévenues par SMS […]. Le directeur du CCAS
informe uniquement les agents mobilisables par SMS » : le document dit
bien que les agents sont prévenus par SMS, mais rien de la façon dont les
personnes inscrites apprennent le déclenchement. Ce « non » tiré du
silence des documents est l'erreur la plus fréquente de ministral-3 8B ;
la prudence l'a écarté avant qu'il s'affiche.

Dans la page web, la réponse s'affiche une fois vérifiée ; la phrase qui
l'appuie s'affiche dessous, avec le document et la section d'où elle
vient, et est surlignée dans son passage. **Le texte que le modèle a lu
pour répondre est toujours affiché en entier**, sans clic, sous la
réponse : les 4 passages, chacun sous un titre qui nomme son document,
pour que l'agent vérifie la réponse avant de s'en servir. Une réponse que
la prudence écarte est remplacée par le refus, avec la raison (« la phrase
citée par le modèle ne dit pas, pour votre cas, ce qu'affirmait sa
réponse »). Un refus invite à lire les passages, car la réponse y est
souvent quand même (voir les [limites](#limites)). La page
liste aussi les documents, permet d'en ajouter et de mettre l'index à jour.
La commande `rag-local demander` donne de même, après chaque réponse ou
refus, le texte entier des passages lus.

![Page web : la question, la réponse, la phrase qui l'appuie, puis les quatre passages lus par le modèle, affichés en entier, la phrase d'appui surlignée dans le premier ; à droite, les documents et la mise à jour de l'index](captures/interface.png)

## Fonctionnement

```text
  Page web (HTML, CSS, JS sans bibliothèque)        Ligne de commande
        │  question                                        │
        ▼                                                  ▼
  API FastAPI (127.0.0.1:8000) ─────────────── rag_local ────────────────
        │
        ├─► vecteur de la question ──► Ollama (bge-m3)        [GPU local]
        │
        ├─► 4 passages les plus proches dans l'index (index.json) : par le sens
        │     (cosinus) et par les mots (BM25), titres des passages compris
        │
        ├─► consigne + passages + question ──► Ollama (ministral-3 8B) [GPU local]
        │
        ├─► « recopie la phrase qui justifie ta réponse » ──► Ollama (ministral-3 8B)
        │     puis le code cherche cette citation dans les 4 passages
        │
        └─► prudence : la phrase, avec les titres de sa section, justifie-t-elle
              la réponse pour ce cas ? ──► Ollama (ministral-3 8B, second échange)
              « oui » à 70 % au moins, sinon la réponse est écartée
                                                     │
          réponse en NDJSON : passages, vérification, texte (la réponse, ou le refus
          si elle est écartée), appui, fin (refus ? écartée, et pourquoi ?)

  ── Tout le trafic reste sur la machine (127.0.0.1:11434 et 127.0.0.1:8000). ──
```

- **Index incrémental.** Chaque document est découpé en passages d'environ
  500 caractères qui se chevauchent. L'index garde l'empreinte de chaque
  document : une mise à jour ne recalcule que les documents nouveaux ou
  modifiés.
- **Une recherche par le sens et par les mots.** Coupé à 500 caractères, un
  passage ne dit plus de quoi il parle (« Dans ce cas, le délai est de
  5 jours »). Son vecteur est donc calculé sur le passage précédé des titres
  de sa section, et les mots communs avec la question (score BM25, titres
  compris) s'ajoutent à la ressemblance de sens. Le modèle, lui, lit le
  passage tel quel. `RAG_RECHERCHE=sens` revient à la recherche d'avant,
  par le sens du passage seul (voir [HISTORIQUE.md](HISTORIQUE.md)).
- **Les sources viennent de la recherche, pas du modèle.** Un petit modèle
  local numérote mal ses références ; le programme affiche
  donc lui-même les passages consultés, dans l'ordre de la recherche, et
  en entier : exactement le texte transmis au modèle.
- **Un refus reconnaissable.** Quand les extraits ne contiennent pas la
  réponse, la consigne impose une phrase fixe (« Je ne trouve pas cette
  information dans les documents. »), que le code reconnaît, précédée d'au
  plus six mots. Une réponse qui dit seulement que « les extraits ne
  mentionnent pas » le cas n'est pas un refus : c'est souvent un « non »
  tiré du silence des documents, que la prudence écarte.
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
  les passages déjà lus au lieu de les relire. Une citation retrouvée prouve que la phrase existe,
  pas que la réponse en découle : d'où la prudence.
- **La prudence : mieux vaut se taire qu'inventer** (`RAG_PRUDENCE`,
  défaut `couverture`). Avant d'être montrée, une réponse est écartée si
  elle s'appuie sur le silence des extraits, si sa phrase d'appui n'est pas
  retrouvée, si cette phrase vient d'une partie de fiche qui vise un autre
  cas que la question (une autre fonction publique, un autre statut, une
  règle qui ne s'applique qu'à partir d'une année que la question
  n'atteint pas : une comparaison des titres, sans modèle), si une date ou
  une valeur chiffrée de la réponse (« 52 ans », « 26 janvier 2027 ») ne se
  retrouve ni dans la question ni dans les documents lus et que le code ne
  sait pas la recalculer à partir de la question et de la phrase citée
  (une ou deux opérations, une date plus ou moins une durée : sans modèle
  non plus), ou si un second échange avec le modèle, le juge, dit que
  cette phrase ne la justifie pas pour le cas posé. Le juge lit la question, la
  réponse, la phrase et les titres de la section où elle se trouve (ils
  disent souvent à quelle fonction publique ou à quelle année elle
  s'applique) ; il écrit d'abord ce qu'affirme la réponse et ce que dit la
  phrase, refait les calculs, et n'accepte un « non » que si la phrase
  énonce l'interdiction ou l'exclusion. Son « oui » ne compte que s'il en
  est assez sûr : Ollama donne la probabilité de chaque mot écrit, et il
  faut au moins 70 % pour « oui » face à « non » (`RAG_SEUIL_JUGE`, défaut
  `0.7` ; plus haut, moins d'erreurs et plus de refus). Une réponse écartée n'est jamais
  affichée, même un instant : la page montre le refus, la raison, et les
  passages lus, où la réponse se trouve parfois. Le prix : des réponses
  justes écartées, et 1,3 à 1,5 s de plus pour chaque réponse jugée (0,4 à
  0,6 s de plus par question, en moyenne).
  `RAG_PRUDENCE=appui` se passe du juge, `RAG_PRUDENCE=non` revient au
  fonctionnement sans garde-fou.
- **Un avertissement sur les valeurs calculées par le modèle**
  (`RAG_VALEURS_CALCULEES`, défaut `signaler`) : une date ou une valeur
  chiffrée de la réponse qui ne figure ni dans la question ni dans les
  documents lus a été calculée par le modèle, même quand le code sait
  refaire le calcul (il peut partir de la mauvaise règle). La réponse est
  affichée avec un avertissement : « la réponse donne une valeur calculée
  par le modèle (…) : les documents ne la donnent pas telle quelle.
  Refaites le calcul à partir de la phrase citée avant de vous en
  servir. » Sur fp-c4, jeu centré sur les calculs, 10 des 56 réponses
  affichées en portaient un : 4 erreurs, 1 discutable et 5 correctes. `ecarter` remplace
  ces réponses par le refus, avec la raison et les passages : 4 erreurs
  de moins, mais 5 réponses correctes perdues ; `accepter` s'en tient au
  calcul refait par le code, sans avertissement (voir
  [Résultats](#résultats)).
- **Un contrôle des mots de la question, en essai, désactivé par défaut**
  (`RAG_CONTROLE_MOTS=1` pour l'activer) : il signale une réponse dont le
  passage cité ne parle pas de ce que demande la question. Mesuré sur un
  jeu neuf, il signale trop de réponses justes pour être activé d'office
  (voir [HISTORIQUE.md](HISTORIQUE.md)).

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

## Résultats

Version mesurée : commit `f226899` (15 décembre 2026), ministral-3 8B et
bge-m3 sur une RTX 3080 de 10 Go
([matériel](#quel-matériel-pour-faire-tourner-ça-)). Réglages par défaut :
recherche combinée, prudence « couverture », seuil du juge à 0,7, valeurs
calculées signalées.

**Sur le dernier jeu neuf** `fp-c5` : 113 questions sur les 205 fiches
réelles, écrites à la lecture des fiches seules, versées dans le dépôt
(`c09b903`) avant le commit du code qu'elles mesurent, puis passées une
seule fois dans chacune des deux versions. Comptage automatique :

| Configuration | Bon passage transmis | Réponses justes | Refus à tort | Réponses fausses | Réponses inventées | Temps par question |
|---|---|---|---|---|---|---|
| Version précédente (10 décembre) | 58/76 | 37/76 | 39 | 0 | 1/37 | 2,0 s |
| **Version actuelle** | **71/76** | **47/76** | **29** | **0** | **0/37** | 2,3 s |

**Relues une à une**, fiche à l'appui, par un relecteur qui ne savait pas de
quelle version venait chaque réponse :

| Configuration | Réponses affichées | Correctes | Fausses | Inventées | Discutables |
|---|---|---|---|---|---|
| Version précédente | 38 | 34 | 0 | 1 | 3 |
| **Version actuelle** | **47** | **45** | **0** | **0** | **2** |

Les deux réponses discutables répondent juste à la question, puis ajoutent un
détail inexact. Aucune erreur sur 47 réponses n'est pas une garantie : sur si
peu de réponses, le vrai taux peut aller jusqu'à 6 % environ, et ce jeu ne
compte que 12 calculs.

Sans la prudence, la même passe aurait affiché 66 réponses justes sur 76 et
16 réponses fausses ou inventées (comptage automatique) : c'est le prix et
le gain de ce garde-fou.

**Sur les jeux précédents, déjà vus.** Ils ont servi au réglage : leurs
chiffres sont plus flatteurs que ceux d'un jeu neuf, et ne valent que pour
comparer les deux versions. Comptage automatique, réponses justes / erreurs
(fausses et inventées) :

| Jeux | Questions (avec réponse / sans) | Version précédente | Version actuelle |
|---|---|---|---|
| 10 petits jeux (documents fictifs, 37 fiches) | 219 / 91 | 151 / 5 | 145 / 5 |
| fp-c et fp-c2 (205 fiches) | 226 / 164 | 87 / 12 | 116 / 9 |
| fp-c3 et fp-c4 (205 fiches, calculs pour moitié) | 228 / 162 | 73 / 25 | 87 / 21 |
| **Ensemble** | **673 / 417** | **311 / 42** | **348 / 35** |

Le gain vient des grandes bases, où des dizaines de passages se
ressemblent. Sur les petits corpus, la version actuelle fait un peu moins
bien : le seuil du juge y écarte quelques réponses justes de plus, sans
retirer d'erreur.

**Les jeux neufs, un par un**, chacun mesuré une fois avec la version de son
époque, puis relu :

| Jeu neuf | Date | Réponses justes (comptage automatique) | Réponses affichées, relues | dont fausses ou inventées |
|---|---|---|---|---|
| fp-c | 4 décembre | 45/113 | 49 | 5 |
| fp-c2 | 4 décembre | 42/113 | 52 | 10 |
| fp-c3 (57 calculs) | 6 décembre | 32/115 | 42 | 9 |
| fp-c4 (56 calculs) | 10 décembre | 41/113 | 56 | 13 |
| **fp-c5** (12 calculs) | **15 décembre** | **47/76** | **47** | **0** |

Ces lignes ne se comparent pas entre elles : les questions et la version
changent de l'une à l'autre. Seule la mesure des deux versions sur fp-c5
dit ce qu'apporte le changement. Le détail de chaque mesure est dans
[HISTORIQUE.md](HISTORIQUE.md).

- **Refus à tort** : « Je ne trouve pas cette information » alors que la
  réponse est dans les documents ; une réponse que la prudence écarte compte
  comme un refus.
- **Réponses inventées** : réponses données à des questions dont la réponse
  n'est pas dans les documents.
- **Temps** : recherche, réponse, phrase d'appui et avis du juge.

### Erreurs restantes

Ce que la prudence laisse encore passer, d'après la relecture des cinq jeux
neufs (exemples relevés un par un dans
[HISTORIQUE.md](HISTORIQUE.md#erreurs-relevées-jusquau-10-décembre-2026)) :

- **Des calculs, des dates et des comparaisons**, la plupart des erreurs :
  4 semaines de congés données « 20 jours » au lieu de 16 pour un agent à
  4 jours par semaine ; le début du 19e mois décalé d'un mois. Chaque nombre
  se retrouve dans la question ou la fiche, c'est le raisonnement qui est
  faux, et aucun contrôle ne le voit.
- **La règle d'un autre cas** : le délai d'un congé de formation donné pour
  un congé de transition professionnelle ; la règle des fonctionnaires
  appliquée à un contractuel quand seul le titre de la fiche le précise.
- **Un « oui » ou un « non » tiré du silence** des documents ou d'une
  lecture partielle.
- **Des réponses qui se contredisent** : une première phrase fausse, puis la
  bonne règle.

Le juge est le même petit modèle que celui qui répond : il refait mal les
calculs, et peut accepter une réponse parce que la phrase citée est la
bonne, même quand la réponse en tire autre chose.

### Comment c'est mesuré

Trois corpus, 1 361 questions annotées :

- **fictif** : huit documents internes d'une commune (accueil des agents,
  congés, télétravail, sécurité informatique…), 33 passages, voir
  [`corpus/README.md`](corpus/README.md) ;
- **réel** : 37 fiches pratiques de service-public.gouv.fr sur les congés et
  les conditions de travail dans la fonction publique (DILA, Licence
  Ouverte), 1 829 passages, voir
  [`corpus/service-public/README.md`](corpus/service-public/README.md) ;
- **réel élargi** : 205 fiches pour les agents publics (dont les 37
  précédentes), 10 638 passages, voir
  [`corpus/fonction-publique/README.md`](corpus/fonction-publique/README.md).
  Les règles y diffèrent selon la fonction publique (État, territoriale,
  hospitalière), et celles de 2026 côtoient celles de 2027.

**La règle des jeux neufs.** Un jeu neuf est écrit par des rédacteurs qui ne
voient ni le code ni les résultats, versé dans le dépôt avant le commit du
changement qu'il mesure, puis mesuré une seule fois, code gelé. Le
changement est souvent mis au point en même temps, sur les jeux déjà vus :
l'ordre des commits garantit que le jeu n'a pas été retouché après coup, pas
que le changement a été écrit après lui. Une fois vu, il ne sert plus qu'à
la mise au point. Les modèles sont rechargés avant chaque jeu. Les
questions sans réponse frôlent souvent un fait présent (le mariage de son
fils, quand la fiche ne parle que du mariage de l'agent). La liste des 16
jeux est dans [HISTORIQUE.md](HISTORIQUE.md#les-jeux-de-questions).

**Un comptage indulgent, d'où une relecture.** Chaque question porte des
mots-clés : une réponse qui en contient un est comptée juste. C'est rapide
et reproductible, mais indulgent : « une prolongation d'un mois
supplémentaire, soit deux mois au total » passe pour juste parce qu'elle
contient « deux », alors que la fiche dit « prolongé de deux mois ». Les
réponses que la prudence laisse afficher sont donc relues une à une, fiche
à l'appui, et classées correctes, fausses, inventées ou discutables ; les
chiffres relus sont donnés à côté des chiffres automatiques, jamais à leur
place.

### Ce qui a été essayé

Une vingtaine d'essais, retenus ou non, chacun avec ses chiffres :
[tableau complet](HISTORIQUE.md#tous-les-essais-en-un-tableau).

- **Retenus** : bge-m3 à la place de nomic-embed-text ; ministral-3 8B, après
  mistral 7B et mistral-nemo 12B ; la phrase d'appui ; la prudence, ses
  garde-fous « autre cas » et « valeurs » ; la recherche par le sens et par
  les mots ; le seuil sur l'avis du juge.
- **Écartés, parce que la mesure ne suivait pas** : donner au modèle plus de
  texte autour de chaque passage, ou six passages au lieu de quatre ; lui
  faire citer avant de répondre ; reclasser les passages par le modèle ;
  lui redemander une réponse ; lui donner les comparaisons déjà faites.
- **Écarté puis repris** : la recherche par les mots et les titres, jugée
  inutile le 2 décembre sur 34 questions, gagnante le 15 sur plus de 700,
  sous une autre forme.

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
  ou l'avertissement « réponse non vérifiée », et celui d'une valeur
  calculée par le modèle s'il y en a une ; le surlignage n'est pas le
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
parcours au clavier, cas d'erreur, 320 px, espacement du texte). À sa
dernière exécution, le 27 novembre 2026, le script réussissait ses 17
vérifications ; sur la version précédente de la page, il n'en réussissait
que 9, alors qu'axe-core n'y relevait aucune violation : les défauts
étaient dans les parcours (erreurs, panne, noms de boutons identiques), et
ils ont été corrigés. La page a changé depuis (4 décembre) et le script
n'a pas été repassé.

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
ollama pull ministral-3:8b   # modèle de langue (6,0 Go)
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
# Une valeur calculée par le modèle est signalée par défaut ; pour écarter la réponse
rag-local demander --valeurs-calculees ecarter "Je travaille 4 jours par semaine : combien de jours puis-je reporter ?"

# Essayer sur le corpus d'exemple
rag-local serveur --documents corpus/documents

# Mesurer la recherche, les réponses, leur appui et le contrôle des mots
rag-local evaluer --questions corpus/controle-4/questions.jsonl --embeddings bge-m3 --details
# Sur le corpus réel
rag-local evaluer --embeddings bge-m3 --documents-evaluation corpus/service-public/documents   --questions corpus/service-public/questions/controle.jsonl
# Sans la prudence, ou avec mistral-nemo et sa consigne, pour comparer
rag-local evaluer --questions corpus/controle-4/questions.jsonl --embeddings bge-m3 --prudence non
LLM_MODEL=mistral-nemo rag-local evaluer --questions corpus/controle-4/questions.jsonl --embeddings bge-m3 --consigne consignes/mistral-nemo.txt
rag-local evaluer --questions corpus/controle-3/questions.jsonl --sans-appui   # sans la citation
# Le dernier jeu du corpus élargi, avec le détail de chaque réponse
rag-local evaluer --embeddings bge-m3 --documents-evaluation corpus/fonction-publique/documents   --questions corpus/fonction-publique/questions/controle-5.jsonl --details
# Plusieurs jeux à la fois, et le contrôle seul sur les questions déplacées
rag-local evaluer --embeddings bge-m3 --sans-reponses   --questions corpus/developpement/questions.jsonl,corpus/controle/questions.jsonl,corpus/controle-2/questions.jsonl   --deplacees corpus/developpement/deplacees.jsonl
```

**Suivre une mesure dans la console.** Pendant `rag-local evaluer`, chaque
question s'affiche dès qu'elle est traitée, avec son verdict, sa durée, la
question et le début de la réponse :

```text
Index : 33 passages en 0 s
Réponses : 21 questions, modèle ministral-3:8b, contexte 0 caractères, citation avant la réponse : non, consigne : celle du programme, prudence : couverture, valeurs calculées : signaler
[ 1/21] ctl-01 : juste, appuyée (4,2 s)
    À quelle heure suis-je attendu le premier jour ?
    → Vous êtes attendu à **8 h 30** le premier jour pour être accueilli par votre responsable de service.
[ 2/21] ctl-02 : juste, appuyée (1,6 s)
    Combien la commune verse-t-elle pour la prévoyance ?
    → La commune verse **12 euros par mois** pour la prévoyance.
[ 3/21] ctl-03 : REFUS À TORT (réponse fausse écartée : phrase qui ne couvre pas le cas) (1,8 s)
    Combien de temps dure la période d'essai pour un contrat de trois mois ?
    → La période d'essai pour un contrat de trois mois dure **un mois**.
```

La première question compte le chargement du modèle. Avec la prudence, le
verdict dit aussi ce qu'elle a écarté : ici une réponse fausse, comptée
comme un refus à tort puisque la réponse était dans les documents.

Les verdicts en majuscules (REFUS À TORT, FAUSSE, INVENTÉE) sont les
erreurs. Ce journal va sur la sortie d'erreur : `> resultats.txt` garde les
tableaux seuls dans un fichier, `--silencieux` le coupe. De même, le
serveur web écrit dans sa console une ligne par question posée depuis la
page (heure, refus ou réponse appuyée, durée, question, début de réponse).

Réglages par variables d'environnement : `LLM_MODEL` (défaut
`ministral-3:8b` ; `mistral-nemo`, avec `RAG_CONSIGNE=consignes/mistral-nemo.txt`,
refuse plus souvent à tort mais invente moins sans prudence ; `mistral` pour
le modèle 7B, plus léger mais qui invente davantage), `RAG_PRUDENCE`
(`couverture` par défaut, `appui` ou `non`, voir [Fonctionnement](#fonctionnement)),
`RAG_SEUIL_JUGE` (`0.7` par défaut ; `0.5` : l'avis du juge, sans seuil),
`RAG_VALEURS_CALCULEES` (`signaler` par défaut, `accepter` ou `ecarter`),
`RAG_RECHERCHE` (`combinee` par défaut, ou `sens`),
`EMBED_MODEL` (défaut `bge-m3`), `OLLAMA_URL`, `RAG_DOCUMENTS`, `RAG_INDEX`,
`RAG_CONTROLE_MOTS` et `RAG_EN_TETES` (`1` pour activer le contrôle des mots
ou le fil des titres), `RAG_CONTEXTE` (nombre de caractères que le modèle
lit autour de chaque passage trouvé ; défaut `0`, le passage seul). Ce sont
trois essais qui n'ont pas tenu, voir [HISTORIQUE.md](HISTORIQUE.md).
`RAG_CONSIGNE` (ou `rag-local evaluer --consigne FICHIER`) remplace la
consigne du programme par celle d'un fichier texte, pour essayer une
variante sans toucher au code ; elle doit contenir la phrase de refus.
Changer de modèle d'embeddings impose de réindexer ; le programme le signale.
La façon de chercher est fixée à l'indexation : après un changement de
`RAG_RECHERCHE`, relancer `rag-local indexer`.

## Stack

| Élément | Choix | Pourquoi |
|---|---|---|
| Serveur de modèles | Ollama | local, simple, tourne sur la carte graphique |
| Modèle de langue | ministral-3 8B (quantifié, licence Apache 2.0) | répond juste bien plus souvent que mistral-nemo ; invente davantage sans garde-fou, d'où la prudence ; tient avec bge-m3 dans 10 Go de mémoire graphique |
| Embeddings | bge-m3 | multilingue ; voir [HISTORIQUE.md](HISTORIQUE.md) |
| Recherche | Python pur (cosinus et BM25) | 0,08 s pour 1 829 passages, environ 0,5 s pour 10 638 (vecteurs de 1 024 nombres) : au-delà, NumPy ou une base vectorielle |
| API web | FastAPI, uvicorn | flux de réponse, dépôt de fichiers, peu de code |
| Page | HTML, CSS, JavaScript sans framework | rien à télécharger, rien à compiler, fonctionne hors ligne |
| Lecture PDF | pypdf | texte des PDF numériques |

## Quel matériel pour faire tourner ça ?

**La règle :** les modèles doivent tenir dans la mémoire de la carte
graphique. Ici, `ministral-3:8b` quantifié pèse environ 6,0 Go et `bge-m3`
1,2 Go : ensemble 7,2 Go, qui tiennent dans les 10 Go de la machine de test,
et sans doute dans une carte de 8 Go (non essayé).
`mistral-nemo` 12B (7,1 Go) tient aussi dans 10 Go.
Plus de mémoire permet des modèles plus gros ou plusieurs utilisateurs
simultanés.

**Des résultats liés à ce matériel.** Tous les résultats publiés ici ont été
mesurés sur la machine de test (RTX 3080, 10 Go), avec des modèles de taille
modeste qui tiennent dans sa mémoire. Sur une installation professionnelle,
des modèles plus grands donneraient probablement de meilleurs résultats ; ce
gain n'a pas été mesuré ici.

| Usage | Matériel type | Mémoire | Prix indicatif | Ce que ça permet |
|---|---|---|---|---|
| Découverte | PC existant, sans carte graphique (16 Go de RAM) | — | 0 € | Fonctionne sur le processeur, mais nettement plus lent (non mesuré ici) |
| Poste individuel | RTX 3060 12 Go | 12 Go | carte ~300–350 € · PC complet ~900–1 200 € *(estimation)* | Modèles 7–12B à l'aise |
| Poste confortable | RTX 5060 Ti 16 Go | 16 Go | carte ~450–600 € · PC complet ~1 100–1 500 € *(estimation)* | Modèles 7–14B |
| **Machine de test** | **RTX 3080 10 Go** | 10 Go | — | **Mesuré : 2,3 s par question en moyenne** sur le dernier jeu neuf, réponse, phrase d'appui et avis du juge compris (ministral-3 8B, réponses courtes) |
| Petite équipe | RTX 3090 24 Go d'occasion | 24 Go | carte ~800–1 200 € d'occasion, très variable | Modèles 14–32B, plusieurs utilisateurs (avec un serveur adapté comme vLLM) |
| Alternative silencieuse | Mac mini M4 Pro 48 Go | 48 Go unifiée | ~2 900–3 200 € | Gros modèles, faible consommation (non testé ici) |

Au-delà (service pour toute une structure, dizaines d'utilisateurs) :
serveur équipé de cartes professionnelles, sur devis.

> **Prix relevés mi-novembre 2026** chez des revendeurs français. Le marché
> est tendu (pénurie de mémoire en 2026) : les prix varient fortement, à
> revérifier avant tout achat. Les prix de PC complets sont des estimations,
> pas des relevés.

## Limites

- **Pas encore zéro erreur.** La relecture n'en trouve aucune sur les 47
  réponses affichées du dernier jeu neuf, mais ce jeu est petit et compte peu
  de calculs. Sur les deux jeux centrés sur les calculs (déjà vus), la même
  version en laisse passer 21 sur 108 réponses affichées, au comptage
  automatique. La phrase d'appui et les passages affichés sont là pour que l'agent
  vérifie avant de s'en servir.
- **Des refus quand la réponse est là** : 29 questions sur 76 qui ont leur
  réponse reçoivent « Je ne trouve pas cette information » sur le dernier
  jeu neuf ; pour 19 d'entre elles, le modèle avait répondu juste (comptage
  automatique) et la prudence a écarté sa réponse. La page montre alors la
  raison et les passages lus, où la réponse se trouve souvent.
- **La recherche, sur les vraies fiches** : le passage qui contient la
  réponse est parmi les 4 transmis pour 71 questions sur 76 du dernier jeu
  neuf, mais 194 sur 228 des deux jeux de calculs ; la même règle écrite
  pour trois fonctions publiques, et pour 2026 puis 2027, multiplie les
  passages presque identiques.
- **Le juge est le même petit modèle** : il écarte des réponses justes, en
  laisse passer quelques fausses, et ses verdicts varient un peu d'une
  passe à l'autre, malgré une température nulle.
- **Les mesures notent les réponses par mots-clés**, un comptage
  indulgent : une réponse qui contient le bon chiffre dans une affirmation
  fausse peut être comptée juste. Les réponses gardées par la prudence ont
  donc été relues une à une (voir [Résultats](#résultats)).
- **Les dates d'application** : quand une base contient l'ancienne et la
  nouvelle version d'une règle, le modèle peut appliquer la mauvaise ; un
  passage découpé ne dit plus à quelle période il se rapporte.
- **Calculs** fragiles : un plafond appliqué quand il ne joue pas, une
  multiplication fausse, une date mal comptée, une comparaison inversée
  (5 mois « supérieurs à 6 mois ») ; le juge les refait mal. Le contrôle
  des valeurs n'écarte qu'une valeur qu'aucun calcul simple ne redonne : un
  raisonnement faux fait avec les bons nombres passe (le début du 19e mois
  donné « 1er avril » au lieu du 1er mars). Une valeur calculée par le
  modèle est signalée, mais pas un calcul faux qui recopie une valeur des
  documents (« 4 semaines (soit 20 jours) » au lieu de 16 jours). Ce sont aujourd'hui la plupart des erreurs
  restantes.
- **Des jeux d'environ 200 questions** : d'un jeu neuf à l'autre, écrits de
  la même façon, la même version passe de 5 à 12 erreurs relues ; sur un
  même jeu, d'une passe à l'autre, le modèle formule autrement jusqu'à une
  réponse sur quatre (51 sur 197 entre deux passes de fp-c3, 7 entre deux
  autres), malgré une température nulle. Les
  chiffres valent à quelques erreurs près, et un gain de deux ou trois
  erreurs ne se lit pas sur une seule passe.
- **Questions écrites pour le projet**, pas par des agents en situation :
  8 documents fictifs, et 205 fiches réelles (10 638 passages) dont les
  règles se ressemblent d'une fonction publique à l'autre. Une base
  documentaire réelle aura ses propres pièges.
- **Trois modèles de langue mesurés**, de 7 à 12 milliards de paramètres ;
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
  index.py        index incrémental, recherche par le sens et par les mots
  lexical.py      score des mots (BM25), et essai de fusion par les rangs
  reponse.py      consigne, refus reconnu, recherche, réponse, citation retrouvée,
                  prudence (juge de la phrase citée), contrôle des mots de la question
  calculs.py      dates et valeurs de la réponse retrouvées ou recalculées par le code
  web.py          API FastAPI
  static/         page HTML, CSS, JavaScript
  evaluation.py   mesure de la recherche, des réponses et de leur appui
  __main__.py     ligne de commande rag-local
tests/            tests unitaires, API et accessibilité (sans GPU ni Ollama)
outils/           vérification d'accessibilité dans le navigateur, conversion
                  des fiches de service-public.gouv.fr
corpus/           documents fictifs, fiches réelles, questions annotées, guide
consignes/        consigne pour mistral-nemo, à charger avec RAG_CONSIGNE ou --consigne
docs/             vos documents (non versionnés)
ACCESSIBILITE.md  ce qui a été vérifié, critère RGAA par critère, et ce qui reste
HISTORIQUE.md     mesures des versions précédentes et des essais non retenus
```

## Tests et qualité

```sh
python -m pip install -e ".[dev]"
python -m pytest --cov
```

136 tests, sans GPU ni réseau : un faux client remplace Ollama. Ils
couvrent :

- l'index incrémental, le découpage et les deux recherches (par le sens,
  par les mots) ;
- la reconnaissance du refus et la recherche de la phrase citée (recopie
  imparfaite, phrases non contiguës, citation introuvable) ;
- chaque motif de la prudence : sans appui, silence des extraits, autre cas,
  valeur non retrouvée, avis du juge et son seuil ; une réponse écartée
  n'est jamais envoyée à la page ;
- les mesures, la ligne de commande, l'API web (flux de réponse, dépôt de
  fichiers, noms assainis), l'accessibilité de la page ;
- le contrat avec Ollama : requêtes par lots, flux de réponse, schéma JSON,
  erreur en cours de flux.

La CI (Python 3.10 à 3.13) exécute aussi une analyse statique (pyflakes),
une vérification des types (mypy) et exige au moins 85 % de couverture
(97 % aujourd'hui).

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

Ce dépôt est l'une des trois briques de
[guichet-agents-local](https://github.com/LeoPeyreCosta/guichet-agents-local),
qui enchaîne pseudonymisation, tri et recherche dans les fiches de
service-public.gouv.fr pour traiter les messages adressés à une mairie
(orchestration LangGraph, serveur MCP, validation humaine avant tout
envoi).

## Licence

MIT
