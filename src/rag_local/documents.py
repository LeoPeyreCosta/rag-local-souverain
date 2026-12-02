"""Lecture des documents et découpage en passages."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

EXTENSIONS = (".txt", ".md", ".pdf")


def lire_fichier(chemin: Path) -> str:
    """Texte d'un fichier .txt, .md ou .pdf (vide pour les autres formats)."""
    extension = chemin.suffix.lower()
    if extension in (".txt", ".md"):
        return chemin.read_text(encoding="utf-8", errors="ignore")
    if extension == ".pdf":
        from pypdf import PdfReader

        return "\n".join(page.extract_text() or "" for page in PdfReader(chemin).pages)
    return ""


def lire_documents(dossier: Path) -> list[tuple[str, str]]:
    """(chemin relatif, texte) de chaque document lisible du dossier."""
    documents = []
    for chemin in sorted(Path(dossier).rglob("*")):
        if chemin.is_file() and chemin.suffix.lower() in EXTENSIONS:
            texte = lire_fichier(chemin)
            if texte.strip():
                documents.append((chemin.relative_to(dossier).as_posix(), texte))
    return documents


def empreinte(texte: str) -> str:
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


#: Recouvrement minimal entre deux passages voisins quand le suivant repart
#: d'un début de ligne (caractères).
RECOUVREMENT_MINIMAL = 20


#: Un titre Markdown : « ## Fonction publique hospitalière (FPH) ».
_TITRE = re.compile(r"^(#{1,6}) (.+?)[ #]*$", re.MULTILINE)
#: Séparateur du fil des titres placé en tête d'un passage.
SEPARATEUR_FIL = " › "


def fil_des_titres(texte: str, position: int) -> list[str]:
    """Les titres Markdown dont relève la position : le titre du document,
    puis celui de chaque section ouverte, du plus général au plus précis."""
    pile: list[tuple[int, str]] = []
    for titre in _TITRE.finditer(texte):  # lignes entières : un passage peut commencer au milieu d'un titre
        if titre.start() >= position:
            break
        niveau = len(titre.group(1))
        pile = [(n, t) for n, t in pile if n < niveau] + [(niveau, titre.group(2).strip())]
    return [t for _, t in pile]


def preparer(texte: str) -> str:
    """Le texte tel qu'il est découpé : espaces et tabulations réduits à un
    espace, sans blancs au début ni à la fin. Les positions des passages
    (``Passage.debut``, ``Passage.fin``) se rapportent à ce texte."""
    return re.sub(r"[ \t]+", " ", texte).strip()


def positions(texte: str, taille: int = 500, chevauchement: int = 80) -> list[tuple[int, int]]:
    """(début, fin) de chaque passage dans le texte préparé : environ
    ``taille`` caractères qui se chevauchent, coupés de préférence à une fin
    de ligne, sinon entre deux mots. Le passage suivant reprend la fin du
    précédent, en repartant d'un début de ligne s'il y en a un dans la zone de
    recouvrement (un titre entier plutôt que son dernier mot), sinon d'un début
    de mot."""
    morceaux: list[tuple[int, int]] = []
    debut, longueur = 0, len(texte)
    while debut < longueur:
        fin = min(debut + taille, longueur)
        coupe = texte.rfind("\n", debut + int(taille * 0.6), fin)
        if coupe == -1:
            coupe = texte.rfind(" ", debut + int(taille * 0.6), fin)
        if coupe == -1 or fin == longueur:
            coupe = fin
        a, b = debut, coupe
        while a < b and texte[a].isspace():
            a += 1
        while b > a and texte[b - 1].isspace():
            b -= 1
        if a < b:
            morceaux.append((a, b))
        if coupe >= longueur:
            break
        reprise = max(coupe - chevauchement, debut + 1)
        ligne = texte.find("\n", reprise, coupe - RECOUVREMENT_MINIMAL)
        if ligne != -1:
            debut = ligne + 1  # recommencer au début d'une ligne
        else:
            espace = texte.find(" ", reprise)  # sinon au début d'un mot
            debut = espace + 1 if espace != -1 and espace < coupe else reprise
    return morceaux


def avec_fil(texte: str, debut: int, fin: int) -> str:
    """Le morceau ``texte[debut:fin]``, précédé du fil des titres dont il
    relève (« Décès d'un proche › Fonction publique hospitalière (FPH) »)."""
    fil = fil_des_titres(texte, debut)
    morceau = texte[debut:fin].strip()
    return f"{SEPARATEUR_FIL.join(fil)}\n{morceau}" if fil else morceau


def decouper(texte: str, taille: int = 500, chevauchement: int = 80, en_tetes: bool = False) -> list[str]:
    """Les passages du texte (voir ``positions``).

    Avec ``en_tetes``, chaque passage commence par le fil des titres dont il
    relève : un passage coupé au milieu d'une section garde ainsi à qui et à
    quoi il s'applique, pour la recherche comme pour le modèle."""
    texte = preparer(texte)
    return [avec_fil(texte, a, b) if en_tetes else texte[a:b] for a, b in positions(texte, taille, chevauchement)]


def elargir(texte: str, debut: int, fin: int, taille_max: int) -> tuple[int, int]:
    """(début, fin) du morceau donné au modèle autour du passage
    ``texte[debut:fin]`` : les sections entières qu'il touche (d'un titre
    Markdown au suivant), ou, si elles dépassent ``taille_max`` caractères,
    une fenêtre de ``taille_max`` caractères autour du passage, prise dans
    ces sections et coupée à des fins de ligne quand c'est possible.

    La recherche compare des passages courts, plus précis ; le modèle lit
    le passage avec ce qui l'entoure : le haut d'un tableau coupé, le titre
    de la situation à laquelle il s'applique."""
    titres = [t.start() for t in _TITRE.finditer(texte)]
    section_debut = max((p for p in titres if p <= debut), default=0)
    section_fin = min((p for p in titres if p >= fin), default=len(texte))
    if section_fin - section_debut <= taille_max:
        return section_debut, section_fin
    marge = max(taille_max - (fin - debut), 0)
    gauche = min(debut - section_debut, marge // 2)
    droite = min(section_fin - fin, marge - gauche)
    gauche = min(debut - section_debut, marge - droite)
    a, b = debut - gauche, fin + droite
    if a > section_debut:
        ligne = texte.find("\n", a, debut)
        a = ligne + 1 if ligne != -1 else a
    if b < section_fin:
        ligne = texte.rfind("\n", fin, b)
        b = ligne if ligne != -1 else b
    return a, b
