"""Question → passages → réponse du modèle → phrase qui l'appuie.

Les sources affichées viennent de la recherche, pas du modèle : un modèle de
7 milliards de paramètres numérote souvent mal ses références. Quand la
réponse n'est pas dans les passages, la consigne lui impose une phrase fixe,
que le code sait reconnaître (et l'interface afficher comme telle).

Une fois la réponse écrite, le modèle doit recopier la phrase des passages
qui la justifie. Le code cherche cette citation dans les passages, à
quelques mots près : retrouvée, elle est surlignée pour que l'agent vérifie
la réponse d'un coup d'œil ; introuvable ou absente, la réponse est
signalée comme non appuyée. Une citation retrouvée prouve que la phrase
existe, pas que la réponse en découle : le contrôle des mots (en fin de
fichier) signale une réponse dont le passage ne parle pas de ce que la
question demande.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from .calculs import valeurs_calculees, valeurs_non_retrouvees
from .documents import avec_fil, elargir, fil_des_titres
from .index import Index, Passage
from .ollama import Modeles, ModelesNotes

REFUS = "Je ne trouve pas cette information dans les documents."

#: Mise au point avec mistral-nemo, trop littéral avec une consigne plus
#: courte : il refusait de répondre dès que les extraits employaient d'autres
#: mots que la question, ou qu'il fallait appliquer une règle générale à un cas
#: (voir le README). Les exemples viennent des jeux de mise au point.
_REGLES = (
    "Tu es l'assistant documentaire d'une administration. Réponds à la QUESTION en français, en une à trois phrases, "
    "en t'appuyant uniquement sur les EXTRAITS. N'ajoute aucun numéro de référence. "
    "Les extraits emploient souvent d'autres mots que la question (« vidéosurveillance » pour « vidéoprotection ») "
    "et énoncent des règles générales : applique-les au cas de la question (les policiers municipaux relèvent de "
    "« la police municipale »). À une question fermée (« Puis-je… ? », « Est-ce… ? »), réponds par oui ou par non "
    "quand une règle des extraits tranche. "
)
#: La consigne du programme depuis le 4 décembre 2026, mise au point avec
#: ministral-3 (8 milliards de paramètres) sur les jeux déjà vus, puis mesurée
#: une fois sur 106 questions neuves (voir HISTORIQUE.md). Par rapport aux
#: règles ci-dessus, gardées dans ``consignes/mistral-nemo.txt`` : ne pas
#: étendre une règle à un cas voisin, pas de « oui » ou « non » sec, et le
#: silence des extraits ne vaut pas « non ».
CONSIGNE = (
    "Tu es l'assistant documentaire d'une administration. Réponds à la QUESTION en français, en une à trois phrases, "
    "en t'appuyant uniquement sur les EXTRAITS. N'ajoute aucun numéro de référence. "
    "Les extraits emploient souvent d'autres mots que la question (« vidéosurveillance » pour « vidéoprotection ») "
    "et énoncent des règles générales : applique-les au cas de la question (les policiers municipaux relèvent de "
    "« la police municipale »), mais ne les étends pas à un cas voisin qu'elles ne couvrent pas (un autre membre de "
    "la famille, un autre objet, une autre période). "
    "À une question fermée (« Puis-je… ? », « Est-ce… ? »), réponds par oui ou par non quand une règle des extraits "
    "tranche, puis donne cette règle. Ne réponds jamais par un simple « oui » ou « non » sans la règle qui le "
    "justifie. "
    "Le silence des extraits ne vaut pas « non » : ne réponds « non » que si un extrait l'énonce (une interdiction, "
    "une exclusion, une condition non remplie). "
    f"Si aucun extrait ne traite du cas de la question, écris exactement : « {REFUS} »"
)

#: Variante « citation d'abord » (voir ``repondre_en_citant``) : les mêmes
#: règles, mais le modèle recopie la phrase qui tranche avant de répondre.
CONSIGNE_CITATION_AVANT = _REGLES + (
    "Réponds en JSON. Dans « citation », recopie d'abord mot pour mot, sans le numéro ni la source, la ou les "
    "phrases des EXTRAITS qui tranchent la question. Dans « reponse », écris ensuite ta réponse, tirée de cette "
    "citation. Si aucun extrait ne traite du cas de la question, laisse « citation » vide et écris dans "
    f"« reponse » exactement : « {REFUS} »"
)
#: L'ordre des propriétés est celui dans lequel le modèle les écrit.
SCHEMA_CITATION_AVANT = {
    "type": "object",
    "properties": {"citation": {"type": "string"}, "reponse": {"type": "string"}},
    "required": ["citation", "reponse"],
}
#: Variante vérifiée : entre la citation et la réponse, le modèle dit si la
#: citation couvre le cas de la question ; « non » impose le refus (le code
#: l'applique, quoi que le modèle écrive ensuite). L'exemple n'est tiré
#: d'aucun jeu de questions.
CONSIGNE_CITATION_VERIFIEE = _REGLES + (
    "Réponds en JSON. Dans « citation », recopie d'abord mot pour mot, sans le numéro ni la source, la ou les "
    "phrases des EXTRAITS qui tranchent la question. Dans « cas_couvert », écris « oui » si cette citation "
    "s'applique au cas de la question : elle le nomme, ou énonce une règle générale qui l'inclut. Écris « non » si "
    "elle ne traite que d'un cas voisin (une règle sur le décès d'un parent ne dit rien du décès d'un ami), ou si "
    "aucun extrait ne traite du cas de la question. Dans « reponse », écris ensuite ta réponse, tirée de la "
    f"citation ; si « cas_couvert » vaut « non », écris exactement : « {REFUS} »"
)
SCHEMA_CITATION_VERIFIEE = {
    "type": "object",
    "properties": {
        "citation": {"type": "string"},
        "cas_couvert": {"type": "string", "enum": ["oui", "non"]},
        "reponse": {"type": "string"},
    },
    "required": ["citation", "cas_couvert", "reponse"],
}
_CAS_NON_COUVERT = re.compile(r'(?<!\\)"cas_couvert"\s*:\s*"non"')


def normaliser(texte: str) -> str:
    """Minuscules, sans accents ni ponctuation, espaces simples."""
    texte = unicodedata.normalize("NFD", texte.casefold().replace("œ", "oe"))
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", texte))


#: Seule la phrase imposée par la consigne est un refus. Les tournures comme
#: « les extraits ne mentionnent pas… » étaient reconnues jusqu'au
#: 4 décembre 2026 ; avec ministral-3, elles figuraient surtout dans de vraies
#: réponses (« Non, … car les extraits ne mentionnent pas… »), alors affichées
#: comme des refus, sans vérification. Une réponse qui ne contient pas la
#: phrase passe désormais par la vérification, comme toute réponse.
_REFUS = normaliser(REFUS.removesuffix(" dans les documents."))
#: La phrase doit venir en tête, à quelques mots près (« Non, je ne trouve
#: pas… », « Je suis désolé, mais je ne trouve pas… ») : une réponse qui
#: affirme d'abord (« Non, ce temps ne compte pas… ») et ajoute la phrase
#: ensuite est une réponse, et se vérifie comme telle.
MOTS_AVANT_REFUS = 6


def est_un_refus(reponse: str) -> bool:
    avant, trouve, _ = normaliser(reponse).partition(_REFUS)
    return bool(trouve) and len(avant.split()) <= MOTS_AVANT_REFUS


def messages(question: str, passages: list[Passage], consigne: str = CONSIGNE) -> list[dict[str, str]]:
    extraits = "\n\n".join(f"[{i}] (source : {p.source})\n{p.texte}" for i, p in enumerate(passages, start=1))
    return [
        {"role": "system", "content": consigne},
        {"role": "user", "content": f"EXTRAITS :\n{extraits}\n\nQUESTION : {question}"},
    ]


@dataclass
class Recherche:
    question: str
    #: Ce que le modèle lit, dans l'ordre de la recherche : les passages
    #: trouvés, ou les morceaux élargis autour d'eux (voir ``elargir_passages``).
    passages: list[tuple[float, Passage]]
    #: Les passages trouvés, tels qu'ils sont indexés.
    trouves: list[tuple[float, Passage]] = field(default_factory=list)


def rechercher(question: str, index: Index, modeles: Modeles, nombre: int = 4, contexte: int = 0) -> Recherche:
    """Les ``nombre`` passages les plus proches de la question ; avec
    ``contexte``, ce que le modèle lit est élargi autour d'eux, jusqu'à
    ``contexte`` caractères par passage."""
    if index.modele_embeddings != modeles.modele_embeddings:
        raise ValueError(
            f"L'index a été construit avec {index.modele_embeddings} et la question serait "
            f"vectorisée avec {modeles.modele_embeddings} : réindexez."
        )
    vecteur = modeles.vecteurs([question])[0]
    trouves = index.rechercher(vecteur, nombre, question)
    passages = elargir_passages(trouves, index, contexte) if contexte > 0 else trouves
    return Recherche(question, passages, trouves)


def elargir_passages(trouves: list[tuple[float, Passage]], index: Index, taille_max: int) -> list[tuple[float, Passage]]:
    """Chaque passage trouvé, élargi aux sections qui l'entourent (voir
    documents.elargir) et précédé du fil des titres dont il relève. Les
    morceaux de deux passages voisins d'un même document qui se touchent
    sont fusionnés, au rang du premier : le modèle ne lit pas deux fois le
    même texte. Un passage dont la position est inconnue reste tel quel."""
    # (score, passage trouvé, début, fin) ; début à -1 : passage gardé tel quel.
    morceaux: list[tuple[float, Passage, int, int]] = []
    for score, passage in trouves:
        texte = index.textes.get(passage.source)
        if texte is None or passage.debut < 0:
            morceaux.append((score, passage, -1, -1))
            continue
        debut, fin = elargir(texte, passage.debut, passage.fin, taille_max)
        touches = [
            i for i, (_, autre, a, b) in enumerate(morceaux)
            if a >= 0 and autre.source == passage.source and debut <= b and a <= fin
        ]
        if not touches:
            morceaux.append((score, passage, debut, fin))
            continue
        # Les morceaux déjà retenus ne se touchent pas entre eux : leur union
        # avec le nouveau n'en touche pas d'autre.
        premier = morceaux[touches[0]]
        debut = min([debut] + [morceaux[i][2] for i in touches])
        fin = max([fin] + [morceaux[i][3] for i in touches])
        morceaux[touches[0]] = (premier[0], premier[1], debut, fin)
        for i in reversed(touches[1:]):
            del morceaux[i]
    return [
        (score, passage if debut < 0 else Passage(
            passage.source, avec_fil(index.textes[passage.source], debut, fin), [], debut=debut, fin=fin))
        for score, passage, debut, fin in morceaux
    ]


def lire_consigne(chemin: Path | None) -> str:
    """La consigne donnée au modèle : ``CONSIGNE``, ou le texte d'un fichier
    pour essayer une variante sans toucher au code (``RAG_CONSIGNE``,
    ``evaluer --consigne``). Les retours à la ligne du fichier comptent comme
    des espaces. Elle doit contenir la phrase de refus, que le programme
    reconnaît pour compter les refus."""
    if chemin is None:
        return CONSIGNE
    texte = " ".join(Path(chemin).read_text(encoding="utf-8").split())
    if REFUS not in texte:
        raise ValueError(f"{chemin} : la consigne doit contenir la phrase de refus « {REFUS} »")
    return texte


def repondre(recherche: Recherche, modeles: Modeles, consigne: str = CONSIGNE) -> Iterator[str]:
    """La réponse, morceau par morceau."""
    if not recherche.passages:
        yield REFUS
        return
    yield from modeles.repondre(messages(recherche.question, [p for _, p in recherche.passages], consigne))


# --------------------------------------------------------- citation d'abord
#: La clé « reponse » du JSON, hors d'une chaîne (où ses guillemets seraient échappés).
_CLE_REPONSE = re.compile(r'(?<!\\)"reponse"\s*:\s*"')


def _reponse_partielle(brut: str) -> str | None:
    """Le début de la valeur de « reponse » déjà écrit dans le JSON brut,
    décodé ; None tant que la clé n'est pas arrivée. Un échappement pas
    encore complet (« \\ » seul, « \\u00 ») est laissé pour la suite."""
    cle = _CLE_REPONSE.search(brut)
    if cle is None:
        return None
    valeur = brut[cle.end():]
    i, fin = 0, len(valeur)
    while i < len(valeur):
        if valeur[i] == '"':
            fin = i
            break
        if valeur[i] == "\\":
            longueur = 6 if valeur[i + 1 : i + 2] == "u" else 2
            if i + longueur > len(valeur):
                fin = i
                break
            i += longueur
            continue
        i += 1
    try:
        return json.loads(f'"{valeur[:fin]}"', strict=False)
    except ValueError:
        return None


class ReponseCitee:
    """Réponse « citation d'abord », lue au fil de l'eau. Itérer donne les
    morceaux de la réponse dès qu'ils s'écrivent (la citation, écrite avant,
    n'est pas montrée) ; ``citation`` et ``texte`` sont complets à la fin.
    Quand le modèle a écrit « cas_couvert » : « non » (variante vérifiée), la
    réponse est le refus, quoi qu'il écrive ensuite."""

    def __init__(self, morceaux: Iterable[str]) -> None:
        self._morceaux = morceaux
        self.brut = ""
        self.citation = ""
        self.texte = ""
        self.cas_couvert = True

    def __iter__(self) -> Iterator[str]:
        emis = ""
        for morceau in self._morceaux:
            self.brut += morceau
            if _CAS_NON_COUVERT.search(self.brut):
                self.cas_couvert = False
            if not self.cas_couvert:
                continue  # le refus est donné à la fin
            lu = _reponse_partielle(self.brut)
            if lu is not None and len(lu) > len(emis) and lu.startswith(emis):
                yield lu[len(emis):]
                emis = lu
        try:
            donnees = json.loads(self.brut, strict=False)
            self.citation = str(donnees.get("citation") or "").strip()
            self.texte = str(donnees.get("reponse") or "").strip()
        except (ValueError, AttributeError):  # réponse coupée ou illisible : ce qui a pu être lu
            self.texte = emis.strip()
        if not self.cas_couvert:
            self.texte = REFUS
        if self.texte.startswith(emis.strip()) and len(self.texte) > len(emis.strip()):
            yield self.texte[len(emis.strip()):]


def repondre_en_citant(recherche: Recherche, modeles: Modeles, verifier: bool = False) -> ReponseCitee:
    """Le modèle recopie d'abord la phrase des passages qui tranche la
    question, puis répond, dans un seul échange contraint par un schéma
    JSON : la réponse s'écrit après la règle dont elle découle, et la
    citation à vérifier vient du même échange (voir ``localiser``). Avec
    ``verifier``, il dit entre les deux si la citation couvre le cas posé."""
    if not recherche.passages:
        return ReponseCitee([json.dumps({"citation": "", "reponse": REFUS}, ensure_ascii=False)])
    consigne, schema = (
        (CONSIGNE_CITATION_VERIFIEE, SCHEMA_CITATION_VERIFIEE) if verifier
        else (CONSIGNE_CITATION_AVANT, SCHEMA_CITATION_AVANT)
    )
    echanges = messages(recherche.question, [p for _, p in recherche.passages], consigne)
    return ReponseCitee(modeles.repondre(echanges, schema))


# ------------------------------------------------------------------ appui
#: Posée à la suite de la réponse, dans le même échange : Ollama réutilise
#: alors les extraits déjà lus au lieu de les relire.
CONSIGNE_APPUI = (
    "Recopie mot pour mot, sans rien reformuler, la phrase des extraits qui justifie ta réponse, "
    "sans le numéro ni la source de l'extrait. "
    "Si aucune phrase des extraits ne la justifie, renvoie une citation vide."
)
#: Ce que le modèle recopie parfois de l'en-tête de l'extrait : « [1] (source : conges.md) ».
_EN_TETE = re.compile(r"^\s*(?:\[\d+\]\s*)?(?:\(source\s*:[^)]*\)\s*)?")
SCHEMA_APPUI = {
    "type": "object",
    "properties": {"citation": {"type": "string"}},
    "required": ["citation"],
}
#: Ressemblance minimale (0 à 1) entre la citation et un morceau de passage :
#: le modèle recopie rarement à la lettre (ponctuation, article oublié).
SEUIL_APPUI = 0.8
#: En dessous, une citation (« deux jours ») se retrouverait n'importe où.
MOTS_MIN_APPUI = 4


@dataclass
class Appui:
    """Morceau d'un passage qui appuie la réponse."""

    rang: int  # 1 pour le passage le plus proche de la question
    debut: int  # position dans le texte du passage, en caractères
    fin: int
    ressemblance: float


def _mots(texte: str) -> list[tuple[str, int, int]]:
    """Mots normalisés du texte, avec leur position dans le texte d'origine."""
    mots = []
    for trouve in re.finditer(r"[^\W_]+", texte):
        for mot in normaliser(trouve.group()).split():
            mots.append((mot, trouve.start(), trouve.end()))
    return mots


#: Fin de phrase dans une citation.
_FIN_DE_PHRASE = re.compile(r"(?<=[.!?;])\s+")


def localiser(citation: str, passages: list[Passage]) -> Appui | None:
    """Le morceau de passage qui correspond à la citation, ou None.

    La citation est d'abord cherchée d'un seul tenant. Le modèle assemble
    parfois des phrases non contiguës d'un même passage (la première et la
    troisième) : chaque phrase est alors cherchée à part, et si toutes se
    retrouvent dans le même passage, on retient le morceau qui va de la
    première à la dernière."""
    citation = _EN_TETE.sub("", citation, count=1)
    entiere = _chercher(normaliser(citation).split(), passages)
    if entiere:
        return entiere
    phrases = [normaliser(p).split() for p in _FIN_DE_PHRASE.split(citation)]
    phrases = [p for p in phrases if len(p) >= MOTS_MIN_APPUI]
    if len(phrases) < 2:
        return None
    trouvees = [_chercher(p, passages) for p in phrases]
    if any(t is None for t in trouvees):
        return None
    morceaux = [t for t in trouvees if t]
    if len({t.rang for t in morceaux}) > 1:
        return None
    return Appui(
        morceaux[0].rang,
        min(t.debut for t in morceaux),
        max(t.fin for t in morceaux),
        min(t.ressemblance for t in morceaux),
    )


def _chercher(cible: list[str], passages: list[Passage]) -> Appui | None:
    """La fenêtre de passage la plus proche de la suite de mots, si elle l'est
    assez. On compare la citation à chaque fenêtre de longueur voisine de
    chaque passage : quelques milliers de comparaisons pour 4 passages de
    500 caractères, quelques millisecondes."""
    n = len(cible)
    if n < MOTS_MIN_APPUI:
        return None
    comparateur = SequenceMatcher(None, autojunk=False)
    comparateur.set_seq2(cible)
    meilleur: Appui | None = None
    score_max = 0.0
    for rang, passage in enumerate(passages, start=1):
        mots = _mots(passage.texte)
        suite = [m for m, _, _ in mots]
        for debut in range(len(suite)):
            for taille in range(max(1, n - 3), min(n + 3, len(suite) - debut) + 1):
                comparateur.set_seq1(suite[debut : debut + taille])
                if comparateur.real_quick_ratio() <= score_max or comparateur.quick_ratio() <= score_max:
                    continue
                score = comparateur.ratio()
                if score > score_max:
                    score_max = score
                    meilleur = Appui(rang, mots[debut][1], mots[debut + taille - 1][2], score)
    return meilleur if meilleur and meilleur.ressemblance >= SEUIL_APPUI else None


def demander_citation(recherche: Recherche, reponse: str, modeles: Modeles, consigne: str = CONSIGNE) -> str:
    """La phrase des passages que le modèle donne pour justifier sa réponse. L'échange
    reprend la consigne de la réponse : c'est la suite de la même conversation."""
    echanges = messages(recherche.question, [p for _, p in recherche.passages], consigne) + [
        {"role": "assistant", "content": reponse},
        {"role": "user", "content": CONSIGNE_APPUI},
    ]
    try:
        citation = json.loads(modeles.repondre_json(echanges, SCHEMA_APPUI)).get("citation", "")
    except (ValueError, AttributeError):
        return ""
    return citation if isinstance(citation, str) else ""


def appuyer(
    recherche: Recherche, reponse: str, modeles: Modeles, consigne: str = CONSIGNE
) -> tuple[str, Appui | None]:
    """(citation donnée par le modèle, morceau de passage retrouvé ou None)."""
    if not recherche.passages:
        return "", None
    citation = demander_citation(recherche, reponse, modeles, consigne)
    return citation, localiser(citation, [p for _, p in recherche.passages])


# -------------------------------------------------------------- couverture
# Une phrase retrouvée prouve qu'elle existe, pas qu'elle dise ce qu'affirme
# la réponse pour le cas posé : « obligatoire uniquement pour la messagerie »
# ne dit rien du VPN. Avec la prudence « couverture », un échange court et
# séparé (question, réponse, phrase et titres de la section où elle se
# trouve : pas les extraits) demande au modèle si la phrase justifie la
# réponse pour ce cas ; sinon, la réponse est écartée et l'agent reçoit le
# refus, avec les passages à lire. Les titres disent souvent à qui la phrase
# s'applique (« Fonction publique territoriale »), quand le passage de 500
# caractères ne le dit plus.

PRUDENCES = ("non", "appui", "couverture")

#: Probabilité à partir de laquelle le « oui » du juge de couverture compte :
#: un « oui » à 60 % est le plus souvent une erreur. Réglé sur les jeux déjà
#: vus (voir HISTORIQUE.md) : plus haut, moins d'erreurs et plus de refus. À
#: 0,5, le verdict du juge seul, comme avant le 15 décembre 2026.
SEUIL_JUGE = 0.7

#: Ce que fait la prudence d'une réponse qui donne une valeur calculée par le
#: modèle (voir ``calculs.valeurs_calculees``) que le code sait refaire :
#: « accepter » (le calcul refait suffit), « signaler » (la réponse est donnée
#: avec un avertissement) ou « ecarter » (la réponse devient le refus). Une
#: valeur que le code ne sait pas refaire est écartée dans les trois cas.
VALEURS_CALCULEES = ("accepter", "signaler", "ecarter")

#: Une réponse qui dit elle-même que les extraits ne parlent pas de ce qui est
#: demandé tire sa conclusion de leur silence (« Non, … Les extraits ne
#: mentionnent pas de report pour les RTT ») : avec la prudence, elle est
#: écartée comme une réponse sans appui.
_SILENCE = re.compile(
    r"\b(extraits?|documents?|textes?|fiches?|regles?|informations?)\b[^.]{0,40}?"
    r"\b(ne|n')\s?(mentionn|precis|indiqu|evoqu|parl|contien|trait|abord|specifi)\w*\s+(pas|rien|aucun)"
    r"|\bpas\s+explicitement\b|\baucune\s+mention\b"
)


def sans_gras(texte: str) -> str:
    """Le texte sans les marques de gras du Markdown (« **deux jours** »), que
    ministral-3 emploie et qu'une console afficherait telles quelles."""
    return texte.replace("**", "")


def avoue_le_silence(reponse: str) -> bool:
    """Vrai si la réponse dit que les extraits ne parlent pas de ce qui est demandé."""
    sans_accents = "".join(c for c in unicodedata.normalize("NFD", reponse.casefold())
                           if unicodedata.category(c) != "Mn")
    return bool(_SILENCE.search(sans_accents))


#: Le juge remplit d'abord ce qu'affirme la réponse et ce que dit la phrase :
#: sans ces deux champs, il concluait parfois « non » après une raison qui
#: disait « oui ». Les règles de vérification visent les erreurs qu'il
#: laissait passer sur les jeux de mise au point : un calcul faux, un « non »
#: tiré du silence de la phrase, une invitation prise pour une obligation, la
#: règle d'une autre fonction publique ou d'une autre période.
CONSIGNE_COUVERTURE = (
    "Tu vérifies la réponse d'un assistant avant qu'elle soit donnée à un agent public. On te donne la QUESTION, "
    "la RÉPONSE de l'assistant et la PHRASE des documents qu'il cite pour la justifier, précédée de la SECTION où "
    "elle se trouve (titre de la fiche, puis titres des parties dont elle relève : ils disent souvent à quelle "
    "fonction publique, quel statut ou quelle période la PHRASE s'applique). Remplis dans l'ordre :\n"
    "- « affirmation » : ce que la RÉPONSE affirme, en une phrase courte ;\n"
    "- « phrase_dit » : ce que la PHRASE dit, et pour quel cas ;\n"
    "- « justifiee » : « oui » si l'affirmation découle de la PHRASE pour le cas de la QUESTION : la PHRASE "
    "l'énonce, ou énonce une règle qui inclut ce cas et dont l'affirmation se déduit par une comparaison ou un "
    "calcul simple (juste). « non » si l'affirmation ajoute un fait ou un chiffre que la PHRASE ne contient pas, "
    "contredit la PHRASE, applique la PHRASE à un cas voisin qu'elle ne couvre pas (autre personne, autre "
    "situation, autre période, autre objet), ou répond « non » parce que la PHRASE parle d'autre chose.\n"
    "Règles de vérification, à appliquer avant de répondre « oui » :\n"
    "- si l'affirmation contient un calcul ou une comparaison de nombres, de dates ou d'âges, refais-le "
    "toi-même : s'il est faux, « non » ;\n"
    "- une affirmation négative (« non », « ne … pas », « aucun », « uniquement », « seulement ») n'est "
    "justifiée que si la PHRASE énonce elle-même l'interdiction, l'exclusion ou la limite pour ce cas ; "
    "le silence de la PHRASE ne justifie pas un « non » ;\n"
    "- une invitation ou une possibilité ne vaut pas une obligation, ni l'inverse ;\n"
    "- si la QUESTION précise une fonction publique, un statut, une date ou une année, et que la PHRASE vise "
    "un autre cas ou une autre période, « non »."
)
SCHEMA_COUVERTURE = {
    "type": "object",
    "properties": {
        "affirmation": {"type": "string"},
        "phrase_dit": {"type": "string"},
        "justifiee": {"type": "string", "enum": ["oui", "non"]},
    },
    "required": ["affirmation", "phrase_dit", "justifiee"],
}


def section_citee(index: Index, passage: Passage, decalage: int = 0) -> str:
    """Les titres dont relève la phrase citée (titre de la fiche › partie ›
    sous-partie), ``decalage`` caractères après le début du passage ; vide si
    la position du passage dans son document est inconnue."""
    texte = index.textes.get(passage.source)
    if texte is None or passage.debut < 0:
        return ""
    # Un passage élargi (option contexte) commence par son fil des titres : son
    # décalage ne se rapporte plus au document, on prend alors son début.
    position = passage.debut + decalage if texte[passage.debut : passage.fin] == passage.texte else passage.debut
    return " › ".join(fil_des_titres(texte, position))


# ---------------------------------------------------------------- autre cas
# Les fiches donnent souvent une règle par fonction publique ou par statut,
# sous des titres qui le disent (« Fonction publique d'État (FPE) »,
# « Contractuel »), et l'une d'elles annonce en tête qu'elle ne vaut qu'à
# partir de 2027. Le juge laissait passer une phrase tirée de la partie d'un
# autre cas : pour un infirmier hospitalier, la visite tous les 5 ans de la
# partie État. Le code compare donc lui-même les mots de la question aux
# titres de la section citée, sans demander l'avis du modèle.

#: Mots d'une question (normalisée) qui désignent une fonction publique.
_FP_QUESTION = {
    "FPE": re.compile(r"\b(fonction publique d etat|fonction publique de l etat|fpe|ministere|ministeriel|"
                      r"prefecture|rectorat)\b|(?<!conseil )(?<!coup )(?<!chef )\b(de l etat|d etat)\b"),
    "FPT": re.compile(r"\b(territorial|territoriale|territoriaux|territoriales|fpt|commune|communes|mairie|"
                      r"collectivite|collectivites|conseil departemental|conseil regional|intercommunal\w*|"
                      r"centre de gestion)\b"),
    "FPH": re.compile(r"\b(hospitalier|hospitaliere|hospitaliers|hospitalieres|fph|hopital|hopitaux|chu|"
                      r"centre hospitalier)\b"),
}
#: Titres de section (normalisés) qui désignent une fonction publique.
_FP_SECTION = {
    "FPE": re.compile(r"\b(fonction publique d etat|fpe)\b"),
    "FPT": re.compile(r"\b(fonction publique territoriale|fpt)\b"),
    "FPH": re.compile(r"\b(fonction publique hospitaliere|fph)\b"),
}
_NOM_FP = {"FPE": "la fonction publique d'État", "FPT": "la fonction publique territoriale",
           "FPH": "la fonction publique hospitalière"}
_STATUTS = {"fonctionnaire": re.compile(r"\b(fonctionnaire|titulaire)"), "contractuel": re.compile(r"\bcontractuel")}
#: L'avertissement d'une fiche qui ne vaut qu'à partir d'une date.
_A_PARTIR_DE = re.compile(r"applicables? a partir du 1er janvier (\d{4})")


def autre_cas(question: str, section: str, fiche: str = "", annee: int | None = None) -> str:
    """Pourquoi la phrase citée vise un autre cas que la question (vide si rien
    ne le montre) : sa ``section`` (titre de la fiche › parties) nomme une autre
    fonction publique ou un autre statut que la question, ou sa ``fiche`` ne
    s'applique qu'à partir d'une année que la question n'atteint pas (l'année
    en cours, ``annee``, si elle n'en nomme aucune). Une question qui ne nomme
    ni fonction publique ni statut n'est pas comparée sur ce point."""
    q, titres = normaliser(question), [normaliser(t) for t in section.split(" › ") if t.strip()]
    demandees = {fp for fp, motif in _FP_QUESTION.items() if motif.search(q)}
    citees = {fp for fp, motif in _FP_SECTION.items() if any(motif.search(t) for t in titres)}
    if len(demandees) == 1 and citees and not demandees & citees:
        (demandee,) = demandees
        return (f"la phrase vient d'une partie sur {' et '.join(_NOM_FP[fp] for fp in sorted(citees))}, "
                f"la question porte sur {_NOM_FP[demandee]}")
    statuts = {s for s, motif in _STATUTS.items() if motif.search(q)}
    parties = {s for s, motif in _STATUTS.items() for t in titres[1:] if motif.match(t.removeprefix("cas "))}
    if len(statuts) == 1 and len(parties) == 1 and statuts != parties:
        return f"la phrase vient d'une partie sur le {parties.pop()}, la question porte sur un {statuts.pop()}"
    debut = _A_PARTIR_DE.search(normaliser(fiche[:1500]))
    if debut:
        annees = [int(a) for a in re.findall(r"\b(20\d\d)\b", question)] or [annee or date.today().year]
        if max(annees) < int(debut.group(1)):
            return (f"la phrase vient d'une fiche qui ne s'applique qu'à partir du 1er janvier {debut.group(1)}, "
                    f"la question porte sur {max(annees)}")
    return ""


def juger_couverture(
    question: str, reponse: str, phrase: str, modeles: Modeles, section: str = ""
) -> tuple[float, str]:
    """(à quel point le juge tient que la phrase citée justifie la réponse
    pour le cas de la question, de 0 à 1 ; ce qu'il a lu). C'est la
    probabilité de son « oui », ou 1 et 0 si le client ne la donne pas. Une
    réponse illisible compte 0 : dans le doute, on n'affirme rien."""
    echanges = [
        {"role": "system", "content": CONSIGNE_COUVERTURE},
        {"role": "user", "content": f"QUESTION : {question}\nRÉPONSE : {reponse}\n"
                                    f"SECTION : {section or '(inconnue)'}\nPHRASE : {phrase}"},
    ]
    probabilite: float | None = None
    if isinstance(modeles, ModelesNotes):
        brut, probabilite = modeles.repondre_note(echanges, SCHEMA_COUVERTURE, "justifiee")
    else:
        brut = modeles.repondre_json(echanges, SCHEMA_COUVERTURE)
    try:
        verdict = json.loads(brut)
    except ValueError:
        return 0.0, ""
    if not isinstance(verdict, dict):
        return 0.0, ""
    lu = " / ".join(v for v in (verdict.get("affirmation"), verdict.get("phrase_dit")) if isinstance(v, str))
    if probabilite is None:
        probabilite = float(verdict.get("justifiee") == "oui")
    return probabilite, lu


def couvre(
    question: str, reponse: str, phrase: str, modeles: Modeles, section: str = "", seuil: float = SEUIL_JUGE
) -> bool:
    """Vrai si le modèle juge, assez sûrement, que la phrase citée justifie la réponse pour le cas de la question."""
    return juger_couverture(question, reponse, phrase, modeles, section)[0] >= seuil


def motif_d_ecart(
    prudence: str, reponse: str, appui: Appui | None, couverte: bool = True, autre: str = "",
    non_retrouvees: Iterable[str] = (), calculees: Iterable[str] = (), valeurs: str = "accepter",
) -> str:
    """Pourquoi la prudence écarte une réponse (vide si elle est donnée).
    ``autre`` : pourquoi la phrase citée vise un autre cas (voir ``autre_cas``) ;
    ``non_retrouvees`` : les valeurs calculées que le code ne retrouve pas
    (voir ``calculs.valeurs_non_retrouvees``) ; ``calculees`` : toutes les
    valeurs calculées par le modèle, écartées si ``valeurs`` vaut « ecarter »
    (voir ``VALEURS_CALCULEES``) ;
    ``couverte`` : le juge est assez sûr de lui (``SEUIL_JUGE``), avec la
    prudence « couverture »."""
    if prudence == "non" or est_un_refus(reponse):
        return ""
    if avoue_le_silence(reponse):
        return "la réponse dit que les extraits n'en parlent pas"
    if appui is None:
        return "sans appui"
    if autre:
        return "phrase d'un autre cas"
    if any(True for _ in non_retrouvees):
        return "valeur non retrouvée"
    if valeurs == "ecarter" and any(True for _ in calculees):
        return "valeur calculée par le modèle"
    if prudence == "couverture" and not couverte:
        return "phrase qui ne couvre pas le cas"
    return ""


@dataclass
class Verification:
    """Ce qui a été vérifié d'une réponse avant de la donner."""

    citation: str = ""  # la phrase que le modèle dit avoir recopiée
    appui: Appui | None = None  # où elle a été retrouvée
    cite: str = ""  # le morceau de passage retrouvé
    section: str = ""  # les titres dont il relève
    autre: str = ""  # pourquoi la phrase vise un autre cas que la question (voir ``autre_cas``)
    non_retrouvees: list[str] = field(default_factory=list)  # valeurs calculées que le code ne retrouve pas
    calculees: list[str] = field(default_factory=list)  # toutes les valeurs calculées par le modèle
    jugee: bool = False
    couverte: bool = True
    note: float = 1.0  # la probabilité du « oui » du juge
    lu: str = ""  # ce que le juge a compris de la réponse et de la phrase
    motif: str = ""  # pourquoi la réponse est écartée ; vide si elle est donnée


def verifier(
    question: str, recherche: Recherche, reponse: str, modeles: Modeles, index: Index, prudence: str = "non",
    consigne: str = CONSIGNE, valeurs: str = "accepter", seuil: float = SEUIL_JUGE,
) -> Verification:
    """Appui, puis, selon la prudence, cas de la phrase citée, valeurs
    calculées, juge de couverture et décision de donner ou d'écarter la
    réponse (voir ``motif_d_ecart``, ``VALEURS_CALCULEES`` et
    ``SEUIL_JUGE``). Un refus n'est pas vérifié."""
    if prudence not in PRUDENCES:
        raise ValueError(f"prudence : {prudence!r}, attendu {', '.join(PRUDENCES)}")
    if valeurs not in VALEURS_CALCULEES:
        raise ValueError(f"valeurs calculées : {valeurs!r}, attendu {', '.join(VALEURS_CALCULEES)}")
    v = Verification()
    if est_un_refus(reponse):
        return v
    v.citation, v.appui = appuyer(recherche, reponse, modeles, consigne)
    if v.appui:
        passage = recherche.passages[v.appui.rang - 1][1]
        v.cite = " ".join(passage.texte[v.appui.debut : v.appui.fin].split())
        v.section = section_citee(index, passage, v.appui.debut)
        if prudence != "non" and not motif_d_ecart(prudence, reponse, v.appui):
            v.autre = autre_cas(question, v.section, index.textes.get(passage.source, ""))
        if prudence != "non" and not motif_d_ecart(prudence, reponse, v.appui, autre=v.autre):
            connu = connu_de(index, recherche, passage)
            v.non_retrouvees = valeurs_non_retrouvees(question, reponse, v.cite, connu)
            v.calculees = valeurs_calculees(question, reponse, connu)
        if prudence == "couverture" and not motif_d_ecart(prudence, reponse, v.appui, autre=v.autre,
                                                          non_retrouvees=v.non_retrouvees, calculees=v.calculees,
                                                          valeurs=valeurs):
            v.jugee = True
            v.note, v.lu = juger_couverture(question, reponse, v.cite, modeles, v.section)
            v.couverte = v.note >= seuil
    v.motif = motif_d_ecart(prudence, reponse, v.appui, v.couverte, v.autre, v.non_retrouvees, v.calculees, valeurs)
    return v


def connu_de(index: Index, recherche: Recherche, passage: Passage) -> str:
    """Ce que le modèle a pu lire : la fiche du passage cité et les passages
    transmis. Une valeur de la réponse qui s'y trouve n'a pas été calculée."""
    return "\n".join([index.textes.get(passage.source, "")] + [p.texte for _, p in recherche.passages])


#: Ce que voit l'agent quand la prudence écarte la réponse du modèle.
MOTIFS_LISIBLES = {
    "la réponse dit que les extraits n'en parlent pas":
        "le modèle a répondu en s'appuyant sur ce que les passages ne disent pas",
    "sans appui": "aucune phrase des passages n'a pu être rattachée à la réponse du modèle",
    "phrase d'un autre cas": "la phrase citée par le modèle vise un autre cas que le vôtre",
    "valeur non retrouvée": "la réponse du modèle donne une date ou une valeur chiffrée que le programme ne retrouve "
                            "ni dans les documents, ni en refaisant le calcul à partir de votre question et de la "
                            "phrase citée",
    "valeur calculée par le modèle": "la réponse du modèle donne une date ou une valeur chiffrée qu'il a calculée "
                                     "lui-même : les documents ne la donnent pas telle quelle",
    "phrase qui ne couvre pas le cas":
        "la phrase citée par le modèle ne dit pas, pour votre cas, ce qu'affirmait sa réponse",
}


def motif_lisible(verification: Verification) -> str:
    """Pourquoi la réponse a été écartée, dit à l'agent ; avec le cas visé par
    la phrase citée quand c'est la raison. Vide si la réponse est donnée."""
    texte = MOTIFS_LISIBLES.get(verification.motif, "")
    if verification.motif == "phrase d'un autre cas" and verification.autre:
        texte += f" ({verification.autre})"
    if verification.motif == "valeur non retrouvée" and verification.non_retrouvees:
        texte += f" ({', '.join(verification.non_retrouvees)})"
    if verification.motif == "valeur calculée par le modèle" and verification.calculees:
        texte += f" ({', '.join(verification.calculees)})"
    return texte


def valeurs_a_signaler(verification: Verification, valeurs: str) -> list[str]:
    """Les valeurs calculées par le modèle à signaler à l'agent avec la
    réponse donnée (``valeurs`` à « signaler ») ; liste vide sinon."""
    return verification.calculees if valeurs == "signaler" and not verification.motif else []


def signalement(calculees: list[str]) -> str:
    """Le message montré à l'agent quand la réponse donne une valeur calculée par le modèle."""
    return (f"la réponse donne une valeur calculée par le modèle ({', '.join(calculees)}) : les documents ne "
            "la donnent pas telle quelle. Refaites le calcul à partir de la phrase citée avant de vous en servir.")


# ---------------------------------------------------------------- contrôle
# Une citation retrouvée prouve que la phrase existe, pas qu'elle réponde à
# la question : « Mariage ou PACS de l'agent : cinq jours ouvrables » ne dit
# rien du mariage d'un frère. Le contrôle cherche les mots de la question
# que le passage cité n'emploie pas (« frère »), puis demande au modèle par
# quelle expression du passage il les rend (« paie » pour « salaire »).
# L'expression doit figurer dans le passage : sinon, le mot compte comme
# absent, et la réponse est signalée à l'agent.

#: Mots qui ne désignent pas ce dont parle la question : mots outils, mots
#: interrogatifs, verbes et noms que n'importe quelle question emploie.
MOTS_GENERIQUES = frozenset(normaliser("""
    a à au aux avec ce ces cet cette d de des du en et est il ils elle elles je j l la le les leur leurs
    lui m ma me mes mon n ne ni nos notre nous on ou où par pas pour qu que qui quoi s sa se ses si son
    sur t ta te tes ton tu un une vos votre vous y ça cela ceci dont
    combien quel quelle quels quelles quand comment pourquoi lequel laquelle
    être suis es sommes êtes sont été était sera ai as avons avez ont avait aura
    faire fait fais faut doit dois doivent peut peux peuvent puis pouvoir devoir va vont aller
    quoi chez entre plus moins très tout tous toute toutes autre autres même
    jour jours fois temps heure heures date jusqu pendant avant après depuis partir chaque année lieu
    bout seul moi
    prendre pris envoyer envoie demander garder garde laisser trouver obtenir joindre saisir poser venir
    verse touche passe sert reste tient dure veut parle lire refaire reçu attendu signé droit
    service
""").split())
#: Deux mots se correspondent s'ils commencent par les mêmes lettres :
#: « remboursement » et « rembourse », « télétravailler » et « télétravail ».
LONGUEUR_RACINE = 5


def mots_absents(question: str, passage: str) -> list[str]:
    """Mots de la question (tels qu'écrits) que le passage n'emploie sous
    aucune forme. Les mots génériques, les nombres et les mots de moins de
    trois lettres sont ignorés."""
    racines = {m[:LONGUEUR_RACINE] for m in normaliser(passage).split()}
    absents: dict[str, str] = {}
    for mot, debut, fin in _mots(question):
        if mot in MOTS_GENERIQUES or len(mot) < 3 or mot.isdigit() or mot[:LONGUEUR_RACINE] in racines:
            continue
        absents.setdefault(mot, question[debut:fin])
    return list(absents.values())


CONSIGNE_CONTROLE = (
    "On te donne une QUESTION, un EXTRAIT de document et des MOTS de la question que l'extrait n'emploie pas. "
    "Pour chaque mot, recopie l'expression de l'extrait qui désigne exactement la même chose sous un autre nom "
    "(par exemple « véhicule » pour « voiture », « paie » pour « salaire »). Si l'extrait ne parle pas de cette "
    "chose, renvoie une chaîne vide. Une chose voisine ne compte pas : pour « Lyon », « Marseille » ne convient pas ; "
    "pour « directeur », « adjoint » ne convient pas."
)
#: Ce que le modèle écrit parfois au lieu de laisser la chaîne vide.
_NEANT = re.compile(r"\b(?:aucun|aucune|rien|pas de mention|pas mentionne\w*|n est pas)\b")


def figure_dans(expression: str, passage: str) -> bool:
    """Chaque mot (non générique) de l'expression figure dans le passage,
    sous une forme ou une autre."""
    racines = {m[:LONGUEUR_RACINE] for m in normaliser(passage).split()}
    mots = [m for m in normaliser(expression).split() if m not in MOTS_GENERIQUES]
    return bool(mots) and all(m[:LONGUEUR_RACINE] in racines for m in mots)


def controler(question: str, passage: str, modeles: Modeles) -> list[str]:
    """Mots de la question dont le passage ne parle pas, même sous un autre
    nom. Liste vide : rien à signaler. Sans mot absent, le modèle n'est pas
    interrogé."""
    mots = mots_absents(question, passage)
    if not mots:
        return []
    schema = {"type": "object", "properties": {m: {"type": "string"} for m in mots}, "required": mots}
    echanges = [
        {"role": "system", "content": CONSIGNE_CONTROLE},
        {"role": "user", "content": f"QUESTION : {question}\nEXTRAIT :\n{passage}\nMOTS : {', '.join(mots)}"},
    ]
    try:
        equivalents = json.loads(modeles.repondre_json(echanges, schema))
    except ValueError:
        return mots  # réponse illisible : rien ne montre que le passage en parle
    if not isinstance(equivalents, dict):
        return mots
    absents = []
    for mot in mots:
        expression = str(equivalents.get(mot) or "").strip()
        if not expression or _NEANT.search(normaliser(expression)) or not figure_dans(expression, passage):
            absents.append(mot)
    return absents


def avertissement(absents: list[str]) -> str:
    """Le message montré à l'agent quand le contrôle signale la réponse."""
    mots = " ni ".join(f"« {mot} »" for mot in absents)
    return (f"le passage cité ne parle pas de {mots}, même sous un autre nom. "
            "Vérifiez que la réponse s'applique bien à votre question.")
