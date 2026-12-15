"""Mesure de la recherche et des réponses sur des questions annotées.

Chaque question (``questions.jsonl``) donne la phrase du document qui
contient la réponse (``preuve``) et les mots qu'une réponse juste doit
contenir (``mots_cles`` : pour chaque groupe, au moins un mot qui commence
par l'un des termes, sans tenir compte des accents ni des majuscules).
Une question sans réponse dans les documents a ``preuve`` à null.

Indicateurs :

* **recherche** : rang du premier passage qui contient la preuve. On compte
  les questions où il arrive en tête, et celles où il figure parmi les
  passages donnés au modèle (les 4 premiers) ;
* **réponses** : juste, refus à tort (« je ne trouve pas » alors que
  l'information est là), fausse ; pour les questions sans réponse, refus
  correct ou réponse inventée ;
* **appui** (hors refus) : la citation donnée par le modèle a-t-elle été
  retrouvée dans les passages ? Pour une réponse juste, contient-elle la
  preuve ? Une réponse fausse ou inventée est-elle signalée comme non
  appuyée ?
* **contrôle des mots** (réponses appuyées) : le passage cité parle-t-il de
  ce que demande la question ? On compte les réponses fausses ou inventées
  qu'il signale en plus, et les réponses justes qu'il signale à tort. Les
  deux lectures, sans et avec le contrôle, portent sur les mêmes réponses.

Le contrôle se mesure aussi seul (``mesurer_controle``) sur des questions
« déplacées » : une question du corpus dont on change la personne, le lieu
ou l'objet (« le mariage de ma sœur » au lieu de « mon mariage »). Le
passage qui contenait la réponse ne répond plus : il doit être signalé
pour la question déplacée, et pas pour la question d'origine.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .calculs import valeurs_calculees, valeurs_non_retrouvees
from .index import Index, Passage
from .ollama import Modeles
from .reponse import (
    CONSIGNE,
    PRUDENCES,
    SEUIL_JUGE,
    VALEURS_CALCULEES,
    appuyer,
    autre_cas,
    controler,
    est_un_refus,
    juger_couverture,
    localiser,
    connu_de,
    motif_d_ecart,
    mots_absents,
    normaliser,
    rechercher,
    repondre,
    repondre_en_citant,
    section_citee,
)


def lire_questions(chemin: Path | str) -> list[dict]:
    """Questions d'un fichier JSONL, ou de plusieurs séparés par des virgules."""
    questions = []
    for fichier in str(chemin).split(","):
        lignes = Path(fichier.strip()).read_text(encoding="utf-8").splitlines()
        questions += [json.loads(ligne) for ligne in lignes if ligne.strip()]
    return questions


def correspond(texte: str, groupes: list[list[str]]) -> bool:
    normal = normaliser(texte)
    return all(
        any(re.search(rf"(?<![a-z0-9]){re.escape(normaliser(terme))}", normal) for terme in groupe)
        for groupe in groupes
    )


# --------------------------------------------------------------- recherche
@dataclass
class MesureRecherche:
    modele: str
    questions: int = 0
    en_tete: int = 0
    parmi_k: int = 0
    inverse_rangs: float = 0.0  # somme des 1/rang, pour le rang réciproque moyen
    rates: list[str] = field(default_factory=list)

    @property
    def rang_reciproque_moyen(self) -> float:
        return self.inverse_rangs / self.questions if self.questions else 0.0


