import json
from pathlib import Path

import pytest
from conftest import ModelesFactices, question_posee

from rag_local.documents import decouper, elargir, fil_des_titres, lire_documents, preparer
from rag_local.evaluation import (
    correspond,
    lire_questions,
    mesurer_controle,
    mesurer_recherche,
    mesurer_reponses,
    tableau_appuis,
    tableau_controle,
    tableau_controle_seul,
)
from rag_local.index import Index, Passage
from rag_local.reponse import (
    CONSIGNE,
    CONSIGNE_CITATION_AVANT,
    CONSIGNE_CONTROLE,
    REFUS,
    ReponseCitee,
    appuyer,
    avertissement,
    controler,
    elargir_passages,
    est_un_refus,
    localiser,
    messages,
    mots_absents,
    normaliser,
    rechercher,
    repondre,
    repondre_en_citant,
)


# -------------------------------------------------------------- documents
def test_decoupage_avec_chevauchement():
    texte = " ".join(f"mot{i}" for i in range(400))
    passages = decouper(texte, taille=200, chevauchement=40)
    assert len(passages) > 5
    assert all(len(p) <= 200 for p in passages)
    assert all(not p.startswith(" ") and p for p in passages)
    assert passages[1].split()[0] in passages[0]  # le passage suivant reprend la fin du précédent
    assert passages[-1].endswith("mot399")


def test_lecture_des_documents(documents):
    assert [source for source, _ in lire_documents(documents)] == ["conges.md", "teletravail.md"]


# ------------------------------------------------------------------ index
def test_recherche_du_passage_le_plus_proche(documents, modeles):
    index, bilan = Index.construire(lire_documents(documents), modeles)
    assert bilan.recalcules == ["conges.md", "teletravail.md"] and bilan.passages == 2
    recherche = rechercher("Combien de jours de congés annuels ?", index, modeles, nombre=1)
    assert recherche.passages[0][1].source == "conges.md"


def test_indexation_incrementale(documents, modeles):
    index, _ = Index.construire(lire_documents(documents), modeles)
    (documents / "teletravail.md").write_text("Le télétravail : trois jours par semaine.", encoding="utf-8")
    (documents / "conges.md").unlink()
    (documents / "nouveau.txt").write_text("Les agents ont une semaine de plus.", encoding="utf-8")
    modeles.textes_vectorises.clear()
    nouvel_index, bilan = Index.construire(lire_documents(documents), modeles, index)
    assert bilan.reutilises == [] and sorted(bilan.recalcules) == ["nouveau.txt", "teletravail.md"]
    assert bilan.retires == ["conges.md"]
    assert {p.source for p in nouvel_index.passages} == {"nouveau.txt", "teletravail.md"}

    modeles.textes_vectorises.clear()
    _, bilan = Index.construire(lire_documents(documents), modeles, nouvel_index)
    assert sorted(bilan.reutilises) == ["nouveau.txt", "teletravail.md"]
    assert modeles.textes_vectorises == []  # rien n'a été recalculé


def test_changement_de_modele_d_embeddings_recalcule_tout(documents, modeles):
    index, _ = Index.construire(lire_documents(documents), modeles)
    autre = ModelesFactices("conges semaine", modele_embeddings="autre")
    _, bilan = Index.construire(lire_documents(documents), autre, index)
    assert bilan.reutilises == [] and len(bilan.recalcules) == 2
    with pytest.raises(ValueError, match="réindexez"):
        rechercher("congés", index, autre)


def test_index_enregistre_et_relu(tmp_path, documents, modeles):
    index, _ = Index.construire(lire_documents(documents), modeles)
    chemin = tmp_path / "index.json"
    index.enregistrer(chemin)
    relu = Index.charger(chemin)
    assert relu.modele_embeddings == "faux" and len(relu.passages) == 2
    assert relu.empreintes == index.empreintes and relu.en_tetes is False
    assert relu.textes == index.textes and relu.textes["conges.md"].startswith("# Congés")
    assert [(p.debut, p.fin) for p in relu.passages] == [(p.debut, p.fin) for p in index.passages]
    assert relu.passages[0].texte == relu.textes["conges.md"][relu.passages[0].debut : relu.passages[0].fin]
    Index.construire(lire_documents(documents), modeles, en_tetes=True)[0].enregistrer(chemin)
    assert Index.charger(chemin).en_tetes is True
    chemin.write_text(json.dumps({"embed_model": "nomic-embed-text", "chunks": []}), encoding="utf-8")
    assert Index.charger(chemin) is None  # ancien format : à reconstruire
    chemin.write_text(json.dumps({"version": 2, "modele_embeddings": "faux", "documents": {}, "passages": []}),
                      encoding="utf-8")
    assert Index.charger(chemin) is None  # sans positions ni textes


