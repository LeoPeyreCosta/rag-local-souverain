"""Les calculs de la réponse, refaits par le code.

Le modèle se trompe en calculant (« 60 ans moins le tiers de 18 ans »
donnés « 52 ans »), et le juge, même modèle, refait mal ces calculs. Ce
module ne demande rien au modèle : une date ou une valeur chiffrée de la
réponse qui ne figure ni dans la question ni dans les documents lus a été
calculée par le modèle. Le code essaie de la retrouver à partir des nombres
et des dates de la question et de la phrase citée : une ou deux opérations,
une date plus ou moins une durée, le premier jour du mois suivant. S'il n'y
arrive pas, la valeur n'est pas vérifiée, et la prudence écarte la réponse
(``valeurs_non_retrouvees``). Le contrôle strict part de toutes les valeurs
calculées par le modèle, refaites ou non (``valeurs_calculees``).
"""

from __future__ import annotations

import calendar
import datetime as dt
import itertools
import re
import unicodedata

#: Nombres écrits en lettres.
MOTS = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8,
        "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16,
        "vingt": 20, "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "cent": 100}
MOIS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre",
        "novembre", "decembre"]
_MOIS_AFFICHES = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
                  "octobre", "novembre", "décembre"]
#: Unités reconnues après un nombre, et leur code.
UNITES = [(r"jours?", "j"), (r"semaines?", "sem"), (r"mois", "mois"), (r"ans|annees?|an", "an"),
          (r"heures?|h(?![a-z])", "h"), (r"minutes?|min(?![a-z])", "min"), (r"trimestres?", "trim"),
          (r"euros?|€", "eur"), (r"%|pour ?cent", "pct"), (r"points?", "pt")]
_NOMS = {"j": "jours", "sem": "semaines", "mois": "mois", "an": "ans", "h": "heures", "min": "minutes",
         "trim": "trimestres", "eur": "euros", "pct": "%", "pt": "points"}
_NOMBRE = r"(\d{1,3}(?: \d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?|" + "|".join(sorted(MOTS, key=len, reverse=True)) + ")"
_QUANTITE = re.compile(r"(?<![\d/,])" + _NOMBRE + r"(?:e|eme)?\s*(" + "|".join(u for u, _ in UNITES)
                       + r")(?![a-z])")
_DATE = re.compile(r"\b(1er|\d{1,2})\s+(" + "|".join(MOIS) + r")(?:\s+(\d{4}))?")
_DATE_NUM = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_NUM_SEUL = re.compile(r"(?<![\d/])(\d{1,3}(?: \d{3})+(?:,\d+)?|\d+(?:,\d+)?)(?![\d])")
_FRACTION = re.compile(r"(?<![\d,])(\d+)\s*/\s*(\d+(?:,\d+)?)")
_MOIS_ANNEE = re.compile(r"(?<!\d )(?<!1er )\b(" + "|".join(MOIS) + r")\s+(\d{4})")
#: Conversions exactes d'une unité à l'autre (2 ans = 24 mois).
CONVERSIONS = {("an", "mois"): 12.0, ("sem", "j"): 7.0, ("h", "min"): 60.0}
#: Mots qui apportent un nombre au calcul (« le tiers de la durée »).
_FRACTIONS_MOTS = {r"\bmoitie\b|\bdemi": 2.0, r"\btiers\b": 3.0, r"\bquart\b": 4.0, r"\bdouble\b": 2.0,
                   r"\btriple\b": 3.0}

Quantite = tuple[float, str]
Date = tuple[int, int, "int | None"]


def _plat(texte: str) -> str:
    """Minuscules sans accents ni gras, espaces insécables remplacés ; la ponctuation reste."""
    texte = texte.replace("**", "").replace("’", "'").replace(" ", " ").replace(" ", " ")
    texte = unicodedata.normalize("NFD", texte.casefold())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def _nombre(x: str) -> float:
    return float(MOTS[x]) if x in MOTS else float(x.replace(" ", "").replace(",", "."))


def _unite(u: str) -> str:
    return next(code for motif, code in UNITES if re.fullmatch(motif, u))


def quantites(texte: str) -> set[Quantite]:
    """Les nombres suivis d'une unité (« 8 semaines », « 104,04 € »), hors jours des dates."""
    t = _plat(texte)
    t = _DATE.sub(" ", _DATE_NUM.sub(" ", t))
    return {(_nombre(m.group(1)), _unite(m.group(2))) for m in _QUANTITE.finditer(t)}