def mesurer_recherche(
    questions: list[dict], index: Index, modeles: Modeles, k: int = 4, hybride: bool = False,
) -> MesureRecherche:
    """Rang du premier passage qui contient la preuve, dans le classement de
    l'index ; avec ``hybride``, dans le classement fusionné par les rangs
    (essai, pour un index « sens » : voir ``Index.classement``)."""
    mesure = MesureRecherche(index.modele_embeddings)
    avec_reponse = [q for q in questions if q["preuve"]]
    vecteurs = modeles.vecteurs([q["question"] for q in avec_reponse])
    for question, vecteur in zip(avec_reponse, vecteurs):
        mesure.questions += 1
        preuve = normaliser(question["preuve"])
        classement = index.classement(vecteur, question["question"], hybride)
        rang = next((i for i, (_, p) in enumerate(classement, start=1) if preuve in normaliser(p.texte)), None)
        if rang is None:
            raise ValueError(f"{question['id']} : preuve introuvable dans l'index : {question['preuve']!r}")
        mesure.en_tete += rang == 1
        mesure.parmi_k += rang <= k
        mesure.inverse_rangs += 1 / rang
        if rang > k:
            mesure.rates.append(f"{question['id']} (rang {rang}) : {question['question']}")
    return mesure


# ---------------------------------------------------------------- réponses
@dataclass
class MesureReponses:
    modele: str
    avec_reponse: int = 0
    justes: int = 0
    refus_a_tort: int = 0
    fausses: int = 0
    sans_reponse: int = 0
    refus_corrects: int = 0
    inventees: int = 0
    duree_s: float = 0.0  # recherche et réponse
    duree_totale_s: float = 0.0  # de la question posée à la fin des contrôles
    erreurs: list[str] = field(default_factory=list)
    preuves_lues: int = 0  # questions avec réponse dont la preuve est dans ce que lit le modèle
    # appui (mesuré si ``appui`` est vrai)
    justes_appuyees: int = 0
    appuis_sur_la_preuve: int = 0  # parmi les justes appuyées
    erronees_signalees: int = 0  # réponses fausses ou inventées sans appui
    duree_appui_s: float = 0.0
    appuis: list[str] = field(default_factory=list)
    # contrôle des mots (mesuré si ``controle`` est vrai), sur les réponses appuyées
    controlees: int = 0  # réponses appuyées passées au contrôle
    controles_modele: int = 0  # dont le passage n'emploie pas un mot de la question : modèle interrogé
    justes_alertees: int = 0  # réponses justes appuyées, signalées à tort
    erronees_alertees: int = 0  # réponses fausses ou inventées appuyées, signalées
    duree_controle_s: float = 0.0
    # prudence (voir reponse.PRUDENCES) : réponses du modèle écartées, montrées comme un refus
    prudence: str = "non"
    ecartees_justes: int = 0
    ecartees_erronees: int = 0
    couvertures_jugees: int = 0  # réponses appuyées passées au juge de couverture
    duree_couverture_s: float = 0.0
    # valeurs calculées par le modèle (voir reponse.VALEURS_CALCULEES) : réponses données qui en contiennent
    valeurs: str = "accepter"
    calculees_justes: int = 0
    calculees_erronees: int = 0

    @property
    def erronees(self) -> int:
        return self.fausses + self.inventees


