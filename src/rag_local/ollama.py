"""Client du serveur Ollama local : embeddings et réponses du modèle."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import requests


class Modeles(Protocol):
    """Ce dont le RAG a besoin : des vecteurs et un modèle qui répond."""

    modele_embeddings: str

    def vecteurs(self, textes: list[str]) -> list[list[float]]: ...

    def repondre(self, messages: list[dict[str, str]], schema: dict | None = None) -> Iterator[str]: ...

    def repondre_json(self, messages: list[dict[str, str]], schema: dict) -> str: ...


@runtime_checkable
class ModelesNotes(Protocol):
    """Un client qui donne aussi la probabilité d'un verdict (Ollama depuis la
    version 0.12.11). Facultatif : sans elle, seul le verdict compte."""

    def repondre_note(self, messages: list[dict[str, str]], schema: dict, champ: str) -> tuple[str, float | None]: ...


def probabilite_du_oui(jetons: list[dict], champ: str) -> float | None:
    """La probabilité que le modèle donnait à « oui », face à « non », au
    moment d'écrire la valeur de ``champ`` dans son JSON ; None si les
    probabilités manquent. ``jetons`` : ce qu'Ollama renvoie sous
    « logprobs », un jeton écrit et ses concurrents à chaque place."""
    valeur = re.search(rf'"{re.escape(champ)}"\s*:\s*"', "".join(j.get("token", "") for j in jetons))
    if valeur is None:
        return None
    fin = 0
    for jeton in jetons:
        fin += len(jeton.get("token", ""))
        if fin <= valeur.end():
            continue
        poids = {"oui": 0.0, "non": 0.0}
        for concurrent in jeton.get("top_logprobs") or []:
            debut = concurrent["token"].strip(' "').casefold()
            for mot in poids:
                if debut and mot.startswith(debut):
                    poids[mot] += math.exp(concurrent["logprob"])
        total = sum(poids.values())
        return poids["oui"] / total if total else None
    return None


def est_installe(modele: str, installes: set[str]) -> bool:
    """« bge-m3 » désigne « bge-m3:latest », comme pour ``ollama pull`` ; une autre
    taille (« ministral-3:14b » pour « ministral-3:8b ») ne compte pas."""
    return modele in installes or (":" not in modele and f"{modele}:latest" in installes)


@dataclass
class ClientOllama:
    url: str = "http://127.0.0.1:11434"  # pas localhost : voir config.py
    modele_llm: str = "ministral-3:8b"
    modele_embeddings: str = "bge-m3"

    def disponible(self) -> bool:
        try:
            requests.get(f"{self.url}/api/tags", timeout=3).raise_for_status()
            return True
        except requests.RequestException:
            return False

    def modeles_installes(self) -> set[str]:
        try:
            modeles = requests.get(f"{self.url}/api/tags", timeout=5).json().get("models", [])
        except (requests.RequestException, ValueError):
            return set()
        # Noms complets (« ministral-3:8b », « bge-m3:latest ») : la taille compte.
        return {m.get("name", "") for m in modeles}

    def vecteurs(self, textes: list[str], lot: int = 32) -> list[list[float]]:
        resultat: list[list[float]] = []
        for debut in range(0, len(textes), lot):
            reponse = requests.post(
                f"{self.url}/api/embed",
                json={"model": self.modele_embeddings, "input": textes[debut : debut + lot]},
                timeout=300,
            )
            reponse.raise_for_status()
            resultat += reponse.json()["embeddings"]
        return resultat

    def repondre(self, messages: list[dict[str, str]], schema: dict | None = None) -> Iterator[str]:
        """Réponse du modèle, morceau par morceau, au fur et à mesure qu'il
        l'écrit ; avec ``schema``, un texte JSON contraint par ce schéma,
        écrit dans l'ordre de ses propriétés."""
        corps: dict = {
            "model": self.modele_llm,
            "messages": messages,
            "stream": True,
            "options": {"temperature": 0, "num_predict": 600},
        }
        if schema is not None:
            corps["format"] = schema
        with requests.post(
            f"{self.url}/api/chat",
            json=corps,
            stream=True,
            timeout=600,
        ) as reponse:
            reponse.raise_for_status()
            for ligne in reponse.iter_lines():
                if not ligne:
                    continue
                morceau = json.loads(ligne)
                if morceau.get("error"):
                    raise RuntimeError(morceau["error"])
                texte = morceau.get("message", {}).get("content", "")
                if texte:
                    yield texte
                if morceau.get("done"):
                    break

    def repondre_json(self, messages: list[dict[str, str]], schema: dict) -> str:
        """Réponse d'un bloc, contrainte par un schéma JSON (texte JSON)."""
        return self._d_un_bloc(messages, schema).get("message", {}).get("content", "")

    def repondre_note(self, messages: list[dict[str, str]], schema: dict, champ: str) -> tuple[str, float | None]:
        """La même réponse, et la probabilité du « oui » dans ``champ``, qui
        vaut « oui » ou « non » ; None si Ollama ne donne pas les
        probabilités."""
        corps = self._d_un_bloc(messages, schema, logprobs=True, top_logprobs=20)
        return corps.get("message", {}).get("content", ""), probabilite_du_oui(corps.get("logprobs") or [], champ)

    def _d_un_bloc(self, messages: list[dict[str, str]], schema: dict, **options: object) -> dict:
        reponse = requests.post(
            f"{self.url}/api/chat",
            json={
                "model": self.modele_llm,
                "messages": messages,
                "stream": False,
                "format": schema,
                "options": {"temperature": 0, "num_predict": 300},
                **options,
            },
            timeout=600,
        )
        reponse.raise_for_status()
        corps = reponse.json()
        if corps.get("error"):
            raise RuntimeError(corps["error"])
        return corps