def convertir(qs: set[Quantite]) -> set[Quantite]:
    """Les quantités et leurs équivalents exacts dans une autre unité."""
    tout = set(qs)
    for v, u in qs:
        for (a, b), facteur in CONVERSIONS.items():
            if u == a:
                tout.add((v * facteur, b))
            elif u == b:
                tout.add((v / facteur, a))
    return tout


def dates(texte: str, annee: int | None = None) -> set[Date]:
    """Les dates (jour, mois, année ou ``annee`` si elle manque)."""
    t = _plat(texte)
    vues: set[Date] = {(1 if j == "1er" else int(j), MOIS.index(m) + 1, int(a) if a else annee)
                       for j, m, a in _DATE.findall(t)}
    vues |= {(int(j), int(m), int(a)) for j, m, a in _DATE_NUM.findall(t) if 1 <= int(m) <= 12}
    return vues


def _nombres(texte: str) -> set[float]:
    """Les nombres d'un texte qui peuvent servir à un calcul (fractions et pourcentages compris)."""
    t = _plat(texte)
    vus = {_nombre(m.group(1)) for m in _QUANTITE.finditer(t)}
    vus |= {_nombre(x) for x in _NUM_SEUL.findall(_DATE.sub(" ", t))}
    for a, b in _FRACTION.findall(t):
        vus |= {float(a), _nombre(b)} | ({float(a) / _nombre(b)} if _nombre(b) else set())
    for motif, valeur in _FRACTIONS_MOTS.items():
        if re.search(motif, t):
            vus.add(valeur)
    if re.search(r"%|pour ?cent", t):
        vus |= {v / 100 for v in list(vus)}
    return {v for v in vus if v}


def _egal(x: float, v: float) -> bool:
    return abs(x - v) <= max(0.01, abs(v) * 0.001)


def calculable(v: float, operandes: set[float]) -> bool:
    """Vrai si ``v`` s'obtient des opérandes par une ou deux opérations (+ − × ÷)."""
    ops = list(operandes)
    niveau1 = set(ops)
    for a, b in itertools.permutations(ops, 2):
        niveau1 |= {a + b, a - b, a * b}
        if b:
            niveau1.add(a / b)
    if any(_egal(x, v) for x in niveau1):
        return True
    for x in niveau1:
        for c in ops:
            if any(_egal(y, v) for y in (x + c, x - c, c - x, x * c)):
                return True
            if (c and _egal(x / c, v)) or (x and _egal(c / x, v)):
                return True
    return False


