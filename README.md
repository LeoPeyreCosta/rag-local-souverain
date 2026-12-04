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

- **Résultats de la version actuelle** (mistral-nemo 12B et bge-m3), sur
  172 questions neuves, chacune mesurée une seule fois : **72 réponses
  justes sur 114**, **5 réponses inventées sur 58** questions dont la
  réponse n'est pas dans les documents, 29 refus à tort (« je ne trouve
  pas » alors que la réponse est là) et 13 réponses fausses. Les 106
  dernières, du 4 décembre, sont les plus dures : 36 justes sur 68. Détail
  et erreurs restantes : [Résultats](#résultats-de-la-version-actuelle).
- **Mesuré** sur deux corpus : 8 documents fictifs d'une commune et 37
  vraies fiches de service-public.gouv.fr pour les agents publics. Chaque
  jeu de contrôle est versé dans le dépôt avant le changement qu'il mesure.
- **Dernier changement** : mistral-nemo 12B à la place de mistral 7B, qui
  inventait 11 réponses sur 20 ; le prix est un modèle qui refuse plus
  souvent. Les versions précédentes et les essais non retenus sont dans
  [HISTORIQUE.md](HISTORIQUE.md).
- **Dernier essai** : ministral-3 8B avec une consigne renforcée,
  départagé de mistral-nemo sur les 106 dernières questions neuves. Il
  répond juste à 52 questions sur 68 au lieu de 36, mais invente 12 fois
  sur 38 au lieu de 4 : mistral-nemo reste par défaut.
- **Temps** : environ 1,5 à 2 secondes par question sur une RTX 3080,
  vérification comprise.
- **Lancer** : `pip install -e .`, `ollama pull mistral-nemo`, `ollama pull
  bge-m3`, puis `rag-local serveur --documents corpus/documents`, ouvrir
  http://127.0.0.1:8000 et cliquer « Mettre à jour l'index »
  ([Installation](#installation)).
- **Limites** : questions écrites par l'auteur ; le modèle refuse environ
  une question sur quatre dont la réponse est pourtant dans les documents,
  surtout quand il faut appliquer une règle à un cas ; il confond parfois
  les règles en vigueur et celles de l'an prochain, et bute sur les calculs ;
  sur les vraies fiches, la recherche manque souvent le bon passage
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
les [résultats](#résultats-de-la-version-actuelle)). Quand une réponse est donnée, la phrase qui l'appuie reste
affichée : c'est elle qui rend la vérification rapide.

Dans la page web, la réponse s'écrit au fil de l'eau ; la phrase qui
l'appuie s'affiche dessous et est surlignée dans son passage. **Le texte
que le modèle a lu pour répondre est toujours affiché en entier**, sans
clic, sous la réponse : les 4 passages, chacun sous un titre qui nomme son
document, pour que l'agent vérifie la réponse avant de s'en servir. Une
réponse sans appui retrouvé est signalée « non vérifiée ». Un refus invite
à lire les passages, car la réponse y est parfois quand même (environ une
fois sur quatre aux jeux neufs, voir les [limites](#limites)). La page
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
  donc lui-même les passages consultés, dans l'ordre de la recherche, et
  en entier : exactement le texte transmis au modèle.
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
  pas que la réponse en découle (voir [HISTORIQUE.md](HISTORIQUE.md)).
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

Version mesurée : **mistral-nemo 12B** pour les réponses, **bge-m3** pour
la recherche (code du commit `8b66640`, 2 décembre 2026, puis `f6f7706`,
4 décembre, sans changement des réponses), sur une RTX 3080. Les versions
précédentes et les essais non retenus sont dans
[HISTORIQUE.md](HISTORIQUE.md).

**Sur les jeux neufs**, versés dans le dépôt avant d'être mesurés, et
mesurés une seule fois : les deux premiers le 2 décembre, les trois
suivants le 4 décembre, pour départager deux modèles de langue :

| Jeu | Passage utile transmis | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Appui retrouvé |
|---|---|---|---|---|---|---|---|
| Corpus fictif, contrôle 4 (36 questions) | 24/24 | 20/24 | 4 | 0 | 12/12 | 0 | 19/20 |
| Corpus réel, contrôle (30 questions) | 20/22 | 16/22 | 4 | 2 | 7/8 | 1 | 15/16 |
| Corpus réel, contrôle 2 (36 questions) | 19/26 | 13/26 | 8 | 5 | 10/10 | 0 | 13/13 |
| Corpus réel, contrôle 3 (30 questions) | 10/18 | 9/18 | 6 | 3 | 10/12 | 2 | 8/9 |
| Corpus fictif, contrôle 5 (40 questions) | 24/24 | 14/24 | 7 | 3 | 14/16 | 2 | 10/14 |
| **Total (172 questions)** | **97/114** | **72/114** | **29** | **13** | **53/58** | **5** | **65/72** |

**Sur l'ensemble des 310 questions**, dont 138 ont servi à la mise au point
(chiffres donc plus flatteurs) :

| Corpus | Passage utile transmis | Réponses justes | Refus à tort | Réponses fausses | Refus corrects | Réponses inventées | Appui retrouvé |
|---|---|---|---|---|---|---|---|
| Fictif, 8 documents (198 questions) | 141/141 | 116/141 | 22 | 3 | 54/57 | 3 | 106/116 |
| Réel, 37 fiches (112 questions) | 61/78 | 49/78 | 19 | 10 | 31/34 | 3 | 47/49 |
| **Total (310 questions)** | **202/219** | **165/219** | **41** | **13** | **85/91** | **6** | **153/165** |

- **Passage utile transmis** : le passage qui contient la réponse est
  parmi les 4 donnés au modèle (questions qui ont leur réponse dans les
  documents).
- **Réponses justes, refus à tort, réponses fausses** : sur les questions
  qui ont leur réponse dans les documents. Un refus à tort est un « Je ne
  trouve pas cette information » alors que la réponse est là.
- **Refus corrects, réponses inventées** : sur les questions dont la
  réponse n'est pas dans les documents.
- **Appui retrouvé** : pour une réponse juste, la phrase que le modèle
  donne pour la justifier a été retrouvée dans les passages, et la page
  peut la surligner.
- **Temps** : 0,7 à 1,2 s pour la réponse, 0,7 à 0,9 s pour la phrase
  d'appui, soit environ 1,5 à 2 s par question.

**En résumé** : l'outil invente rarement (5 réponses inventées sur 58
questions neuves sans réponse), mais refuse trop souvent (29 refus à tort
sur 114 questions neuves qui ont leur réponse) ; la page affiche alors les
passages consultés, que l'agent peut lire. Ses 13 réponses fausses, elles,
ne sont pas signalées. Sur les vraies fiches, la recherche est devenue la
première limite : pour les questions du dernier jeu, le bon passage n'est
transmis au modèle que 10 fois sur 18.

### Erreurs restantes

- **Refus à tort** : surtout quand il faut appliquer une règle à un cas
  (« Je suis arrivé dans mon poste il y a quatre mois : puis-je demander
  le télétravail ? », quand il faut six mois d'ancienneté ; un enfant de
  30 ans, quand le tableau dit « 25 ans ou plus ») ou relier deux mots
  (« voiture personnelle », « véhicule personnel »).
- **Deux versions des mêmes règles** : « Mon partenaire de Pacs est décédé
  en octobre 2026 et je suis fonctionnaire de l'État » donne 5 jours (la
  règle de 2027) au lieu de 2. La date d'application n'est écrite qu'en
  tête de la fiche ; une fois la fiche découpée, le passage ne dit plus
  quand il s'applique.
- **Une question mal écrite, comptée fausse** : « J'ai pris 6 jours de
  congés annuels en février : combien de jours de fractionnement ? »
  attendait 1 jour, d'après le tableau de la fonction publique d'État. Mais
  la question ne disait pas laquelle : dans la fonction publique
  hospitalière, 6 jours en donnent 2, la réponse du modèle. L'erreur est
  dans l'annotation ; la question précise depuis « fonctionnaire de
  l'État », et les chiffres ci-dessus la comptent fausse.
- **Des calculs et des dates** : une nuit d'hôtel de 75 euros, sous un
  plafond de 90, « remboursée jusqu'à 90 euros » ; un délai de quinze jours
  redonné tel quel quand la question demande la date.
- **Une recherche manquée** : « Les jours d'absence pour enfant malade non
  utilisés peuvent-ils être reportés ? » ; la phrase « Aucun report n'est
  possible d'une année sur l'autre » arrive 53e sur 1 829 passages, noyée
  parmi ceux qui parlent du report des congés annuels.
- **Une réponse inventée** : « À partir de 2027, combien de jours d'absence
  pour le mariage de mon fils ? » → 5 jours ; la fiche ne parle que du
  mariage de l'agent.

### Comment c'est mesuré

Deux corpus, avec des questions d'agents annotées :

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
  2026 et celles qui s'appliquent à partir du 1er janvier 2027.

| Jeu | Questions (avec réponse / sans) | Versé dans le dépôt | Rôle aujourd'hui |
|---|---|---|---|
| `corpus/developpement/` | 40 (34 / 6) | avec le corpus | mise au point |
| `corpus/controle/` | 21 (16 / 5) | après le gel du code (`ca44386`) | vu, mise au point |
| `corpus/controle-2/` | 27 (21 / 6) | avant la vérification par citation (`036aaf6`) | vu, mise au point |
| `corpus/controle-3/` | 34 (22 / 12) | avant le contrôle des mots (`4347ba6`) | vu, mise au point |
| `corpus/controle-4/` | 36 (24 / 12) | avant le changement de modèle (`e557ba8`) | **mesuré une fois pour la version actuelle** |
| `corpus/service-public/questions/developpement.jsonl` | 16 (12 / 4) | avec le corpus réel (`ed1d919`) | mise au point |
| `corpus/service-public/questions/controle.jsonl` | 30 (22 / 8) | avant le changement de modèle (`ed1d919`) | **mesuré une fois pour la version actuelle** |
| `corpus/service-public/questions/controle-2.jsonl` | 36 (26 / 10) | avant la correction suivante (`c9dca9d`) | **mesuré une fois** (départage du 4 décembre), vu |
| `corpus/service-public/questions/controle-3.jsonl` | 30 (18 / 12) | avant le départage de deux modèles (`8baa2b1`) | **mesuré une fois** (départage du 4 décembre), vu |
| `corpus/controle-5/` | 40 (24 / 16) | avant le départage de deux modèles (`8baa2b1`) | **mesuré une fois** (départage du 4 décembre), vu |

La règle : un jeu neuf est versé dans le dépôt avant d'écrire le changement
qu'il mesure, puis mesuré une seule fois, code gelé. Une fois vu, il ne sert
plus qu'à la mise au point : un gain annoncé vaut pour un jeu que le
changement n'a pas pu viser. Les modèles sont rechargés avant chaque jeu.
Les questions sans réponse frôlent souvent un fait présent (le mariage de
son fils, quand la fiche ne parle que du mariage de l'agent).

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
| 04/12/2026 | Consigne renforcée (pas de « oui » ou « non » sec, le silence des extraits ne vaut pas « non ») ; départage de ministral-3 8B avec cette consigne et de mistral-nemo | 106 questions neuves : ministral 52 réponses justes sur 68 au lieu de 36, mais 12 réponses inventées sur 38 au lieu de 4, et 22 erreurs au lieu de 15. Avec mistral-nemo, la consigne renforcée ajoute des refus (jeux vus) | mistral-nemo reste par défaut ; consigne dans `consignes/renforcee.txt` |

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

**Suivre une mesure dans la console.** Pendant `rag-local evaluer`, chaque
question s'affiche dès qu'elle est traitée, avec son verdict, sa durée, la
question et le début de la réponse :

```text
Index : 33 passages en 1 s
Réponses : 21 questions, modèle mistral-nemo, contexte 0 caractères
[ 1/21] ctl-01 : juste, appuyée (1,3 s)
    À quelle heure suis-je attendu le premier jour ?
    → Le premier jour, le nouvel agent est attendu à 8 h 30 par son responsable de service.
[ 2/21] ctl-02 : juste, appuyée (1,1 s)
    Combien la commune verse-t-elle pour la prévoyance ?
    → La commune verse 12 euros par mois pour la prévoyance.
```

Les verdicts en majuscules (REFUS À TORT, FAUSSE, INVENTÉE) sont les
erreurs. Ce journal va sur la sortie d'erreur : `> resultats.txt` garde les
tableaux seuls dans un fichier, `--silencieux` le coupe. De même, le
serveur web écrit dans sa console une ligne par question posée depuis la
page (heure, refus ou réponse appuyée, durée, question, début de réponse).

Réglages par variables d'environnement : `LLM_MODEL` (défaut `mistral-nemo` ;
`mistral` pour le modèle 7B, plus léger mais qui invente davantage ;
`ministral-3:8b`, plus rapide et qui refuse rarement à tort, mais qui
invente davantage lui aussi),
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
| Modèle de langue | mistral-nemo 12B (quantifié) | invente beaucoup moins que mistral 7B quand la réponse n'est pas dans les documents ; tient avec bge-m3 dans 10 Go de mémoire graphique |
| Embeddings | bge-m3 | multilingue ; voir [HISTORIQUE.md](HISTORIQUE.md) |
| Recherche | Python pur (cosinus) | quelques milliers de passages : une base vectorielle n'apporte rien |
| API web | FastAPI, uvicorn | flux de réponse, dépôt de fichiers, peu de code |
| Page | HTML, CSS, JavaScript sans framework | rien à télécharger, rien à compiler, fonctionne hors ligne |
| Lecture PDF | pypdf | texte des PDF numériques |

## Quel matériel pour faire tourner ça ?

**La règle :** les modèles doivent tenir dans la mémoire de la carte
graphique. Ici, `mistral-nemo` 12B quantifié pèse environ 7,1 Go et `bge-m3`
1,2 Go : ensemble 8,3 Go, qui tiennent dans les 10 Go de la machine de test.
Avec une carte de 8 Go, `LLM_MODEL=mistral` (7B, 4,4 Go) tient, au prix de
plus de réponses inventées (voir [HISTORIQUE.md](HISTORIQUE.md)).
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
  question sur quatre dont la réponse est dans les documents reçoit « Je
  ne trouve pas cette information » (29 sur 114 sur les jeux neufs),
  surtout quand il faut appliquer une règle à un cas. La page montre alors
  les passages consultés.
- **Des réponses encore inventées, plus rares** : 5 sur 58 questions
  neuves sans réponse avec mistral-nemo (22 sur 53 avec mistral 7B, 12 sur
  38 avec ministral-3 8B). La vérification par citation en signale peu :
  elle montre la phrase sur laquelle la réponse s'appuie, que l'agent doit
  lire. Le contrôle des mots et le fil des titres essayés n'ont pas tenu
  (voir [HISTORIQUE.md](HISTORIQUE.md)).
- **La recherche, sur les vraies fiches** : pour les questions du dernier
  jeu, le bon passage n'est parmi les 4 transmis que 10 fois sur 18 ; la
  même règle écrite pour trois fonctions publiques, et pour 2026 puis 2027,
  multiplie les passages presque identiques.
- **Le détecteur de refus** reconnaît aussi des tournures (« les extraits
  ne mentionnent pas ») : une vraie réponse qui en contient une est
  affichée comme un refus, sans vérification. mistral-nemo n'en produit
  pas sur les jeux mesurés ; ministral-3 8B, si.
- **Les dates d'application** : quand une base contient l'ancienne et la
  nouvelle version d'une règle, le modèle peut appliquer la mauvaise ; un
  passage découpé ne dit plus à quelle période il se rapporte.
- **Calculs** fragiles : face au plafond annuel d'une indemnité ou à un
  prorata, le modèle refuse souvent plutôt que de calculer.
- **Questions écrites par l'auteur**, sur deux corpus de taille modeste :
  8 documents fictifs et 37 fiches réelles (1 829 passages). Une base plus
  grande aura plus de passages proches à départager.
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
                  contrôle des mots de la question
  web.py          API FastAPI
  static/         page HTML, CSS, JavaScript
  evaluation.py   mesure de la recherche, des réponses et de leur appui
  __main__.py     ligne de commande rag-local
tests/            tests unitaires, API et accessibilité (sans GPU ni Ollama)
outils/           vérification d'accessibilité dans le navigateur, conversion
                  des fiches de service-public.gouv.fr
corpus/           documents fictifs, fiches réelles, questions annotées, guide
consignes/        consigne renforcée, à charger avec RAG_CONSIGNE ou --consigne
docs/             vos documents (non versionnés)
ACCESSIBILITE.md  ce qui a été vérifié, critère RGAA par critère, et ce qui reste
HISTORIQUE.md     mesures des versions précédentes et des essais non retenus
```

## Tests et qualité

```sh
python -m pip install -e ".[dev]"
python -m pytest --cov
```

101 tests, sans GPU ni réseau : un faux client remplace Ollama. Ils couvrent
l'index incrémental, le découpage (avec ou sans fil des titres), le
contexte élargi autour des passages, la réponse « citation d'abord » lue au fil du JSON, la
recherche par les mots (BM25) et sa fusion avec la recherche par le sens, le journal des mesures et du serveur, la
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