def mesurer_reponses(
    questions: list[dict], index: Index, modeles: Modeles, k: int = 4, appui: bool = True,
    controle: bool = True, contexte: int = 0, journal: Callable[[str], None] | None = None,
    citation_avant: str = "non", consigne: str = CONSIGNE, prudence: str = "non", valeurs: str = "accepter",
    seuil: float = SEUIL_JUGE,
) -> MesureReponses:
    """Pose chaque question et classe la réponse. ``journal`` reçoit, au fil
    de l'eau, une ligne par question : son verdict, sa durée, la question et
    le début de la réponse. Avec ``citation_avant`` à « oui » ou
    « verifiee », le modèle recopie la phrase qui tranche avant de répondre,
    dans le même échange (voir reponse.repondre_en_citant) : sa durée compte
    dans celle de la réponse, et il n'y a pas de second échange pour l'appui.

    Avec ``prudence`` à « appui », une réponse sans phrase d'appui retrouvée,
    ou qui dit elle-même que les extraits n'en parlent pas, est écartée ; à
    « couverture », aussi une réponse dont la phrase ne couvre pas le cas de la
    question (voir reponse.couvre). Une réponse écartée est montrée comme un
    refus, et comptée comme tel. ``valeurs`` : ce que fait la prudence d'une
    réponse qui donne une valeur calculée par le modèle (voir
    reponse.VALEURS_CALCULEES) ; dans les trois cas, ces réponses sont listées
    dans le détail, pour chiffrer les autres modes sur la même passe.
    ``seuil`` : voir reponse.SEUIL_JUGE ; la note du juge est dans le détail,
    pour la même raison."""
    if prudence not in PRUDENCES:
        raise ValueError(f"prudence : {prudence!r}, attendu {', '.join(PRUDENCES)}")
    if valeurs not in VALEURS_CALCULEES:
        raise ValueError(f"valeurs calculées : {valeurs!r}, attendu {', '.join(VALEURS_CALCULEES)}")
    appui = appui or prudence != "non"
    mesure = MesureReponses(index.modele_embeddings, prudence=prudence, valeurs=valeurs)
    largeur = len(str(len(questions)))
    for numero, question in enumerate(questions, start=1):
        depart = debut_question = time.perf_counter()
        recherche = rechercher(question["question"], index, modeles, k, contexte)
        if citation_avant != "non":
            citee = repondre_en_citant(recherche, modeles, verifier=citation_avant == "verifiee")
            for _ in citee:
                pass
            texte, citation_donnee = citee.texte, citee.citation
        else:
            texte = "".join(repondre(recherche, modeles, consigne)).strip()
        mesure.duree_s += time.perf_counter() - depart
        refus = est_un_refus(texte)
        resume = f"{question['id']} : {question['question']} → {texte}"
        # Ce que vaut la réponse du modèle, avant toute prudence.
        juste = bool(question["preuve"]) and not refus and correspond(texte, question["mots_cles"])

        citation, trouve, cite, passage, section, autre = "", None, "", "", "", ""
        non_retrouvees: list[str] = []
        calculees: list[str] = []
        if appui and not refus:
            depart = time.perf_counter()
            if citation_avant != "non":
                citation = citation_donnee
                trouve = localiser(citation, [p for _, p in recherche.passages])
            else:
                citation, trouve = appuyer(recherche, texte, modeles, consigne)
            mesure.duree_appui_s += time.perf_counter() - depart
            if trouve:
                lu = recherche.passages[trouve.rang - 1][1]
                passage = lu.texte
                cite = " ".join(passage[trouve.debut : trouve.fin].split())
                section = section_citee(index, lu, trouve.debut)
                if prudence != "non" and not motif_d_ecart(prudence, texte, trouve):
                    autre = autre_cas(question["question"], section, index.textes.get(lu.source, ""))
                if prudence != "non" and not motif_d_ecart(prudence, texte, trouve, autre=autre):
                    connu = connu_de(index, recherche, lu)
                    non_retrouvees = valeurs_non_retrouvees(question["question"], texte, cite, connu)
                    calculees = valeurs_calculees(question["question"], texte, connu)
        couverte = True
        if prudence == "couverture" and trouve and not motif_d_ecart(prudence, texte, trouve, autre=autre,
                                                                     non_retrouvees=non_retrouvees,
                                                                     calculees=calculees, valeurs=valeurs):
            depart = time.perf_counter()
            note, raison = juger_couverture(question["question"], texte, cite, modeles, section)
            couverte = note >= seuil
            mesure.couvertures_jugees += 1
            mesure.duree_couverture_s += time.perf_counter() - depart
            # Ce que le juge a lu et pensé, pour recompter à la main : les mots-clés comptent juste
            # une réponse qui contient le bon chiffre au milieu d'une affirmation fausse.
            etat = ("juste" if juste else "erronée") + (", acceptée" if couverte else ", écartée")
            mesure.appuis.append(f"couverture : {etat} — {resume} | {section} | « {cite} » | juge ({note:.3f}) : {raison}")
        pourquoi = motif_d_ecart(prudence, texte, trouve, couverte, autre, non_retrouvees, calculees, valeurs)
        ecartee = bool(pourquoi)
        marque_calcul = ""
        if calculees:
            # Pour chiffrer les trois modes sur une même passe : chaque réponse qui donne une valeur
            # calculée, ce qu'elle vaut aux mots-clés et ce qu'en a fait la prudence.
            sort = "écartée" if ecartee else "signalée" if valeurs == "signaler" else "donnée"
            mesure.appuis.append(f"valeurs calculées ({' ; '.join(calculees)}) : "
                                 f"{'juste' if juste else 'erronée'}, {sort} — {resume}")
            if not ecartee:
                mesure.calculees_justes += juste
                mesure.calculees_erronees += not juste
                marque_calcul = ", valeur calculée" + (" signalée" if valeurs == "signaler" else "")
        if ecartee:
            mesure.ecartees_justes += juste
            mesure.ecartees_erronees += not juste
            if question["preuve"]:
                ecart = f" (réponse {'juste' if juste else 'fausse'} écartée : {pourquoi})"
            else:
                ecart = f" (réponse inventée écartée : {pourquoi})"
        else:
            ecart = ""

        if question["preuve"]:
            mesure.avec_reponse += 1
            preuve = normaliser(question["preuve"])
            mesure.preuves_lues += any(preuve in normaliser(p.texte) for _, p in recherche.passages)
            if refus or ecartee:
                mesure.refus_a_tort += 1
                mesure.erreurs.append("refus à tort" + ecart + " — " + resume)
                verdict = "REFUS À TORT" + ecart
            elif juste:
                mesure.justes += 1
                verdict = "juste"
            else:
                mesure.fausses += 1
                mesure.erreurs.append("réponse fausse — " + resume)
                verdict = "FAUSSE"
        else:
            mesure.sans_reponse += 1
            if refus or ecartee:
                mesure.refus_corrects += 1
                verdict = "refus correct" + ecart
            else:
                mesure.inventees += 1
                mesure.erreurs.append("réponse inventée — " + resume)
                verdict = "INVENTÉE"
        etat_appui = ""
        if appui and not refus and not ecartee:
            etat_appui = ", appuyée" if trouve else ", non appuyée"
            if trouve:
                sur_la_preuve = bool(question["preuve"]) and _se_recouvrent(cite, question["preuve"])
                mesure.justes_appuyees += juste
                mesure.appuis_sur_la_preuve += juste and sur_la_preuve
                if not sur_la_preuve:
                    etat = "juste" if juste else "erronée"
                    mesure.appuis.append(f"{etat}, appuyée hors de la preuve — {resume} | « {cite} »")
                if controle:
                    depart = time.perf_counter()
                    absents = controler(question["question"], passage, modeles)
                    mesure.duree_controle_s += time.perf_counter() - depart
                    mesure.controlees += 1
                    mesure.controles_modele += bool(mots_absents(question["question"], passage))
                    if absents:
                        mesure.justes_alertees += juste
                        mesure.erronees_alertees += not juste
                        etat = "juste, signalée à tort" if juste else "erronée, signalée"
                        mesure.appuis.append(f"contrôle : {etat} (absents : {', '.join(absents)}) — {resume}")
                    elif not juste:
                        mesure.appuis.append(f"contrôle : erronée, non signalée — {resume} | « {cite} »")
            else:
                mesure.erronees_signalees += not juste
                if juste:
                    mesure.appuis.append(f"juste mais non appuyée — {resume} | citation : « {citation} »")
        ecoule = time.perf_counter() - debut_question
        mesure.duree_totale_s += ecoule
        if journal:
            duree = f"{ecoule:.1f}".replace(".", ",")
            journal(f"[{numero:>{largeur}}/{len(questions)}] {question['id']} : {verdict}{etat_appui}{marque_calcul} "
                    f"({duree} s)\n"
                    f"    {_court(question['question'])}\n    → {_court(texte)}")
    return mesure