# ---------------------------------------------------------------- réponse
def test_refus_reconnu():
    assert est_un_refus(REFUS)
    assert est_un_refus("Désolé. JE NE TROUVE PAS cette information dans les documents fournis.")
    # Le modèle reformule parfois la phrase imposée :
    assert est_un_refus("La cantine du personnel n'est pas mentionnée dans les extraits fournis.")
    assert est_un_refus("Les informations fournies ne précisent pas quel jour.")
    assert est_un_refus("Le numéro à appeler n'est pas spécifié dans les documents fournis.")
    assert not est_un_refus("Vous avez droit à 25 jours.")
    assert not est_un_refus("Les amendes ne sont pas remboursées.")  # une négation n'est pas un refus


def test_consigne_et_extraits(documents, modeles):
    index, _ = Index.construire(lire_documents(documents), modeles)
    recherche = rechercher("jours de congés", index, modeles, nombre=2)
    contenu = messages(recherche.question, [p for _, p in recherche.passages])
    assert REFUS in contenu[0]["content"]
    assert "[1] (source : conges.md)" in contenu[1]["content"]
    assert contenu[1]["content"].endswith("QUESTION : jours de congés")


def test_index_vide_donne_le_refus(modeles):
    recherche = rechercher("question", Index("faux"), modeles)
    assert "".join(repondre(recherche, modeles)) == REFUS


# ------------------------------------------------------------------ appui
PASSAGES = [
    Passage("conges.md", "# Congés\n\nUn agent a droit à 25 jours de congés\nannuels par an.", [1.0]),
    Passage("frais.md", "Une nuit d'hôtel est remboursée dans la limite de\n90 euros, et de 110 euros à Paris.", [1.0]),
]


def test_citation_retrouvee_mot_pour_mot():
    appui = localiser("Un agent a droit à 25 jours de congés annuels par an.", PASSAGES)
    assert appui and appui.rang == 1 and appui.ressemblance == 1.0
    assert PASSAGES[0].texte[appui.debut : appui.fin] == "Un agent a droit à 25 jours de congés\nannuels par an"


def test_citation_mal_recopiee_retrouvee_avec_le_texte_du_document():
    # Le modèle a recopié « 110 » au lieu de « 90 » : c'est le texte du
    # document qui est montré, pas celui du modèle.
    appui = localiser("Une nuit d'hôtel est remboursée dans la limite de 110 euros, et de 110 euros à Paris", PASSAGES)
    assert appui and appui.rang == 2
    assert "90 euros" in PASSAGES[1].texte[appui.debut : appui.fin]


def test_citation_precedee_du_numero_et_de_la_source():
    appui = localiser("[1] (source : conges.md) Un agent a droit à 25 jours de congés annuels.", PASSAGES)
    assert appui and appui.rang == 1
    assert PASSAGES[0].texte[appui.debut :].startswith("Un agent")


def test_citation_qui_assemble_des_phrases_non_contigues():
    passage = Passage(
        "securite.md",
        "Un mot de passe compte au moins quatorze caractères. Il est personnel et ne doit "
        "pas être écrit. Il est changé une fois par an, et immédiatement en cas de doute.",
        [1.0],
    )
    citation = "Un mot de passe compte au moins quatorze caractères. Il est changé une fois par an."
    appui = localiser(citation, [PASSAGES[0], passage])
    assert appui and appui.rang == 2
    assert passage.texte[appui.debut : appui.fin].startswith("Un mot de passe")
    assert passage.texte[appui.debut : appui.fin].endswith("une fois par an")
    # Une phrase introuvable, ou des phrases venues de deux passages : rien.
    assert localiser("Un mot de passe compte au moins quatorze caractères. Les chiens sont admis le vendredi.", [passage]) is None
    assert localiser("Un mot de passe compte au moins quatorze caractères. Un agent a droit à 25 jours.",
                     [PASSAGES[0], passage]) is None


