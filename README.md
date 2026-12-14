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

- **Résultats de la version actuelle** (ministral-3 8B, bge-m3, prudence
  « couverture », valeurs calculées signalées), sur 193 questions neuves posées à 205 vraies fiches de
  service-public.gouv.fr, centrées sur les calculs et les dates, mesurées
  une seule fois : **41 réponses justes sur 113** questions qui ont leur
  réponse dans les documents, **7 réponses inventées sur 80** qui ne l'ont
  pas, 8 réponses fausses et 64 refus à tort. Relues une à une, les 56
  réponses affichées comptent **13 erreurs** (8 fausses, 5 inventées),
  près d'une sur quatre : pas encore zéro. Sept des huit réponses fausses
  ratent un calcul, une date ou une comparaison ; 4 des 13 erreurs portent
  l'avertissement « valeur calculée par le modèle ». Sur les trois jeux neufs
  précédents, les versions de l'époque en laissaient 5, 10 et 9. Détail et
  erreurs restantes : [Résultats](#résultats-de-la-version-actuelle).
- **La prudence.** Avant d'afficher une réponse, le programme vérifie que
  la phrase citée à son appui existe dans les documents, qu'elle vient
  d'une partie qui vise le même cas que la question (même fonction
  publique, même statut, même année), que les dates et les valeurs
  chiffrées de la réponse se retrouvent dans les documents ou se
  recalculent à partir de la question, puis demande au modèle, dans un
  second échange, si cette phrase justifie la réponse pour le cas posé.
  Sinon, il affiche « Je ne trouve pas », la raison et les passages lus.
  Sur les quatre jeux neufs, elle fait passer les erreurs de 53 à 4, de 58
  à 10, de 61 à 10 et de 75 à 15 (comptage automatique), au prix de
  réponses justes écartées (45 au lieu de 79 et 42 au lieu de 74 sur 113,
  32 au lieu de 67 sur 115, 41 au lieu de 66 sur 113). Enfin, une réponse
  qui donne une valeur calculée par le modèle (absente des documents) est
  affichée avec un avertissement : refaire le calcul à partir de la phrase
  citée. Sur le dernier jeu, 10 réponses en portent un, dont 4 erreurs et 1
  discutable ; les écarter (en option) retirerait ces 4 erreurs, mais
  aussi 5 réponses correctes. Les versions précédentes et les essais non retenus sont dans
  [HISTORIQUE.md](HISTORIQUE.md).
- **Mesuré** sur trois corpus : 8 documents fictifs d'une commune, 37 puis
  205 vraies fiches pour les agents publics ; 1 248 questions annotées.
  Chaque jeu de contrôle est écrit à l'aveugle et versé dans le dépôt avant
  le commit du changement qu'il mesure, puis mesuré une seule fois.
- **Temps** : environ 2 à 2,5 secondes par question en moyenne sur une
  RTX 3080, vérification comprise (1,9 s sur l'avant-dernier jeu neuf,
  2,4 s sur le dernier) ; moins de 3,5 à 4,2 s pour neuf questions sur dix.