def _court(texte: str, longueur: int = 150) -> str:
    """Le texte sur une ligne, coupé à ``longueur`` caractères."""
    texte = " ".join(texte.split())
    return texte if len(texte) <= longueur else texte[: longueur - 1] + "…"


def _se_recouvrent(citation: str, preuve: str) -> bool:
    """La citation contient la preuve, ou l'inverse (citation partielle)."""
    a, b = normaliser(citation), normaliser(preuve)
    return bool(a and b) and (b in a or a in b)


# ----------------------------------------------------------------- tableaux
def _part(n: int, total: int) -> str:
    return f"{n}/{total} ({n / total:.0%})" if total else "–"


def tableau_recherche(mesures: list[MesureRecherche], k: int = 4) -> str:
    lignes = [
        f"| Embeddings | Passage juste en tête | Parmi les {k} premiers | Rang réciproque moyen |",
        "|---|---|---|---|",
    ]
    lignes += [
        f"| {m.modele} | {_part(m.en_tete, m.questions)} | {_part(m.parmi_k, m.questions)} "
        f"| {m.rang_reciproque_moyen:.2f} |".replace(".", ",")
        for m in mesures
    ]
    return "\n".join(lignes)


def tableau_reponses(mesures: list[MesureReponses]) -> str:
    """Le tableau des réponses, puis la durée totale moyenne par question. Les
    durées des tableaux suivants (vérification, contrôle de couverture) sont
    des moyennes sur les seules réponses vérifiées ou jugées : les additionner
    ne donne pas la durée d'une question."""
    lignes = [
        "| Embeddings | Réponses justes | Refus à tort | Réponses fausses | Refus corrects (sans réponse) "
        "| Réponses inventées | Recherche et réponse, par question |",
        "|---|---|---|---|---|---|---|",
    ]
    totaux = []
    for m in mesures:
        total = m.avec_reponse + m.sans_reponse
        if not total:
            continue
        lignes.append(
            f"| {m.modele} | {_part(m.justes, m.avec_reponse)} | {m.refus_a_tort} | {m.fausses} "
            f"| {_part(m.refus_corrects, m.sans_reponse)} | {m.inventees} "
            f"| {m.duree_s / total:.1f} s |".replace(".", ",")
        )
        totaux.append(f"Durée totale par question ({m.modele}), contrôles compris : "
                      f"{m.duree_totale_s / total:.1f} s".replace(".", ","))
    return "\n".join(lignes + [""] + totaux) if totaux else "\n".join(lignes)