def test_citation_introuvable_trop_courte_ou_vide():
    assert localiser("Les agents peuvent venir avec leur chien le vendredi.", PASSAGES) is None
    assert localiser("25 jours", PASSAGES) is None  # se retrouverait n'importe où
    assert localiser("", PASSAGES) is None


def test_appui_demande_au_modele_puis_verifie(documents):
    modeles = ModelesFactices(
        "conges agent jours annuels teletravail semaine limite",
        citation=lambda messages: "Un agent a droit à 25 jours de congés annuels.",
    )
    index, _ = Index.construire(lire_documents(documents), modeles)
    recherche = rechercher("jours de congés", index, modeles, nombre=2)
    citation, appui = appuyer(recherche, "25 jours.", modeles)
    assert citation.startswith("Un agent") and appui and appui.rang == 1
    echange = modeles.demandes_json[0]
    assert echange[-2] == {"role": "assistant", "content": "25 jours."}  # la réponse à justifier
    assert "mot pour mot" in echange[-1]["content"]

    modeles.citation = lambda messages: "Le salaire du maire est confidentiel."
    assert appuyer(recherche, "25 jours.", modeles)[1] is None
    assert appuyer(rechercher("q", Index("faux"), modeles), "25 jours.", modeles) == ("", None)


def test_citation_illisible(documents, modeles):
    index, _ = Index.construire(lire_documents(documents), modeles)
    recherche = rechercher("jours de congés", index, modeles)
    modeles.repondre_json = lambda messages, schema: "pas du JSON"
    assert appuyer(recherche, "25 jours.", modeles) == ("", None)
    modeles.repondre_json = lambda messages, schema: '{"citation": 3}'
    assert appuyer(recherche, "25 jours.", modeles) == ("", None)


# ---------------------------------------------------------------- contrôle
PASSAGE_ABSENCES = "Mariage ou PACS de l'agent : cinq jours ouvrables. La paie est versée le 27 de chaque mois."


def test_mots_de_la_question_absents_du_passage():
    assert mots_absents("Combien de jours de congé pour le mariage de mon frère ?", PASSAGE_ABSENCES) == ["congé", "frère"]
    assert mots_absents("Combien de jours pour mon mariage ?", PASSAGE_ABSENCES) == []
    # Même début de mot : « remboursement » et « remboursé ».
    assert mots_absents("Quel remboursement pour un repas ?", "Un repas est remboursé 20 euros.") == []
    # Nombres, mots génériques et mots de moins de trois lettres ignorés ; un mot répété compte une fois.
    assert mots_absents("Combien de temps faut-il, 15 ou 20 jours, au CCAS ? Au CCAS ?", "Rien.") == ["CCAS"]


def test_controle_des_mots():
    modeles = ModelesFactices("x", equivalents=lambda messages, mots: {"salaire": "paie", "frère": ""})
    assert controler("Quel jour le salaire est-il versé ?", PASSAGE_ABSENCES, modeles) == []
    demande = modeles.demandes_json[-1]
    assert demande[0]["content"] == CONSIGNE_CONTROLE and demande[1]["content"].endswith("MOTS : salaire")
    assert controler("Combien de jours pour le mariage de mon frère ?", PASSAGE_ABSENCES, modeles) == ["frère"]
    # Sans mot absent, le modèle n'est pas interrogé.
    assert controler("Combien de jours pour mon mariage ?", PASSAGE_ABSENCES, modeles) == []
    assert len(modeles.demandes_json) == 2
    # Une expression qui n'est pas dans le passage, ou un « aucun », ne compte pas.
    for expression in ("le frère de l'agent", "aucun équivalent", "Rien"):
        modeles.equivalents = lambda messages, mots, e=expression: {"frère": e}
        assert controler("Le mariage de mon frère ?", PASSAGE_ABSENCES, modeles) == ["frère"]
    modeles.equivalents = lambda messages, mots: {"frère": "PACS de l'agent"}  # le modèle se trompe : non vu
    assert controler("Le mariage de mon frère ?", PASSAGE_ABSENCES, modeles) == []


