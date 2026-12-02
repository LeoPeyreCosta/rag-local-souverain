"""Recherche par les mots (BM25) et fusion par les rangs : un essai, mesurable avec ``evaluer --hybride``."""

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
    index, _ = Index.construire(lire_documents(tmp_path), modeles)
    question = "Les jours pour enfant malade peuvent-ils être reportés ?"
    vecteur = modeles.vecteurs([question])[0]
    assert index.classement(vecteur)[0][1].source == "conges.md"
    hybride = index.classement(vecteur, question)
    assert hybride[0][1].source == "enfant.md" and len(hybride) == 2
    assert index.rechercher(vecteur, 1, question)[0][1].source == "enfant.md"

    questions = [{"id": "q", "question": question, "preuve": "aucun report", "mots_cles": [["non"]]}]
    assert mesurer_recherche(questions, index, modeles).en_tete == 0
    assert mesurer_recherche(questions, index, modeles, hybride=True).en_tete == 1
