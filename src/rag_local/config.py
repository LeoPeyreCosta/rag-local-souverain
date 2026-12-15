"""Réglages, modifiables par variables d'environnement."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(nom: str, defaut: str) -> str:
    return os.environ.get(nom) or defaut


@dataclass
class Reglages:
    #: 127.0.0.1 plutôt que localhost : sous Windows, localhost essaie d'abord
    #: l'IPv6 (::1), où Ollama n'écoute pas, et chaque connexion perd environ
    #: 2 secondes avant de se rabattre sur l'IPv4.
    ollama_url: str = field(default_factory=lambda: _env("OLLAMA_URL", "http://127.0.0.1:11434"))
    #: ministral-3 (8 milliards de paramètres) répond juste plus souvent que
    #: mistral-nemo, qui invente moins (voir le README et HISTORIQUE.md).
    modele_llm: str = field(default_factory=lambda: _env("LLM_MODEL", "ministral-3:8b"))
    #: bge-m3 est multilingue ; nomic-embed-text, entraîné surtout sur de
    #: l'anglais, retrouve moins bien les passages en français (voir le README).
    modele_embeddings: str = field(default_factory=lambda: _env("EMBED_MODEL", "bge-m3"))
    dossier_documents: Path = field(default_factory=lambda: Path(_env("RAG_DOCUMENTS", "docs")))
    fichier_index: Path = field(default_factory=lambda: Path(_env("RAG_INDEX", "index.json")))
    #: Contrôle des mots de la question (voir reponse.py). Désactivé par
    #: défaut : sur le troisième jeu de contrôle, il signalait 5 réponses
    #: justes sur 13 pour 2 réponses erronées de plus sur 8 (voir le README).
    controle_mots: bool = field(default_factory=lambda: _env("RAG_CONTROLE_MOTS", "0") == "1")
    #: Façon de chercher les passages (voir index.RECHERCHES) : « combinee »
    #: compare la question au passage précédé de ses titres, par le sens et par
    #: les mots ; « sens », l'ancienne recherche, par le sens du passage seul.
    recherche: str = field(default_factory=lambda: _env("RAG_RECHERCHE", "combinee"))
    #: Chaque passage lu par le modèle commence par le fil des titres de son document (voir
    #: documents.decouper). Désactivé par défaut : essayé sur les jeux de mise
    #: au point, il n'a pas aidé, et a dégradé la recherche sur le corpus réel.
    en_tetes: bool = field(default_factory=lambda: _env("RAG_EN_TETES", "0") == "1")
    #: Caractères que le modèle lit autour de chaque passage trouvé : la
    #: section qui le contient, et le fil des titres dont elle relève (voir
    #: reponse.elargir_passages). 0 : le passage seul. Désactivé par défaut :
    #: sur les jeux de mise au point, aucune taille n'a fait mieux que le
    #: passage seul, et le modèle invente davantage (voir HISTORIQUE.md).
    contexte: int = field(default_factory=lambda: int(_env("RAG_CONTEXTE", "0")))
    #: Fichier texte d'une consigne à essayer à la place de celle du
    #: programme (voir reponse.lire_consigne) ; aucun par défaut.
    fichier_consigne: Path | None = field(
        default_factory=lambda: Path(os.environ["RAG_CONSIGNE"]) if os.environ.get("RAG_CONSIGNE") else None)
    #: Prudence (voir reponse.PRUDENCES) : « appui », la réponse n'est donnée
    #: que si la phrase qui la justifie est retrouvée dans les passages ;
    #: « couverture », il faut aussi qu'un second échange juge que cette phrase
    #: justifie la réponse pour le cas posé. Sinon, le refus est affiché avec
    #: les passages. « couverture » par défaut : inventer coûte plus que se
    #: taire, au prix de réponses justes écartées (voir le README).
    prudence: str = field(default_factory=lambda: _env("RAG_PRUDENCE", "couverture"))
    #: Probabilité que le juge de couverture doit donner à son « oui » pour que
    #: la réponse soit affichée (voir reponse.SEUIL_JUGE) : plus haut, moins
    #: d'erreurs et plus de refus ; 0,5 : le verdict du juge, sans seuil.
    seuil_juge: float = field(default_factory=lambda: float(_env("RAG_SEUIL_JUGE", "0.7")))
    #: Réponse qui donne une valeur calculée par le modèle (voir
    #: reponse.VALEURS_CALCULEES) : « accepter » si le code sait refaire le
    #: calcul, « signaler » avec un avertissement, ou « ecarter ». « signaler »
    #: par défaut : la moitié de ces réponses sont fausses, inventées ou
    #: discutables, mais les écarter perd autant de réponses justes (voir le
    #: README).
    valeurs_calculees: str = field(default_factory=lambda: _env("RAG_VALEURS_CALCULEES", "signaler"))
    #: Nombre de passages donnés au modèle pour répondre.
    nb_passages: int = 4
    taille_passage: int = 500  # caractères
    chevauchement: int = 80