def test_controle_illisible():
    modeles = ModelesFactices("x")
    for brut in ("pas du JSON", "[]"):
        modeles.repondre_json = lambda messages, schema, b=brut: b
        assert controler("Le mariage de mon frère ?", PASSAGE_ABSENCES, modeles) == ["frère"]


def test_avertissement():
    assert avertissement(["frère"]).startswith("le passage cité ne parle pas de « frère », même sous un autre nom.")
    assert "« RTT » ni « cadre »" in avertissement(["RTT", "cadre"])


# ------------------------------------------------------------- évaluation
def test_correspondance_des_mots_cles():
    assert correspond("Vous avez droit à 25 jours.", [["25"]])
    assert not correspond("Vous avez droit à 125 jours.", [["25"]])  # début de mot seulement
    assert correspond("Le mardi, présence obligatoire", [["mardi"], ["obligatoire", "oblig"]])


def test_mesures_de_recherche_et_de_reponse(documents):
    questions = [
        {"id": "q1", "question": "jours de congés annuels", "preuve": "25 jours de congés", "mots_cles": [["25"]]},
        {"id": "q2", "question": "télétravail par semaine", "preuve": "deux jours par semaine", "mots_cles": [["deux", "2"]]},
        {"id": "q3", "question": "agent congés", "preuve": "25 jours", "mots_cles": [["25"]]},
        {"id": "q4", "question": "prime de fin d'année", "preuve": None, "mots_cles": None},
        {"id": "q5", "question": "salaire du maire", "preuve": None, "mots_cles": None},
    ]
    reponses = {
        "jours de congés annuels": ["Vous avez droit à 25 jours."],
        "télétravail par semaine": [REFUS],
        "agent congés": ["Trente jours."],
        "prime de fin d'année": [REFUS],
        "salaire du maire": ["Il gagne 3000 euros."],
    }
    citations = {
        "jours de congés annuels": "Un agent a droit à 25 jours de congés annuels.",  # juste, sur la preuve
        "agent congés": "Les agents ont droit à trente jours de vacances.",  # fausse, citation introuvable
        "salaire du maire": "Un agent a droit à 25 jours de congés annuels.",  # inventée, mais citation réelle
    }
    modeles = ModelesFactices(
        "conges agent jours annuels teletravail semaine limite",
        reponse=lambda msgs: reponses[question_posee(msgs)],
        citation=lambda msgs: citations[question_posee(msgs[:2])],
    )
    index, _ = Index.construire(lire_documents(documents), modeles)
    recherche = mesurer_recherche(questions, index, modeles, k=1)
    assert (recherche.questions, recherche.en_tete, recherche.parmi_k) == (3, 3, 3)
    mesure = mesurer_reponses(questions, index, modeles, k=1)
    assert (mesure.justes, mesure.refus_a_tort, mesure.fausses) == (1, 1, 1)
    assert mesure.preuves_lues == 3
    assert (mesure.refus_corrects, mesure.inventees) == (1, 1)
    assert any(e.startswith("réponse inventée — q5") for e in mesure.erreurs)
    assert (mesure.justes_appuyees, mesure.appuis_sur_la_preuve) == (1, 1)
    assert (mesure.erronees, mesure.erronees_signalees) == (2, 1)  # q3 signalée, q5 pas
    assert any(a.startswith("erronée, appuyée hors de la preuve — q5") for a in mesure.appuis)
    assert "| faux | 1/1 (100%) | 1/1 (100%) | 1/2 (50%) |" in tableau_appuis([mesure])
    # Contrôle : q5 cite une phrase réelle, mais le passage ne parle ni de salaire ni de maire.
    assert (mesure.controlees, mesure.controles_modele) == (2, 1)  # q1 : tous ses mots sont dans le passage
    assert (mesure.erronees_alertees, mesure.justes_alertees) == (1, 0)
    assert any(a.startswith("contrôle : erronée, signalée (absents : salaire, maire) — q5") for a in mesure.appuis)
    assert "| faux | 1/2 (50%) | 2/2 (100%) | 0/1 (0%) |" in tableau_controle([mesure])
    assert len(modeles.demandes_json) == 4  # 3 citations, 1 contrôle
    sans_controle = mesurer_reponses(questions, index, modeles, k=1, controle=False)
    assert sans_controle.controlees == 0 and sans_controle.erronees_signalees == 1
    sans = mesurer_reponses(questions, index, modeles, k=1, appui=False)
    assert sans.justes == 1 and sans.justes_appuyees == 0 and len(modeles.demandes_json) == 7


