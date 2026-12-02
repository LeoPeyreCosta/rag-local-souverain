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


def decouper(texte: str, taille: int = 500, chevauchement: int = 80, en_tetes: bool = False) -> list[str]:
    """Passages d'environ ``taille`` caractères qui se chevauchent, coupés de
    préférence à une fin de ligne, sinon entre deux mots. Le passage suivant
    reprend la fin du précédent, en repartant d'un début de ligne s'il y en a
    un dans la zone de recouvrement (un titre entier plutôt que son dernier
    mot), sinon d'un début de mot.

    Avec ``en_tetes``, chaque passage commence par le fil des titres dont il
    relève (« Décès d'un proche › Fonction publique hospitalière (FPH) ») :
    un passage coupé au milieu d'une section garde ainsi à qui et à quoi il
    s'applique, pour la recherche comme pour le modèle."""
    texte = re.sub(r"[ \t]+", " ", texte).strip()
    morceaux: list[str] = []
    debut, longueur = 0, len(texte)
    while debut < longueur:
        fin = min(debut + taille, longueur)
        coupe = texte.rfind("\n", debut + int(taille * 0.6), fin)
        if coupe == -1:
            coupe = texte.rfind(" ", debut + int(taille * 0.6), fin)
        if coupe == -1 or fin == longueur:
            coupe = fin
        bloc = texte[debut:coupe].strip()
        if bloc:
            fil = fil_des_titres(texte, debut) if en_tetes else []
            morceaux.append(f"{SEPARATEUR_FIL.join(fil)}\n{bloc}" if fil else bloc)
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