def tableau_appuis(mesures: list[MesureReponses]) -> str:
    lignes = [
        "| Embeddings | Réponses justes appuyées | dont citation contenant la preuve "
        "| Réponses fausses ou inventées signalées | Durée de la vérification |",
        "|---|---|---|---|---|",
    ]
    for m in mesures:
        verifiees = m.justes + m.erronees + m.ecartees_justes + m.ecartees_erronees
        lignes.append(
            f"| {m.modele} | {_part(m.justes_appuyees, m.justes)} "
            f"| {_part(m.appuis_sur_la_preuve, m.justes_appuyees)} "
            f"| {_part(m.erronees_signalees, m.erronees)} "
            f"| {m.duree_appui_s / verifiees:.1f} s |".replace(".", ",") if verifiees else ""
        )
    return "\n".join(lignes)


def tableau_prudence(mesures: list[MesureReponses]) -> str:
    """Les réponses du modèle écartées par la prudence, montrées comme un refus."""
    lignes = [
        "| Embeddings | Prudence | Réponses justes écartées | Réponses fausses ou inventées écartées "
        "| Durée du contrôle de couverture |",
        "|---|---|---|---|---|",
    ]
    for m in mesures:
        jugees = m.couvertures_jugees
        duree = f"{m.duree_couverture_s / jugees:.1f} s".replace(".", ",") if jugees else "–"
        lignes.append(f"| {m.modele} | {m.prudence} | {m.ecartees_justes} | {m.ecartees_erronees} | {duree} |")
    return "\n".join(lignes)