def test_controle_mesure_seul(documents, modeles):
    questions = [
        {"id": "q1", "question": "jours de congés annuels", "preuve": "25 jours de congés", "mots_cles": [["25"]]},
        {"id": "q2", "question": "prime de fin d'année", "preuve": None, "mots_cles": None},
    ]
    deplacees = [{"id": "d1", "depuis": "q1", "question": "jours de RTT annuels"}]
    index, _ = Index.construire(lire_documents(documents), modeles)
    mesure = mesurer_controle(questions, deplacees, index, modeles)
    assert (mesure.origines, mesure.origines_signalees, mesure.deplacees, mesure.deplacees_signalees) == (1, 0, 1, 1)
    assert "| faux | 0/1 (0%) | 1/1 (100%) |" in tableau_controle_seul([mesure])
    modeles.equivalents = lambda messages, mots: {mot: "congés" for mot in mots}  # « RTT » rendu par « congés »
    mesure = mesurer_controle(questions, deplacees, index, modeles)
    assert mesure.deplacees_signalees == 0 and mesure.details == ["non signalée — d1 : jours de RTT annuels"]
    with pytest.raises(ValueError, match="q9 absente"):
        mesurer_controle(questions, [{"id": "d2", "depuis": "q9", "question": "?"}], index, modeles)


def test_questions_de_plusieurs_fichiers(tmp_path):
    for nom, ident in (("a.jsonl", "a1"), ("b.jsonl", "b1")):
        (tmp_path / nom).write_text(json.dumps({"id": ident}) + "\n\n", encoding="utf-8")
    assert [q["id"] for q in lire_questions(f"{tmp_path / 'a.jsonl'},{tmp_path / 'b.jsonl'}")] == ["a1", "b1"]


def test_preuve_absente_de_l_index(documents, modeles):
    index, _ = Index.construire(lire_documents(documents), modeles)
    with pytest.raises(ValueError, match="preuve introuvable"):
        mesurer_recherche([{"id": "x", "question": "congés", "preuve": "n'existe pas", "mots_cles": []}], index, modeles)


# ----------------------------------------------------------------- corpus
CORPUS = Path(__file__).resolve().parents[1] / "corpus"


@pytest.mark.parametrize("fichier", sorted(CORPUS.glob("*/questions.jsonl")), ids=lambda p: p.parent.name)
def test_corpus_bien_forme(fichier):
    """Chaque preuve figure dans son document, et tient dans un passage."""
    questions = lire_questions(fichier)
    assert len({q["id"] for q in questions}) == len(questions)
    for q in questions:
        if q["preuve"] is None:
            assert q["source"] is None and q["mots_cles"] is None
            continue
        texte = (CORPUS / "documents" / q["source"]).read_text(encoding="utf-8")
        assert any(normaliser(q["preuve"]) in normaliser(p) for p in decouper(texte)), q["id"]
        assert q["mots_cles"] and all(q["mots_cles"])


def test_questions_deplacees_bien_formees():
    """Chaque question déplacée part d'une question du corpus qui a une réponse."""
    origines = {q["id"]: q for f in CORPUS.glob("*/questions.jsonl") for q in lire_questions(f)}
    deplacees = lire_questions(CORPUS / "developpement" / "deplacees.jsonl")
    assert deplacees and len({d["id"] for d in deplacees}) == len(deplacees)
    for d in deplacees:
        assert origines[d["depuis"]]["preuve"] and not d["depuis"].startswith("c3-"), d["id"]