def _mois_suivant(d: dt.date) -> dt.date:
    return dt.date(d.year + d.month // 12, d.month % 12 + 1, 1)


def _fin_du_mois(d: dt.date) -> dt.date:
    return dt.date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def _decaler(d: dt.date, n: float, u: str) -> dt.date | None:
    if n != int(n):
        return None
    try:
        if u == "j":
            return d + dt.timedelta(days=int(n))
        if u == "sem":
            return d + dt.timedelta(weeks=int(n))
        if u in ("mois", "an"):
            rang = d.month - 1 + int(n) * (12 if u == "an" else 1)
            a, m = d.year + rang // 12, rang % 12 + 1
            return dt.date(a, m, min(d.day, calendar.monthrange(a, m)[1]))
    except (OverflowError, ValueError):
        return None
    return None


def _dates_calculables(bases: set[dt.date], durees: set[Quantite]) -> set[dt.date]:
    """Chaque date de base, plus ou moins chaque durée, et les débuts et fins de mois qui en découlent."""
    vues: set[dt.date] = set()
    for b in bases:
        resultats = {b} | {d for n, u in durees for s in (1, -1) if (d := _decaler(b, n * s, u))}
        for d in resultats:
            vues |= {d, _mois_suivant(d), dt.date(d.year, d.month, 1), _fin_du_mois(d)}
    return vues


def _mois_decales(mois: set[tuple[int, int]], durees: set[Quantite]) -> set[dt.date]:
    """Un mois sans jour (« mars 2024 ») ne se décale que de mois ou d'années entiers : le résultat est
    un mois, dont le premier ou le dernier jour est accepté. Un décalage en jours ou en semaines
    dépendrait du jour, que la question ne donne pas."""
    vues: set[dt.date] = set()
    for a, m in mois:
        decalages = [0] + [int(n) * s * (12 if u == "an" else 1) for n, u in durees
                           if u in ("mois", "an") and n == int(n) for s in (1, -1)]
        for d in decalages:
            rang = m - 1 + d
            debut = dt.date(a + rang // 12, rang % 12 + 1, 1)
            vues |= {debut, _fin_du_mois(debut)}
    return vues


def _ecrire_quantite(v: float, u: str) -> str:
    nombre = f"{v:g}".replace(".", ",")
    return f"{nombre} %" if u == "pct" else f"{nombre} {_NOMS.get(u, u)}"


def _ecrire_date(j: int, m: int, a: int | None) -> str:
    return f"{'1er' if j == 1 else j} {_MOIS_AFFICHES[m - 1]}" + (f" {a}" if a else "")


def _annee_de(question: str, annee: int | None) -> int:
    annees = [int(a) for a in re.findall(r"\b(20\d\d)\b", question)]
    return max(annees) if annees else (annee or dt.date.today().year)


def _date_connue(j: int, m: int, a: int | None, dates_connues: set[Date]) -> bool:
    return any(j == x and m == y and (a is None or z is None or a == z) for x, y, z in dates_connues)


def valeurs_calculees(question: str, reponse: str, connu: str = "", annee: int | None = None) -> list[str]:
    """Les valeurs de la réponse (dates, nombres suivis d'une unité) qui ne figurent ni dans la question
    ni dans ``connu`` (la fiche et les passages lus) : le modèle les a calculées, que le code sache ou
    non refaire le calcul. Une conversion exacte d'une valeur connue (2 ans, 24 mois) n'en est pas une.
    Le contrôle strict (« signaler » ou « écarter ») part de cette liste : un calcul que le code sait
    refaire peut partir de la mauvaise règle ou des mauvais nombres."""
    an = _annee_de(question, annee)
    connues = convertir(quantites(question) | quantites(connu))
    dates_connues = dates(question, an) | dates(connu, None)
    calculees = [_ecrire_quantite(v, u) for v, u in sorted(quantites(reponse))
                 if not any(_egal(v, x) and u == w for x, w in connues)]
    calculees += [_ecrire_date(j, m, a) for j, m, a in sorted(dates(reponse, None), key=lambda d: (d[1], d[0], d[2] or 0))
                  if not _date_connue(j, m, a, dates_connues)]
    return calculees


def valeurs_non_retrouvees(question: str, reponse: str, phrase: str, connu: str = "",
                           annee: int | None = None) -> list[str]:
    """Les valeurs de la réponse (dates, nombres suivis d'une unité) qui ne figurent ni dans la question
    ni dans ``connu`` (la fiche et les passages lus), et que le code ne sait pas recalculer à partir de
    la question et de la ``phrase`` citée. ``annee`` : celle des dates sans année de la question (par
    défaut la plus grande année qu'elle nomme, sinon l'année en cours)."""
    an = _annee_de(question, annee)
    connues = convertir(quantites(question) | quantites(connu))
    dates_connues = dates(question, an) | dates(connu, None)
    operandes = _nombres(question) | _nombres(phrase)
    durees = convertir(quantites(question) | quantites(phrase))
    bases: set[dt.date] = set()
    for j, m, a in dates(question, an) | dates(phrase, None):
        try:
            bases.add(dt.date(a or an, m, j))
        except ValueError:
            pass
    a_verifier = []
    for v, u in sorted(quantites(reponse)):
        if any(_egal(v, x) and u == w for x, w in connues):
            operandes.add(v)  # une valeur reprise des documents peut servir à la suite du calcul
        else:
            a_verifier.append((v, u))
    manquantes = [_ecrire_quantite(v, u) for v, u in a_verifier
                  if not (calculable(v, operandes) or (u == "pct" and calculable(v / 100, operandes)))]
    calculees = _dates_calculables(bases, durees)
    mois = _mois_decales({(int(a), MOIS.index(m) + 1) for m, a in _MOIS_ANNEE.findall(_plat(question + "\n" + phrase))},
                         durees)
    for j, m, a in sorted(dates(reponse, None), key=lambda d: (d[1], d[0], d[2] or 0)):
        if _date_connue(j, m, a, dates_connues):
            continue
        if any(j == d.day and m == d.month and (a is None or a == d.year) for d in mois):
            continue
        proches = {c + dt.timedelta(days=e) for c in calculees for e in (-1, 0, 1)}  # « avant le » / « au plus tard le »
        if not any(j == d.day and m == d.month and (a is None or a == d.year) for d in proches):
            manquantes.append(_ecrire_date(j, m, a))
    return manquantes
