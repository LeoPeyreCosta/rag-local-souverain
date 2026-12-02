"""Index des passages : construction, enregistrement, recherche.

L'index est un fichier JSON : pour chaque passage, son document d'origine,
son texte, sa position dans le document et son vecteur ; et le texte de
chaque document, pour donner au modèle ce qui entoure un passage. La recherche compare le vecteur de la question à
celui de chaque passage (similarité cosinus), en Python pur : pour quelques
milliers de passages, une base vectorielle dédiée n'apporte rien.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from .documents import avec_fil, empreinte, positions, preparer
from .lexical import IndexLexical, fusionner
from .ollama import Modeles

VERSION = 3


@dataclass
class Passage:
    source: str
    texte: str
    vecteur: list[float]
    norme: float = 0.0
    #: Position du passage dans le texte préparé du document (voir
    #: documents.preparer), ou -1 si elle n'est pas connue.
    debut: int = -1
    fin: int = -1

    def __post_init__(self) -> None:
        if not self.norme:
            self.norme = math.sqrt(sum(x * x for x in self.vecteur))


@dataclass
class Bilan:
    """Ce qu'une indexation a fait."""

    documents: int = 0
    recalcules: list[str] = field(default_factory=list)
    reutilises: list[str] = field(default_factory=list)
    retires: list[str] = field(default_factory=list)
    passages: int = 0


@dataclass
class Index:
    modele_embeddings: str
    passages: list[Passage] = field(default_factory=list)
    #: Empreinte du texte de chaque document indexé.
    empreintes: dict[str, str] = field(default_factory=dict)
    #: Passages précédés du fil des titres (voir documents.decouper).
    en_tetes: bool = False
    #: Texte préparé de chaque document indexé.
    textes: dict[str, str] = field(default_factory=dict)
    #: Fréquences des mots des passages, calculées à la première recherche hybride.
    _lexical: IndexLexical | None = field(default=None, repr=False, compare=False)
    _lexical_passages: int = field(default=-1, repr=False, compare=False)

    # ------------------------------------------------------------- fichier
    def enregistrer(self, chemin: Path) -> None:
        donnees = {
            "version": VERSION,
            "modele_embeddings": self.modele_embeddings,
            "en_tetes": self.en_tetes,
            "documents": self.empreintes,
            "textes": self.textes,
            "passages": [
                {"source": p.source, "texte": p.texte, "debut": p.debut, "fin": p.fin, "vecteur": p.vecteur}
                for p in self.passages
            ],
        }
        chemin = Path(chemin)
        temporaire = chemin.with_suffix(".tmp")
        temporaire.write_text(json.dumps(donnees, ensure_ascii=False), encoding="utf-8")
        temporaire.replace(chemin)  # un index à moitié écrit ne remplace jamais le bon

    @classmethod
    def charger(cls, chemin: Path) -> Index | None:
        """L'index enregistré, ou None s'il n'existe pas ou date d'un ancien format."""
        chemin = Path(chemin)
        if not chemin.exists():
            return None
        donnees = json.loads(chemin.read_text(encoding="utf-8"))
        if donnees.get("version") != VERSION:
            return None
        return cls(
            donnees["modele_embeddings"],
            [
                Passage(p["source"], p["texte"], p["vecteur"], debut=p["debut"], fin=p["fin"])
                for p in donnees["passages"]
            ],
            dict(donnees["documents"]),
            bool(donnees.get("en_tetes", False)),
            dict(donnees["textes"]),
        )

    # -------------------------------------------------------- construction
    @classmethod
    def construire(
        cls,
        documents: list[tuple[str, str]],
        modeles: Modeles,
        ancien: Index | None = None,
        taille: int = 500,
        chevauchement: int = 80,
        en_tetes: bool = False,
    ) -> tuple[Index, Bilan]:
        """Indexe les documents. Les passages d'un document inchangé sont
        repris de l'ancien index (s'il utilise le même modèle d'embeddings et
        le même découpage) : seuls les documents nouveaux ou modifiés sont
        recalculés."""
        if ancien is not None and (ancien.modele_embeddings, ancien.en_tetes) != (modeles.modele_embeddings, en_tetes):
            ancien = None
        index = cls(modeles.modele_embeddings, en_tetes=en_tetes)
        bilan = Bilan(documents=len(documents))
        a_calculer: list[tuple[str, list[tuple[str, int, int]]]] = []
        for source, texte in documents:
            signature = empreinte(texte)
            index.empreintes[source] = signature
            index.textes[source] = prepare = preparer(texte)
            if ancien is not None and ancien.empreintes.get(source) == signature:
                index.passages += [p for p in ancien.passages if p.source == source]
                bilan.reutilises.append(source)
            else:
                morceaux = [
                    (avec_fil(prepare, a, b) if en_tetes else prepare[a:b], a, b)
                    for a, b in positions(prepare, taille, chevauchement)
                ]
                a_calculer.append((source, morceaux))
                bilan.recalcules.append(source)
        textes = [texte for _, morceaux in a_calculer for texte, _, _ in morceaux]
        vecteurs = iter(modeles.vecteurs(textes) if textes else [])
        for source, morceaux in a_calculer:
            index.passages += [Passage(source, texte, next(vecteurs), debut=a, fin=b) for texte, a, b in morceaux]
        if ancien is not None:
            bilan.retires = sorted(set(ancien.empreintes) - set(index.empreintes))
        bilan.passages = len(index.passages)
        return index, bilan

    # ------------------------------------------------------------ recherche
    def rechercher(self, vecteur: list[float], nombre: int, question: str | None = None) -> list[tuple[float, Passage]]:
        """Les ``nombre`` passages les plus proches, du plus au moins proche
        (voir ``classement``)."""
        return self.classement(vecteur, question)[:nombre]

    def classement(self, vecteur: list[float], question: str | None = None) -> list[tuple[float, Passage]]:
        """Tous les passages, du plus au moins proche de la question, avec
        leur similarité cosinus. Par le sens seul ; avec le texte de la
        ``question``, recherche hybride : le classement par le sens est
        fusionné avec le classement par les mots (voir lexical.py)."""
        norme = math.sqrt(sum(x * x for x in vecteur))

        def similarite(passage: Passage) -> float:
            if not norme or not passage.norme:
                return 0.0
            return sum(a * b for a, b in zip(vecteur, passage.vecteur)) / (norme * passage.norme)

        similarites = [similarite(p) for p in self.passages]
        par_le_sens = sorted(range(len(self.passages)), key=lambda i: -similarites[i])
        if question is None:
            ordre = par_le_sens
        else:
            if self._lexical is None or self._lexical_passages != len(self.passages):
                self._lexical = IndexLexical([p.texte for p in self.passages])
                self._lexical_passages = len(self.passages)
            bm25 = self._lexical.scores(question)
            par_les_mots = sorted((i for i in range(len(self.passages)) if bm25[i] > 0), key=lambda i: -bm25[i])
            ordre = fusionner(par_le_sens, par_les_mots)
        return [(similarites[i], self.passages[i]) for i in ordre]