def test_passages_reprennent_en_debut_de_ligne():
    texte = (CORPUS / "documents" / "03-charte-teletravail.md").read_text(encoding="utf-8")
    passages = decouper(texte)
    lignes = {ligne.strip() for ligne in texte.splitlines() if ligne.strip()}
    debuts_de_ligne = sum(any(p.startswith(ligne[:15]) for ligne in lignes) for p in passages[1:])
    assert debuts_de_ligne == len(passages) - 1  # « ## Combien de jours », plus « jours »
    assert not any(p.startswith("jours") for p in passages)


# ------------------------------------------------------- fil des titres
FICHE_EN_TETES = """# Décès d'un proche

Introduction.

## Fonction publique d'État (FPE)

### Partenaire de Pacs

Deux jours ouvrables.

## Fonction publique hospitalière (FPH)

Trois jours ouvrables.
"""


def test_fil_des_titres():
    assert fil_des_titres(FICHE_EN_TETES, 0) == []
    position = FICHE_EN_TETES.index("Deux jours")
    assert fil_des_titres(FICHE_EN_TETES, position) == ["Décès d'un proche", "Fonction publique d'État (FPE)", "Partenaire de Pacs"]
    position = FICHE_EN_TETES.index("Trois jours")  # un titre de même niveau ferme le précédent
    assert fil_des_titres(FICHE_EN_TETES, position) == ["Décès d'un proche", "Fonction publique hospitalière (FPH)"]


def test_passages_precedes_du_fil_des_titres():
    simples = decouper(FICHE_EN_TETES, taille=60, chevauchement=10)
    avec = decouper(FICHE_EN_TETES, taille=60, chevauchement=10, en_tetes=True)
    assert len(avec) == len(simples) and avec[0] == simples[0]  # le début du document n'a pas de fil
    dernier = avec[-1]
    assert dernier.startswith("Décès d'un proche › Fonction publique hospitalière (FPH)\n")
    assert dernier.endswith("Trois jours ouvrables.")


def test_changer_de_decoupage_recalcule_tout(documents, modeles):
    index, _ = Index.construire(lire_documents(documents), modeles)
    assert index.en_tetes is False
    nouvel_index, bilan = Index.construire(lire_documents(documents), modeles, index, en_tetes=True)
    assert nouvel_index.en_tetes is True and bilan.reutilises == [] and len(bilan.recalcules) == 2


# --------------------------------------------------------- contexte élargi
FICHE_TABLEAU = """# Congés annuels

Chaque agent a droit à 25 jours de congés par an.

## Fractionnement

Des jours en plus si l'agent prend des congés hors saison.

| Jours pris hors saison | Jours en plus |
|---|---|
| 5, 6 ou 7 | 1 |
| 8 et plus | 2 |

## Report

Les congés non pris au 31 décembre sont perdus.
"""


def test_elargir_a_la_section():
    texte = preparer(FICHE_TABLEAU)
    debut = texte.index("| 5, 6 ou 7")
    fin = debut + len("| 5, 6 ou 7 | 1 |")
    a, b = elargir(texte, debut, fin, 1000)
    assert texte[a:b].startswith("## Fractionnement") and texte[a:b].endswith("| 8 et plus | 2 |\n\n")
    # Section plus longue que la limite : une fenêtre autour du passage, coupée en début et en fin de ligne.
    a, b = elargir(texte, debut, fin, 40)
    assert texte[a:b] == "|---|---|\n| 5, 6 ou 7 | 1 |"
    # Un passage à cheval sur deux sections : les deux sections entières.
    debut = texte.index("| 8 et plus")
    fin = texte.index("Les congés non pris")
    a, b = elargir(texte, debut, fin, 1000)
    assert texte[a:b].startswith("## Fractionnement") and texte[a:b].endswith("perdus.")


