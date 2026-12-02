"""Convertir des fiches pratiques de service-public.gouv.fr en documents Markdown.

Les fiches « Particuliers » sont publiées par la Direction de l'information
légale et administrative (DILA) sous Licence Ouverte, en XML, dans une
archive mise à jour chaque jour (jeu de données « Fiches pratiques et
ressources de Service-Public.gouv.fr Particuliers » sur data.gouv.fr) :

    https://lecomarquage.service-public.gouv.fr/vdd/3.5/part/zip/vosdroits-latest.zip

Usage :

    python outils/service_public.py vosdroits-latest.zip --dossiers N19978,N431 \\
        --sortie corpus/service-public/documents

garde les fiches dont le dossier parent est l'un de ceux donnés (N19978 :
congés dans la fonction publique ; N431 : conditions de travail dans la
fonction publique) et écrit une fiche par fichier, avec ses titres.

Une fiche donne souvent des règles différentes selon la situation (fonction
publique d'État, territoriale ou hospitalière ; fonctionnaire ou
contractuel). Ces situations deviennent des titres : sans eux, un passage
découpé au milieu d'une fiche ne dirait plus à qui il s'applique.
Les liens, références juridiques, définitions du glossaire et adresses ne
sont pas repris. Bibliothèque standard seulement.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

DC = "{http://purl.org/dc/elements/1.1/}"

#: Blocs sans contenu utile pour répondre : navigation, liens, références,
#: glossaire, adresses, services en ligne.
IGNORES = {
    "SurTitre", "Audience", "Canal", "FilDAriane", "Theme", "SousThemePere", "DossierPere",
    "VoirAussi", "Reference", "Definition", "Abreviation", "QuestionReponse", "PourEnSavoirPlus",
    "ServiceEnLigne", "OuSAdresser", "Partenaire", "Actualite", "CommentFaireSi", "InformationComplementaire",
    "Titre", "TitreRiche", "TitreFlottant", "Source", "Montant", "Complement", "Condition", "FicheConnexe",
    "Questionnaire", "QuiPeutMAider",
}
#: Encadrés : le titre devient une étiquette en tête du paragraphe.
ENCADRES = {"ASavoir": "À savoir", "ANoter": "À noter", "Attention": "Attention", "Rappel": "Rappel",
            "Exemple": "Exemple", "Remarque": "Remarque"}
#: Les onglets d'une fiche portent un sigle seul.
SITUATIONS = {
    "FPE": "Fonction publique d'État (FPE)",
    "FPT": "Fonction publique territoriale (FPT)",
    "FPH": "Fonction publique hospitalière (FPH)",
}


def en_ligne(element: ET.Element | None) -> str:
    """Le texte d'un élément et de ses descendants, espaces normalisés
    (les espaces insécables deviennent des espaces simples)."""
    if element is None:
        return ""
    return " ".join("".join(element.itertext()).split())


def titre_de(element: ET.Element) -> str:
    return en_ligne(element.find("Titre"))


def rendre(element: ET.Element, niveau: int, lignes: list[str], inconnus: set[str]) -> None:
    """Ajoute à ``lignes`` le Markdown de l'élément ; ``niveau`` est celui
    des titres de ses chapitres."""
    balise = element.tag
    if balise in IGNORES:
        return
    if balise == "Paragraphe":
        texte = en_ligne(element)
        if texte:
            lignes += [texte, ""]
    elif balise in ("Chapitre", "SousChapitre", "Situation", "Cas"):
        titre = titre_de(element)
        if balise == "Situation":
            titre = SITUATIONS.get(titre, titre)
        elif balise == "Cas":
            titre = f"Cas : {titre}"
        if titre:
            lignes += [f"{'#' * min(niveau, 6)} {titre}", ""]
        for enfant in element:
            rendre(enfant, niveau + 1, lignes, inconnus)
    elif balise == "Liste":
        for item in element.findall("Item"):
            texte = en_ligne(item)
            if texte:
                lignes.append(f"- {texte}")
        lignes.append("")
    elif balise == "Tableau":
        titre = titre_de(element)
        if titre:
            lignes += [titre, ""]
        rangees = [[en_ligne(c) for c in r.findall("Cellule")] for r in element.findall("Rangée")]
        rangees = [r for r in rangees if any(r)]
        if rangees:
            largeur = max(len(r) for r in rangees)
            lignes.append("| " + " | ".join(rangees[0] + [""] * (largeur - len(rangees[0]))) + " |")
            lignes.append("|" + "---|" * largeur)
            for rangee in rangees[1:]:
                lignes.append("| " + " | ".join(rangee + [""] * (largeur - len(rangee))) + " |")
            lignes.append("")
    elif balise in ENCADRES:
        corps = " ".join(en_ligne(e) for e in element if e.tag not in ("Titre", "TitreRiche"))
        if corps:
            lignes += [f"**{ENCADRES[balise]}** : {corps}", ""]
    elif balise in ("Texte", "Introduction", "ListeSituations", "BlocCas"):
        for enfant in element:
            rendre(enfant, niveau, lignes, inconnus)
    else:
        inconnus.add(balise)
        texte = en_ligne(element)
        if texte:
            lignes += [texte, ""]


@dataclass
class Fiche:
    identifiant: str
    titre: str
    dossier: str
    date: str
    adresse: str
    texte: str


def convertir(xml: bytes, inconnus: set[str] | None = None) -> Fiche:
    racine = ET.fromstring(xml)
    titre = racine.findtext(f"{DC}title") or ""
    date = (racine.findtext(f"{DC}date") or "").replace("modified", "").strip()
    dossier = racine.find("DossierPere")
    lignes = [f"# {titre}", ""]
    description = racine.findtext(f"{DC}description")
    if description:
        lignes += [" ".join(description.split()), ""]
    vus = inconnus if inconnus is not None else set()
    for enfant in racine:
        if not enfant.tag.startswith("{"):
            rendre(enfant, 2, lignes, vus)
    lignes += [f"Source : service-public.gouv.fr, fiche {racine.get('ID')} (DILA, Licence Ouverte), "
               f"mise à jour du {date}.", ""]
    texte = re.sub(r"\n{3,}", "\n\n", "\n".join(lignes)).strip() + "\n"
    return Fiche(racine.get("ID") or "", titre, dossier.get("ID") if dossier is not None else "", date,
                 racine.get("spUrl") or "", texte)


def nom_de_fichier(fiche: Fiche) -> str:
    sans_accents = unicodedata.normalize("NFD", fiche.titre.casefold())
    sans_accents = "".join(c for c in sans_accents if unicodedata.category(c) != "Mn")
    mots = re.findall(r"[a-z0-9]+", sans_accents)
    return f"{fiche.identifiant}-{'-'.join(mots)[:60].rstrip('-')}.md"


def fiches_de(archive: Path, dossiers: set[str], inconnus: set[str]) -> list[Fiche]:
    with zipfile.ZipFile(archive) as zf:
        noms = [n for n in zf.namelist() if re.fullmatch(r"(?:.*/)?F\d+\.xml", n)]
        fiches = []
        for nom in noms:
            contenu = zf.read(nom)
            if not any(f'ID="{d}"'.encode() in contenu for d in dossiers):
                continue  # tri grossier avant d'analyser le XML
            fiche = convertir(contenu, inconnus)
            if fiche.dossier in dossiers:
                fiches.append(fiche)
    return sorted(fiches, key=lambda f: int(f.identifiant[1:]))


def main(argv: list[str] | None = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("archive", type=Path, help="vosdroits-latest.zip")
    parser.add_argument("--dossiers", required=True, help="identifiants des dossiers, séparés par des virgules")
    parser.add_argument("--sortie", type=Path, required=True)
    args = parser.parse_args(argv)
    inconnus: set[str] = set()
    fiches = fiches_de(args.archive, set(args.dossiers.split(",")), inconnus)
    args.sortie.mkdir(parents=True, exist_ok=True)
    for fiche in fiches:
        (args.sortie / nom_de_fichier(fiche)).write_text(fiche.texte, encoding="utf-8", newline="\n")
        print(f"{fiche.identifiant:7} {fiche.date:10} {len(fiche.texte):7} car.  {fiche.titre}")
    print(f"{len(fiches)} fiches, {sum(len(f.texte) for f in fiches)} caractères")
    if inconnus:
        print("Balises rendues comme du texte simple :", ", ".join(sorted(inconnus)))


if __name__ == "__main__":
    main()
