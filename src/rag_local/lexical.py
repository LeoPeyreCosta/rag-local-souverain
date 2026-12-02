"""Recherche par les mots (BM25), à combiner avec la recherche par le sens.

Les embeddings rapprochent des textes qui parlent de la même chose, mais
noient parfois un passage qui contient les mots exacts de la question au
milieu de passages voisins (« Aucun report n'est possible », classé loin
derrière ceux qui parlent du report des congés annuels). BM25 compte les
mots de la question présents dans chaque passage, en donnant plus de poids
aux mots rares. Les deux classements sont fusionnés par leurs rangs
(*reciprocal rank fusion*) : un passage bien classé par l'un des deux
remonte, sans avoir à rendre leurs scores comparables.

Les mots sont ramenés à leurs premières lettres (``LONGUEUR_RACINE``) pour
que « reportés » retrouve « report », et les mots outils sont ignorés.
Python pur : quelques millisecondes pour quelques milliers de passages.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

#: Mots outils, sans accents (le texte est normalisé avant comparaison).
MOTS_OUTILS = frozenset("""
    a au aux avec ce ces cet cette c d de des du en et est il ils elle elles je j l la le les leur leurs lui m ma me
    mes mon n ne ni nos notre nous on ou par pas pour qu que qui quoi s sa se ses si son sur t ta te tes ton tu un
    une vos votre vous y ca cela ceci dont dans plus moins tres tout tous toute toutes etre suis es sommes etes sont
    ete etait sera ai as avons avez ont avait aura peut peux peuvent puis dois doit doivent faut quel quelle quels
    quelles combien quand comment pourquoi lequel laquelle
""".split())
#: Nombre de lettres gardées de chaque mot : « reportés » et « report »
#: deviennent « repor », « congés » et « congé » deviennent « conge ».
LONGUEUR_RACINE = 5
#: Paramètres usuels de BM25 : saturation de la fréquence d'un mot, et poids
#: de la longueur du passage.
K1 = 1.2
B = 0.75
#: Constante de la fusion par les rangs : 60 est la valeur d'usage.
K_FUSION = 60


def mots(texte: str) -> list[str]:
    """Les racines des mots du texte, sans accents ni mots outils."""
    texte = unicodedata.normalize("NFD", texte.casefold().replace("œ", "oe"))
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    return [m[:LONGUEUR_RACINE] for m in re.findall(r"[a-z0-9]+", texte) if m not in MOTS_OUTILS]


class IndexLexical:
    """Les fréquences des mots de chaque passage, pour le score BM25."""

    def __init__(self, textes: list[str]) -> None:
        self.frequences = [Counter(mots(t)) for t in textes]
        self.longueurs = [sum(f.values()) for f in self.frequences]
        self.longueur_moyenne = (sum(self.longueurs) / len(self.longueurs)) if self.longueurs else 0.0
        documents_avec: Counter[str] = Counter()
        for frequence in self.frequences:
            documents_avec.update(frequence.keys())
        n = len(textes)
        self.idf = {m: math.log(1 + (n - d + 0.5) / (d + 0.5)) for m, d in documents_avec.items()}

    def scores(self, question: str) -> list[float]:
        """Le score BM25 de chaque passage pour la question."""
        termes = [m for m in set(mots(question)) if m in self.idf]
        resultat = []
        for frequence, longueur in zip(self.frequences, self.longueurs):
            score = 0.0
            for terme in termes:
                f = frequence.get(terme, 0)
                if f:
                    norme = K1 * (1 - B + B * longueur / self.longueur_moyenne)
                    score += self.idf[terme] * f * (K1 + 1) / (f + norme)
            resultat.append(score)
        return resultat


def fusionner(*classements: list[int]) -> list[int]:
    """Fusion par les rangs : chaque classement (indices des passages, du
    meilleur au moins bon) donne 1 / (K_FUSION + rang) à chaque passage.
    À égalité, l'ordre du premier classement l'emporte."""
    points: dict[int, float] = {}
    for classement in classements:
        for rang, i in enumerate(classement, start=1):
            points[i] = points.get(i, 0.0) + 1 / (K_FUSION + rang)
    premier = {i: rang for rang, i in enumerate(classements[0])}
    return sorted(points, key=lambda i: (-points[i], premier.get(i, len(premier))))