def test_le_modele_lit_la_section_autour_des_passages(tmp_path):
    (tmp_path / "conges.md").write_text(FICHE_TABLEAU, encoding="utf-8")
    modeles = ModelesFactices("saison hors 5 6 7 8 plus")
    index, _ = Index.construire(lire_documents(tmp_path), modeles, taille=60, chevauchement=10)
    question = "Combien de jours en plus pour 6 jours pris hors saison ?"
    seule = rechercher(question, index, modeles, nombre=2)
    assert seule.passages == seule.trouves and len(seule.passages[0][1].texte) <= 60
    assert all("| 8 et plus | 2 |" not in p.texte for _, p in seule.passages)  # le tableau est coupé

    elargie = rechercher(question, index, modeles, nombre=2, contexte=1000)
    assert elargie.trouves == seule.passages
    assert len(elargie.passages) == 1  # deux passages de la même section : un seul morceau
    score, morceau = elargie.passages[0]
    assert score == seule.passages[0][0] and morceau.source == "conges.md"
    assert morceau.texte.startswith("Congés annuels\n## Fractionnement")  # fil des titres, puis la section
    assert "| 8 et plus | 2 |" in morceau.texte and "Report" not in morceau.texte
    extraits = messages(question, [p for _, p in elargie.passages])[1]["content"]
    assert extraits.count("| 5, 6 ou 7 | 1 |") == 1


def test_passage_sans_position_garde_tel_quel():
    passage = Passage("ancien.md", "Un agent a droit à 25 jours.", [1.0])
    assert elargir_passages([(0.9, passage)], Index("faux"), 1000) == [(0.9, passage)]


# -------------------------------------------------------- citation d'abord
def decouper_en_morceaux(texte: str, taille: int = 3) -> list[str]:
    return [texte[i : i + taille] for i in range(0, len(texte), taille)]


def test_reponse_lue_au_fil_du_json():
    brut = json.dumps({"citation": 'Le « "reponse" » cité.', "reponse": 'Deux "jours"\npar semaine, été.'},
                      ensure_ascii=True)  # guillemets, retour à la ligne et accents échappés
    for taille in (1, 2, 3, 7, len(brut)):  # coupé partout, y compris au milieu d'un é
        citee = ReponseCitee(decouper_en_morceaux(brut, taille))
        morceaux = list(citee)
        assert "".join(morceaux) == 'Deux "jours"\npar semaine, été.' == citee.texte
        assert citee.citation == 'Le « "reponse" » cité.'
        assert all(morceaux)
    assert len(list(ReponseCitee(decouper_en_morceaux(brut, 1)))) > 5  # la réponse s'affiche au fil de l'eau


def test_reponse_coupee_ou_illisible():
    citee = ReponseCitee(['{"citation": "Deux jours.", "reponse": "Deux jo'])  # num_predict atteint
    assert "".join(citee) == "Deux jo" and citee.texte == "Deux jo" and citee.citation == ""
    citee = ReponseCitee(["pas du JSON"])
    assert list(citee) == [] and citee.texte == ""


def test_citation_avant_la_reponse(documents):
    vus = []

    def reponse(msgs):
        vus.append(msgs)
        return decouper_en_morceaux(json.dumps(
            {"citation": "Un agent a droit à 25 jours de congés annuels.", "reponse": "Vous avez droit à 25 jours."},
            ensure_ascii=False))

    modeles = ModelesFactices("conges agent jours annuels teletravail semaine limite", reponse=reponse)
    index, _ = Index.construire(lire_documents(documents), modeles)
    recherche = rechercher("Combien de jours de congés annuels ?", index, modeles, nombre=1)
    citee = repondre_en_citant(recherche, modeles)
    assert "".join(citee) == "Vous avez droit à 25 jours."
    assert localiser(citee.citation, [p for _, p in recherche.passages]) is not None
    assert vus[0][0]["content"] == CONSIGNE_CITATION_AVANT and "Réponds en JSON" in CONSIGNE_CITATION_AVANT
    assert CONSIGNE_CITATION_AVANT.startswith(CONSIGNE[: CONSIGNE.index("Si aucun extrait")])  # mêmes règles

    vide = repondre_en_citant(rechercher("x", Index("faux"), modeles), modeles)
    assert "".join(vide) == REFUS and vide.citation == ""

    questions = [{"id": "q1", "question": "jours de congés annuels", "preuve": "25 jours de congés",
                  "mots_cles": [["25"]]}]
    mesure = mesurer_reponses(questions, index, modeles, k=1, controle=False, citation_avant="oui")
    assert (mesure.justes, mesure.justes_appuyees, mesure.appuis_sur_la_preuve) == (1, 1, 1)
    assert modeles.demandes_json == []  # pas de second échange pour l'appui