- **Lancer** : `pip install -e .`, `ollama pull ministral-3:8b`, `ollama
  pull bge-m3`, puis `rag-local serveur --documents corpus/documents`,
  ouvrir http://127.0.0.1:8000 et cliquer « Mettre à jour l'index »
  ([Installation](#installation)).
- **Limites** : l'outil se tait souvent quand la réponse est là (il
  ne donne une réponse juste qu'à un peu plus d'une question sur trois
  qui ont leur réponse, sur le dernier jeu neuf : 41 sur 113) ; ses
  erreurs restantes ratent surtout un calcul, une date ou une comparaison,
  ou appliquent la règle d'un autre cas ; sur les vraies
  fiches, la recherche manque souvent le bon passage ; les questions sont
  écrites pour le projet ([Limites](#limites)).
- **Accessibilité** : page vérifiée au clavier, dans l'arbre
  d'accessibilité et critère RGAA par critère ; ni audit ni essai au lecteur
  d'écran pour l'instant ([ACCESSIBILITE.md](ACCESSIBILITE.md)).

## Exemple (réponses réelles)

Sur le corpus d'évaluation (huit documents internes d'une commune fictive),
avec la version actuelle (ministral-3 8B, bge-m3, prudence « couverture » ;
réponses obtenues à nouveau le 6 décembre 2026) :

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
        ├─► 4 passages les plus proches dans l'index (index.json, cosinus)
        │
        ├─► consigne + passages + question ──► Ollama (ministral-3 8B) [GPU local]
        │
        ├─► « recopie la phrase qui justifie ta réponse » ──► Ollama (ministral-3 8B)
        │     puis le code cherche cette citation dans les 4 passages
        │
        └─► prudence : la phrase, avec les titres de sa section, justifie-t-elle
              la réponse pour ce cas ? ──► Ollama (ministral-3 8B, second échange)
                                                     │
          réponse en NDJSON : passages, vérification, texte (la réponse, ou le refus
          si elle est écartée), appui, fin (refus ? écartée, et pourquoi ?)

  ── Tout le trafic reste sur la machine (127.0.0.1:11434 et 127.0.0.1:8000). ──
```

- **Index incrémental.** Chaque document est découpé en passages d'environ
  500 caractères qui se chevauchent. L'index garde l'empreinte de chaque
  document : une mise à jour ne recalcule que les documents nouveaux ou
  modifiés.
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
  énonce l'interdiction ou l'exclusion. Une réponse écartée n'est jamais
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
  servir. » Sur le dernier jeu neuf, 10 des 56 réponses affichées en
  portent un : 4 erreurs, 1 discutable et 5 correctes. `ecarter` remplace
  ces réponses par le refus, avec la raison et les passages : 4 erreurs
  de moins, mais 5 réponses correctes perdues ; `accepter` s'en tient au
  calcul refait par le code, sans avertissement (voir
  [Résultats](#résultats-de-la-version-actuelle)).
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

## Résultats de la version actuelle

Version mesurée : **ministral-3 8B** pour les réponses, avec la
**prudence « couverture »**, son garde-fou « autre cas » et le contrôle
des valeurs, l'avertissement sur les valeurs calculées par le modèle, et
**bge-m3** pour la recherche, sur une RTX 3080 (10 Go ; voir
[Quel matériel pour faire tourner ça ?](#quel-matériel-pour-faire-tourner-ça-)). Mesurée avec le code du
commit `4a2718b` (10 décembre 2026, option `--valeurs-calculees signaler`,
devenue le défaut après la mesure) ; le choix des réponses affichées est
celui du commit `8860a7b`, l'avertissement s'y ajoute. Les versions précédentes et les essais
non retenus sont dans [HISTORIQUE.md](HISTORIQUE.md).

**Sur le dernier jeu neuf** `fp-c4` : 193 questions sur les 205 fiches
réelles, écrites à la lecture des fiches seules par des rédacteurs qui ne
connaissaient ni le code ni les erreurs des modèles, versées dans le dépôt
avant le commit du code qu'elles mesurent (`08e6f07`), puis mesurées une
seule fois. 56 questions demandent un calcul, une date à calculer ou une
comparaison à un seuil, et 20 questions sans réponse un calcul dont une
donnée manque aux fiches. Comptage automatique :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 66/113 | 11 | 36 | 41/80 | 39 | 75 | 1,7 s |
| **ministral-3 8B, prudence « couverture », valeurs calculées signalées (version actuelle)** | **41/113** | 64 | **8** | **73/80** | **7** | **15** | 2,4 s |
| la même passe, valeurs calculées écartées (`ecarter`, en option) | 36/113 | 72 | 5 | 75/80 | 5 | 10 | – |

**Relues une à une**, fiche à l'appui (calculs et dates refaits), par un
relecteur qui ne savait pas quelles réponses portaient l'avertissement :

| Configuration | Réponses affichées | Correctes | Fausses | Inventées | Discutables | Erreurs |
|---|---|---|---|---|---|---|
| **version actuelle** | **56** | **38** | **8** | **5** | **5** | **13** |
| dont avec l'avertissement « valeur calculée » | 10 | 5 | 3 | 1 | 1 | 4 |
| valeurs calculées écartées (`ecarter`, en option) : les 46 autres | 46 | 33 | 5 | 4 | 4 | 9 |

Il reste **13 erreurs sur 193 questions**, près d'une réponse affichée sur
quatre ; 4 portent l'avertissement « valeur calculée par le modèle », qui
invite à refaire le calcul à partir de la phrase citée. Cet avertissement
n'écarte rien : les trois lignes portent sur les mêmes réponses, d'une
seule passe. La moitié des réponses qui le portent sont fausses, inventées
ou discutables ; les écarter (`RAG_VALEURS_CALCULEES=ecarter`) retirerait
4 erreurs, mais aussi 5 réponses correctes. Le défaut, `signaler`, a été
choisi après cette mesure, parmi les trois modes mesurés : ce jeu ne peut
plus servir à juger ce choix. L'avertissement ne voit pas un calcul faux
qui recopie une valeur des documents ou de la question (« 4 semaines (soit
20 jours) » au lieu de 16 jours pour un agent à 4 jours par semaine).

**Les calculs restent le point faible.** Aux 56 questions à calcul, la
version actuelle affiche 16 réponses : 7 sont fausses et 2 discutables.
Aux 137 autres questions, elle en affiche 40, dont 6 erreurs (1 fausse, 5
inventées) et 3 discutables. Aux 20 questions où une donnée manque, elle
affiche 4 réponses, dont 2 inventées. Le comptage automatique compte
justes les 5 réponses discutables, et erronées 2 réponses correctes.

**Sur le troisième jeu neuf** `fp-c3` : 197 questions écrites de la même
façon, versées dans le dépôt avant le commit du code qu'elles mesurent
(`267af6f`), puis mesurées une seule fois avec la même version (code de
`8860a7b`). Ce jeu insiste sur les calculs : 57 questions demandent un
calcul, une date à calculer ou une comparaison à un seuil, et 19 questions
sans réponse demandent un calcul dont une donnée manque aux fiches.
Comptage automatique :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 67/115 | 13 | 35 | 56/82 | 26 | 61 | 1,5 s |
| prudence de la version précédente (code de `82b9e80`) | 29/115 | 79 | 7 | 78/82 | 4 | 11 | 2,0 s |
| ministral-3 8B, prudence « couverture » (version actuelle) | 32/115 | 75 | 8 | 80/82 | 2 | 10 | 1,9 s |

Le temps est la moyenne des durées relevées question par question
(recherche, réponse, phrase d'appui et contrôles).

**Relues une à une**, fiche à l'appui (calculs et dates refaits) :

| Configuration | Réponses affichées | Correctes | Fausses | Inventées | Discutables | Erreurs |
|---|---|---|---|---|---|---|
| prudence de la version précédente | 40 | 28 | 6 | 3 | 3 | 9 |
| la même passe, avec le contrôle des valeurs appliqué à ses réponses | 39 | 28 | 5 | 3 | 3 | 8 |
| version actuelle | 42 | 29 | 7 | 2 | 4 | 9 |

Il restait donc 9 erreurs sur 197 questions, plus d'une réponse affichée
sur cinq. Dans sa passe, le contrôle
des valeurs a écarté 4 réponses, toutes fausses ou inventées (une retenue
pour 5 jours de grève comptée sur 3 ; 593 euros convertis en 40 heures au
lieu de 49 ; une date limite au 24 février au lieu du 16 février). Mais
les deux passes ne se comparent pas réponse à réponse : malgré une
température nulle, le modèle a formulé autrement 51 réponses sur 197
entre ces deux passes (7 seulement entre la passe sans prudence et la
version actuelle, sans cause établie), et des réponses fausses écartées dans l'une sont
passées dans l'autre. Sur les mêmes réponses (deuxième ligne), le contrôle
retire 1 erreur sur 9, sans perdre de réponse correcte : un gain réel,
mais petit.

Aux 57 questions à calcul de ce jeu, la version actuelle affiche 20
réponses : 6 sont fausses et 3 discutables.
Aux 140 autres questions, elle en affiche 22, dont 3 erreurs. Aux
19 questions où une donnée manque, elle n'invente aucun résultat ; la
version précédente y affichait une réponse fausse (une formule incomplète),
que les mots-clés comptent inventée. Le comptage automatique, lui, compte erronée 1
réponse correcte (des mots-clés plus exigeants que la question) et ne voit
pas les 4 discutables.

**Sur le second jeu neuf** `fp-c2` (195 questions, versées avant le
commit du garde-fou « autre cas », `8c05c66`), mesuré une fois avec la version
précédente, sans le contrôle des valeurs :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 74/113 | 10 | 29 | 53/82 | 29 | 58 | 1,4 s |
| ministral-3 8B, prudence « couverture » et garde-fou « autre cas » | 42/113 | 64 | 7 | 79/82 | 3 | 10 | 2,0 s |

La seconde ligne vient de la passe de la prudence sans le garde-fou
« autre cas » (code de `7875b94`), à laquelle ce garde-fou, qui n'appelle
pas le modèle, a été appliqué. Relues une à une, les 52 réponses affichées
y comptaient 40 réponses correctes, 7 fausses, 3 inventées et 2
discutables : **10 erreurs**. Sans la prudence, les erreurs sont un
comptage automatique, que le fichier de mesure ne permet pas de relire
(il ne garde pas toutes les réponses en entier) ; vu l'indulgence de ce
comptage (voir [Comment c'est mesuré](#comment-cest-mesuré)), c'est
plutôt un minimum.

**Sur le premier jeu neuf** `fp-c` (195 questions écrites de la même
façon, versées avant le commit de la prudence, `c92d3ce`), mesuré une fois avec une
version plus ancienne, sans le garde-fou « autre cas » (code de `14e2b76`) :

| Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs | Temps par question |
|---|---|---|---|---|---|---|---|
| ministral-3 8B sans prudence | 79/113 | 13 | 21 | 50/82 | 32 | 53 | 1,4 s |
| ministral-3 8B, prudence « couverture » | 45/113 | 66 | 2 | 80/82 | 2 | 4 | 2,0 s |

Relues une à une, les 49 réponses affichées y comptaient 41 réponses
correctes, 3 fausses, 2 inventées et 3 discutables : **5 erreurs**. La
même prudence en compte 12 sur le second jeu : sur 195 questions, l'écart
d'un jeu à l'autre est grand, et un seul jeu ne suffit pas à lire un gain
de quelques erreurs. D'une passe à l'autre sur le même jeu, l'écart est
déjà de plusieurs réponses.

**Sur les questions déjà vues**, qui ont servi à régler la prudence
(chiffres donc plus flatteurs), comptage automatique, sans le garde-fou
« autre cas » :

| Jeux | Configuration | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Erreurs |
|---|---|---|---|---|---|---|---|
| 10 jeux, corpus fictif et 37 fiches (310 questions) | sans prudence | 197/219 | 10 | 12 | 74/91 | 17 | 29 |
| | **prudence « couverture »** | **151/219** | 64 | **4** | **90/91** | **1** | **5** |
| fp-dev, 205 fiches (158 questions) | sans prudence | 63/89 | 13 | 13 | 49/69 | 20 | 33 |
| | **prudence « couverture »** | **42/89** | 42 | **5** | **64/69** | **5** | **10** |

Relues une à une, les 156 réponses que la prudence a laissé afficher sur
les 10 premiers jeux comptent 10 réponses fausses et 1 inventée, pas 5
erreurs, et 8 réponses discutables.

- **Réponses justes, refus à tort, réponses fausses** : sur les questions
  qui ont leur réponse dans les documents. Un refus à tort est un « Je ne
  trouve pas cette information » alors que la réponse est là ; avec la
  prudence, une réponse écartée compte comme un refus.
- **Refus corrects, réponses inventées** : sur les questions dont la
  réponse n'est pas dans les documents.
- **Erreurs** : réponses fausses et inventées, celles qu'un agent pourrait
  croire.
- **Temps** : réponse, phrase d'appui et, avec la prudence, avis du juge.

Le garde-fou « autre cas », réglé sur ces jeux et sur fp-c, y retire 3
erreurs et 3 réponses justes (663 questions, voir
[HISTORIQUE.md](HISTORIQUE.md)). Le contrôle des valeurs, réglé sur ces
jeux et sur fp-c2, y retire 4 des 34 erreurs que le juge accepte, et
aucune des 283 réponses justes.

**En résumé** : la prudence divise les erreurs par cinq à treize (de 75 à
15, de 61 à 10, de 58 à 10 et de 53 à 4 au comptage automatique sur les
quatre jeux neufs ; les réponses inventées de 39 à 7, de 26 à 2, de 29 à 3
et de 32 à 2), au prix de réponses justes écartées : l'outil ne répond
juste qu'à un peu plus d'une question sur trois qui ont leur réponse (41
sur 113 sur le dernier jeu) et renvoie les autres aux passages qu'il a
lus, où la réponse se trouve souvent. Des 56 réponses affichées sur le
dernier jeu neuf, 13 restent fausses ou inventées. La recherche limite
aussi : le passage qui contient la réponse n'est parmi les 4 transmis au
modèle que pour 76 questions sur 113 sur le dernier jeu (75 sur 115, 90 et
83 sur 113 sur les trois précédents).

### Erreurs restantes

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

### Comment c'est mesuré

Trois corpus, avec des questions d'agents annotées :

- **fictif** : huit documents internes d'une commune (accueil des agents,
  frais de déplacement, télétravail, congés, sécurité informatique, accueil
  du public, protection des données, plan canicule), 33 passages, voir
  [`corpus/README.md`](corpus/README.md) ;
- **réel** : 37 fiches pratiques de service-public.gouv.fr sur les congés et
  les conditions de travail dans la fonction publique (DILA, Licence
  Ouverte), 1 829 passages, voir
  [`corpus/service-public/README.md`](corpus/service-public/README.md). Les
  règles y diffèrent selon la fonction publique (État, territoriale,
  hospitalière), et deux versions des mêmes règles coexistent : celles de
  2026 et celles qui s'appliquent à partir du 1er janvier 2027 ;
- **réel élargi** : 205 fiches de service-public.gouv.fr pour les agents
  publics (dont les 37 précédentes), 10 638 passages, voir
  [`corpus/fonction-publique/README.md`](corpus/fonction-publique/README.md).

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
| `corpus/fonction-publique/questions/controle-4.jsonl` | 193 (113 / 80), dont 56 à calcul | avant le commit du contrôle strict des valeurs (`08e6f07`) | **mesuré une fois pour la version actuelle**, vu |

La règle : un jeu neuf est écrit par des rédacteurs qui ne voient ni le
code ni les résultats, versé dans le dépôt avant le commit du changement
qu'il mesure, puis mesuré une seule fois, code gelé. Le changement est
souvent mis au point en même temps, sur les jeux déjà vus : l'ordre des
commits garantit que le jeu n'a pas été retouché après coup, pas que le
changement a été écrit après lui. Une fois vu, il ne sert
plus qu'à la mise au point : un gain annoncé vaut pour un jeu que le
changement n'a pas pu viser. Les modèles sont rechargés avant chaque jeu.
Les questions sans réponse frôlent souvent un fait présent (le mariage de
son fils, quand la fiche ne parle que du mariage de l'agent).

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

Le détail de chaque mesure est dans [HISTORIQUE.md](HISTORIQUE.md).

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
# Le quatrième jeu du corpus élargi, avec le détail des valeurs calculées
rag-local evaluer --embeddings bge-m3 --documents-evaluation corpus/fonction-publique/documents   --questions corpus/fonction-publique/questions/controle-4.jsonl --details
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
`RAG_VALEURS_CALCULEES` (`signaler` par défaut, `accepter` ou `ecarter`),
`EMBED_MODEL` (défaut `bge-m3`), `OLLAMA_URL`, `RAG_DOCUMENTS`, `RAG_INDEX`,
`RAG_CONTROLE_MOTS` et `RAG_EN_TETES` (`1` pour activer le contrôle des mots
ou le fil des titres), `RAG_CONTEXTE` (nombre de caractères que le modèle
lit autour de chaque passage trouvé ; défaut `0`, le passage seul). Ce sont
trois essais qui n'ont pas tenu, voir [HISTORIQUE.md](HISTORIQUE.md).
`RAG_CONSIGNE` (ou `rag-local evaluer --consigne FICHIER`) remplace la
consigne du programme par celle d'un fichier texte, pour essayer une
variante sans toucher au code ; elle doit contenir la phrase de refus.
Changer de modèle d'embeddings impose de réindexer ; le programme le signale.

## Stack

| Élément | Choix | Pourquoi |
|---|---|---|
| Serveur de modèles | Ollama | local, simple, tourne sur la carte graphique |
| Modèle de langue | ministral-3 8B (quantifié, licence Apache 2.0) | répond juste bien plus souvent que mistral-nemo ; invente davantage sans garde-fou, d'où la prudence ; tient avec bge-m3 dans 10 Go de mémoire graphique |
| Embeddings | bge-m3 | multilingue ; voir [HISTORIQUE.md](HISTORIQUE.md) |
| Recherche | Python pur (cosinus) | 0,08 s pour 1 829 passages, environ 0,5 s pour 10 638 (vecteurs de 1 024 nombres) : au-delà, NumPy ou une base vectorielle |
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
| **Machine de test** | **RTX 3080 10 Go** | 10 Go | — | **Mesuré : environ 2 à 2,5 s par question en moyenne** (1,9 à 2,4 s sur les quatre jeux neufs), réponse, phrase d'appui et avis du juge compris (ministral-3 8B, réponses courtes) |
| Petite équipe | RTX 3090 24 Go d'occasion | 24 Go | carte ~800–1 200 € d'occasion, très variable | Modèles 14–32B, plusieurs utilisateurs (avec un serveur adapté comme vLLM) |
| Alternative silencieuse | Mac mini M4 Pro 48 Go | 48 Go unifiée | ~2 900–3 200 € | Gros modèles, faible consommation (non testé ici) |

Au-delà (service pour toute une structure, dizaines d'utilisateurs) :
serveur équipé de cartes professionnelles, sur devis.

> **Prix relevés mi-novembre 2026** chez des revendeurs français. Le marché
> est tendu (pénurie de mémoire en 2026) : les prix varient fortement, à
> revérifier avant tout achat. Les prix de PC complets sont des estimations,
> pas des relevés.

## Limites

- **Pas encore zéro erreur** : sur le dernier jeu neuf (fp-c4, centré sur
  les calculs), 13 des 56 réponses affichées sont fausses ou inventées,
  relecture faite, dont 7 calculs, dates ou comparaisons (voir les
  [erreurs restantes](#erreurs-restantes)) ; sur les trois jeux neufs
  précédents, 5, 10 et 9. 4 des 13 portent l'avertissement « valeur
  calculée par le modèle ». La phrase d'appui et les passages affichés sont
  là pour que l'agent vérifie avant de s'en servir.
- **Beaucoup de refus quand la réponse est là** : avec la prudence, 64
  questions sur 113 qui ont leur réponse reçoivent « Je ne trouve pas cette
  information » sur le dernier jeu neuf ; pour 25 d'entre elles, le modèle
  avait répondu juste (comptage automatique) et la prudence a écarté sa
  réponse. La page montre alors la raison et les passages lus, où la
  réponse se trouve souvent.
- **La recherche, sur les vraies fiches** : sur le dernier jeu neuf, le
  passage qui contient la réponse n'est parmi les 4 transmis que pour 76
  questions sur 113 (75 sur 115, 90 et 83 sur 113 sur les trois
  précédents) ; la même
  règle écrite pour trois fonctions publiques, et pour 2026 puis 2027,
  multiplie les passages presque identiques.
- **Le juge est le même petit modèle** : il écarte des réponses justes, en
  laisse passer quelques fausses, et ses verdicts varient un peu d'une
  passe à l'autre, malgré une température nulle.
- **Les mesures notent les réponses par mots-clés**, un comptage
  indulgent : une réponse qui contient le bon chiffre dans une affirmation
  fausse peut être comptée juste. Les réponses gardées par la prudence ont
  donc été relues une à une (voir [Résultats](#résultats-de-la-version-actuelle)).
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
  index.py        index incrémental, recherche par similarité cosinus
  lexical.py      recherche par les mots (BM25), essai de recherche hybride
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

130 tests, sans GPU ni réseau : un faux client remplace Ollama. Ils couvrent
l'index incrémental, le découpage (avec ou sans fil des titres), le
contexte élargi autour des passages, la réponse « citation d'abord » lue au fil du JSON, la
recherche par les mots (BM25) et sa fusion avec la recherche par le sens, le journal des mesures et du serveur, la
conversion des fiches de service-public.gouv.fr, la recherche, la
reconnaissance du refus, la prudence (réponse écartée sans appui, sur le
silence des extraits, quand la phrase citée vise une autre fonction
publique, un autre statut ou une autre année, quand une valeur de la
réponse ne se retrouve pas et ne se recalcule pas (âge, date limite,
pourcentage, conversion d'unités), ou sur l'avis du juge ; valeurs
calculées par le modèle signalées ou écartées,
jamais envoyée à la page), la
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

Ce dépôt est l'une des trois briques de
[guichet-agents-local](https://github.com/LeoPeyreCosta/guichet-agents-local),
qui enchaîne pseudonymisation, tri et recherche dans les fiches de
service-public.gouv.fr pour traiter les messages adressés à une mairie
(orchestration LangGraph, serveur MCP, validation humaine avant tout
envoi).

## Licence

MIT
