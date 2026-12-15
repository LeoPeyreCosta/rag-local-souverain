"""Recherche par les mots (BM25) : combinée au sens par défaut ; fusion par les rangs, un essai (``--hybride``)."""

import pytest

from conftest import ModelesFactices
from rag_local.documents import lire_documents
from rag_local.evaluation import mesurer_recherche
from rag_local.index import Index
from rag_local.lexical import IndexLexical, fusionner, mots


def test_mots_ramenes_a_leur_racine():
    assert mots("Les congés reportés : aucun report !") == ["conge", "repor", "aucun", "repor"]
    assert mots("Est-ce que je peux ?") == []  # rien que des mots outils


def test_bm25_favorise_les_mots_rares():
    index = IndexLexical([
        "Les congés annuels sont de 25 jours.",
        "Les congés non pris peuvent être reportés.",
        "Aucun report n'est possible pour les jours d'enfant malade.",
    ])
    scores = index.scores("Les jours d'enfant malade peuvent-ils être reportés ?")
    assert scores.index(max(scores)) == 2
    assert index.scores("prime de Noël") == [0.0, 0.0, 0.0]


def test_fusion_par_les_rangs():
    assert fusionner([0, 1, 2], [2, 1]) == [2, 1, 0]  # 2, premier par les mots, passe de justesse devant 1
    assert fusionner([0, 1, 2], [3]) == [0, 3, 1, 2]  # un passage trouvé par les mots seuls remonte
    assert fusionner([0, 1], []) == [0, 1]


def test_recherche_hybride(tmp_path):
    (tmp_path / "conges.md").write_text("Les congés annuels non pris peuvent passer sur l'année suivante.",
                                        encoding="utf-8")
    (tmp_path / "enfant.md").write_text("Enfant malade : aucun report n'est possible.", encoding="utf-8")
    # « Par le sens », seul conges.md ressemble à la question (le mot « peuvent », que BM25 ignore) ;
    # « par les mots », seul enfant.md en a en commun avec elle (enfant, malade, report).
    modeles = ModelesFactices("peuvent")
    index, _ = Index.construire(lire_documents(tmp_path), modeles, recherche="sens")
    question = "Les jours pour enfant malade peuvent-ils être reportés ?"
    vecteur = modeles.vecteurs([question])[0]
    assert index.classement(vecteur, question)[0][1].source == "conges.md"
    hybride = index.classement(vecteur, question, hybride=True)
    assert hybride[0][1].source == "enfant.md" and len(hybride) == 2

    questions = [{"id": "q", "question": question, "preuve": "aucun report", "mots_cles": [["non"]]}]
    assert mesurer_recherche(questions, index, modeles).en_tete == 0
    assert mesurer_recherche(questions, index, modeles, hybride=True).en_tete == 1


FICHE = """# Congés

## Contractuel

Le délai de réponse est de deux mois.

## Fonctionnaire

Le délai de réponse est de trois mois.
"""


def test_recherche_combinee_titres_et_mots(tmp_path):
    (tmp_path / "fiche.md").write_text(FICHE, encoding="utf-8")
    question = "Je suis fonctionnaire : quel est le délai de réponse ?"
    preuve = [{"id": "q", "question": question, "preuve": "trois mois", "mots_cles": [["trois"]]}]

    # Les titres comptent dans les vecteurs : « fonctionnaire » n'est écrit que dans le titre de la partie.
    vocabulaire = ModelesFactices("fonctionnaire")
    sens, _ = Index.construire(lire_documents(tmp_path), vocabulaire, taille=45, chevauchement=0, recherche="sens")
    combinee, _ = Index.construire(lire_documents(tmp_path), vocabulaire, taille=45, chevauchement=0)
    assert combinee.recherche == "combinee"
    assert mesurer_recherche(preuve, sens, vocabulaire).en_tete == 0
    assert mesurer_recherche(preuve, combinee, vocabulaire).en_tete == 1

    # À sens égal, les mots départagent, titres compris ; le modèle lit le passage sans les titres ajoutés.
    muet = ModelesFactices("reponse")
    index, _ = Index.construire(lire_documents(tmp_path), muet, taille=45, chevauchement=0)
    score, passage = index.rechercher(muet.vecteurs([question])[0], 1, question)[0]
    assert "trois mois" in passage.texte and "Congés" not in passage.texte
    assert score <= 1.0  # la similarité affichée ne compte pas les mots


def test_changer_de_recherche_recalcule_l_index(tmp_path):
    (tmp_path / "fiche.md").write_text(FICHE, encoding="utf-8")
    modeles = ModelesFactices("fonctionnaire")
    ancien, _ = Index.construire(lire_documents(tmp_path), modeles, recherche="sens")
    chemin = tmp_path / "index.json"
    ancien.enregistrer(chemin)
    relu = Index.charger(chemin)
    assert relu is not None and relu.recherche == "sens"
    _, bilan = Index.construire(lire_documents(tmp_path), modeles, relu)
    assert bilan.recalcules == ["fiche.md"]
    with pytest.raises(ValueError, match="recherche"):
        Index.construire(lire_documents(tmp_path), modeles, recherche="autre")