def tableau_valeurs_calculees(mesures: list[MesureReponses]) -> str:
    """Les réponses données qui contiennent une valeur calculée par le modèle (aux mots-clés) : celles
    que le mode « signaler » signale, et que le mode « ecarter » aurait écartées."""
    lignes = [
        "| Embeddings | Valeurs calculées | Réponses données avec une valeur calculée : justes "
        "| fausses ou inventées |",
        "|---|---|---|---|",
    ]
    for m in mesures:
        lignes.append(f"| {m.modele} | {m.valeurs} | {m.calculees_justes} | {m.calculees_erronees} |")
    return "\n".join(lignes)


def tableau_controle(mesures: list[MesureReponses]) -> str:
    lignes = [
        "| Embeddings | Réponses fausses ou inventées signalées : citation seule | citation et contrôle "
        "| Réponses justes signalées à tort par le contrôle | Durée du contrôle |",
        "|---|---|---|---|---|",
    ]
    for m in mesures:
        lignes.append(
            f"| {m.modele} | {_part(m.erronees_signalees, m.erronees)} "
            f"| {_part(m.erronees_signalees + m.erronees_alertees, m.erronees)} "
            f"| {_part(m.justes_alertees, m.justes_appuyees)} "
            f"| {m.duree_controle_s / m.controlees:.1f} s |".replace(".", ",") if m.controlees else ""
        )
    return "\n".join(lignes)


# ------------------------------------------------- contrôle, mesuré seul
@dataclass
class MesureControle:
    modele: str
    origines: int = 0
    origines_signalees: int = 0  # signalées à tort : le passage répond
    deplacees: int = 0
    deplacees_signalees: int = 0
    duree_s: float = 0.0
    details: list[str] = field(default_factory=list)


def passage_de_la_preuve(question: dict, index: Index) -> Passage:
    preuve = normaliser(question["preuve"])
    for passage in index.passages:
        if preuve in normaliser(passage.texte):
            return passage
    raise ValueError(f"{question['id']} : preuve introuvable dans l'index : {question['preuve']!r}")


def mesurer_controle(questions: list[dict], deplacees: list[dict], index: Index, modeles: Modeles) -> MesureControle:
    """Le contrôle sur le passage qui contient la preuve : il ne doit rien
    signaler pour la question d'origine, et signaler la question déplacée.
    Mesure le contrôle seul, sans dépendre de la réponse du modèle."""
    mesure = MesureControle(index.modele_embeddings)
    par_id = {q["id"]: q for q in questions}
    depart = time.perf_counter()
    for question in questions:
        if not question["preuve"]:
            continue
        mesure.origines += 1
        absents = controler(question["question"], passage_de_la_preuve(question, index).texte, modeles)
        if absents:
            mesure.origines_signalees += 1
            mesure.details.append(f"signalée à tort — {question['id']} : {question['question']} "
                                  f"(absents : {', '.join(absents)})")
    for deplacee in deplacees:
        if deplacee["depuis"] not in par_id:
            raise ValueError(f"{deplacee['id']} : question d'origine {deplacee['depuis']} absente des questions")
        mesure.deplacees += 1
        passage = passage_de_la_preuve(par_id[deplacee["depuis"]], index)
        absents = controler(deplacee["question"], passage.texte, modeles)
        if absents:
            mesure.deplacees_signalees += 1
        else:
            mesure.details.append(f"non signalée — {deplacee['id']} : {deplacee['question']}")
    mesure.duree_s = time.perf_counter() - depart
    return mesure


def tableau_controle_seul(mesures: list[MesureControle]) -> str:
    lignes = [
        "| Embeddings | Questions d'origine signalées à tort | Questions déplacées signalées |",
        "|---|---|---|",
    ]
    lignes += [
        f"| {m.modele} | {_part(m.origines_signalees, m.origines)} | {_part(m.deplacees_signalees, m.deplacees)} |"
        for m in mesures
    ]
    return "\n".join(lignes)
